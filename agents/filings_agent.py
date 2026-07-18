import os
import pickle
import json
import numpy as np
import faiss
from typing import List, Dict, Any, Tuple
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer, CrossEncoder
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

class SearchCitation(BaseModel):
    source: str
    text: str

class AskFilingsResult(BaseModel):
    symbol: str
    question: str
    answer: str
    citations: List[SearchCitation]

# Groq key check
groq_api_key = os.environ.get("GROQ_API_KEY")
is_mock_llm = not groq_api_key or groq_api_key.startswith("your-") or groq_api_key == ""

# Singleton model caches to speed up repeated queries
_embed_model = None
_rerank_model = None

def get_embed_model():
    global _embed_model
    if _embed_model is None:
        _embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embed_model

def get_rerank_model():
    global _rerank_model
    if _rerank_model is None:
        try:
            _rerank_model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        except Exception as e:
            print(f"Warning: Could not initialize CrossEncoder reranker. Falling back to semantic/hybrid rankings. Error: {str(e)}")
            _rerank_model = None
    return _rerank_model

def retrieve_chunks(symbol: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieves the most relevant chunks for a query using hybrid BM25 + FAISS
    and cross-encoder reranking.
    """
    symbol_dir = os.path.join("data", "embeddings", symbol.upper())
    metadata_file = os.path.join(symbol_dir, "metadata.json")
    faiss_file = os.path.join(symbol_dir, "index.faiss")
    bm25_file = os.path.join(symbol_dir, "bm25.pkl")
    
    if not os.path.exists(metadata_file):
        raise FileNotFoundError(f"No indexed filings found for company '{symbol}'. Ingest filings first.")
        
    with open(metadata_file, "r", encoding="utf-8") as f:
        chunks = json.load(f)
        
    if not chunks:
        return []
        
    # 1. Semantic Search via FAISS
    faiss_results = []
    if os.path.exists(faiss_file):
        try:
            index = faiss.read_index(faiss_file)
            embed_model = get_embed_model()
            
            # Embed query
            query_emb = embed_model.encode([query]).astype("float32")
            faiss.normalize_L2(query_emb)
            
            # Search
            distances, indices = index.search(query_emb, min(len(chunks), 15))
            for score, idx in zip(distances[0], indices[0]):
                if idx >= 0 and idx < len(chunks):
                    faiss_results.append((chunks[idx], float(score)))
        except Exception as e:
            print(f"FAISS retrieval failed: {str(e)}")
            
    # 2. Keyword Search via BM25
    bm25_results = []
    if os.path.exists(bm25_file):
        try:
            with open(bm25_file, "rb") as f:
                bm25_index = pickle.load(f)
                
            tokenized_query = query.lower().split()
            scores = bm25_index.get_scores(tokenized_query)
            
            # Top 15 indices by score
            top_indices = np.argsort(scores)[::-1][:15]
            for idx in top_indices:
                if scores[idx] > 0.0:
                    bm25_results.append((chunks[idx], float(scores[idx])))
        except Exception as e:
            print(f"BM25 retrieval failed: {str(e)}")
            
    # Combine lists (deduplicate)
    unique_candidates = {}
    
    # We add semantic candidates
    for chunk, score in faiss_results:
        unique_candidates[chunk["text"]] = chunk
        
    # We add keyword candidates
    for chunk, score in bm25_results:
        unique_candidates[chunk["text"]] = chunk
        
    candidate_list = list(unique_candidates.values())
    if not candidate_list:
        return []
        
    # 3. Rerank using CrossEncoder if available
    reranker = get_rerank_model()
    if reranker is not None:
        try:
            pairs = [(query, c["text"]) for c in candidate_list]
            rerank_scores = reranker.predict(pairs)
            
            scored_candidates = sorted(
                zip(candidate_list, rerank_scores),
                key=lambda x: x[1],
                reverse=True
            )
            return [item[0] for item in scored_candidates[:top_k]]
        except Exception as e:
            print(f"CrossEncoder reranking failed: {str(e)}")
            
    # Fallback RRF/combination if reranker is not available or failed
    # We merge FAISS and BM25 by index order
    merged_results = []
    seen = set()
    for item in faiss_results:
        text = item[0]["text"]
        if text not in seen:
            merged_results.append(item[0])
            seen.add(text)
    for item in bm25_results:
        text = item[0]["text"]
        if text not in seen:
            merged_results.append(item[0])
            seen.add(text)
            
    return merged_results[:top_k]

def call_groq_grounded(prompt: str) -> str:
    """Helper to query Groq client."""
    client = Groq(api_key=groq_api_key)
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="llama-3.1-8b-instant",
        temperature=0.0
    )
    return chat_completion.choices[0].message.content

def ask_filings_question(symbol: str, question: str) -> AskFilingsResult:
    """
    Retrieves relevant chunks and generates an answer using Groq.
    Citational logic is grounded strictly on the returned chunks context.
    """
    symbol = symbol.upper()
    try:
        retrieved_chunks = retrieve_chunks(symbol, question, top_k=5)
    except FileNotFoundError as fnf:
        return AskFilingsResult(
            symbol=symbol,
            question=question,
            answer=str(fnf),
            citations=[]
        )
        
    if not retrieved_chunks:
        return AskFilingsResult(
            symbol=symbol,
            question=question,
            answer="No relevant text found in corporate filings for this question.",
            citations=[]
        )
        
    citations = [
        SearchCitation(source=c["source"], text=c["text"])
        for c in retrieved_chunks
    ]
    
    if is_mock_llm:
        # Mock grounded answering logic: find a chunk with the highest keyword overlap
        # and construct a grounded response using it.
        keywords = question.lower().split()
        best_chunk = retrieved_chunks[0]
        max_overlap = -1
        
        for c in retrieved_chunks:
            overlap = sum(1 for kw in keywords if kw in c["text"].lower())
            if overlap > max_overlap:
                max_overlap = overlap
                best_chunk = c
                
        citation_source = best_chunk["source"]
        answer = (
            f"Based on the corporate filings document ({citation_source}), we find that: "
            f"\"{best_chunk['text'][:800].strip()}...\". "
            "This answer is factually grounded in the corporate filings database."
        )
        return AskFilingsResult(
            symbol=symbol,
            question=question,
            answer=answer,
            citations=citations
        )
        
    # Generate response via Groq grounded strictly in the context
    context_blocks = []
    for idx, c in enumerate(retrieved_chunks):
        context_blocks.append(f"--- Chunk {idx+1} [Source: {c['source']}] ---\n{c['text']}")
        
    context_text = "\n\n".join(context_blocks)
    
    prompt = f"""You are an expert financial analyst. Answer the user's question grounded ONLY in the provided document chunks context. If the answer cannot be found in the context, state "I cannot answer this based on the provided context." Do not extrapolate, speculate, or guess.
For every fact you state, you MUST cite the source document name (e.g. citing '[Source: Concall Q3 (Page 4)]').

Context:
{context_text}

Question: {question}

Answer:"""
    
    try:
        answer = call_groq_grounded(prompt).strip()
    except Exception as e:
        answer = f"Error generating grounded answer via LLM: {str(e)}"
        
    return AskFilingsResult(
        symbol=symbol,
        question=question,
        answer=answer,
        citations=citations
    )
