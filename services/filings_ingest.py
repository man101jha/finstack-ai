import os
import pickle
import json
import numpy as np
import faiss
import pypdf
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

def chunk_text(text: str, source_doc: str, chunk_size: int = 600, overlap: int = 100) -> List[Dict[str, Any]]:
    """Helper to split text into overlapping chunks."""
    chunks = []
    text = text.strip()
    if not text:
        return []
        
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_content = text[start:end]
        chunks.append({
            "text": chunk_content,
            "source": source_doc
        })
        if end == len(text):
            break
        start += (chunk_size - overlap)
    return chunks

def ingest_pdf_file(symbol: str, file_path: str, doc_name: str) -> int:
    """
    Parses a PDF file, chunks it, updates the company's local FAISS and BM25 index.
    Returns the number of chunks added.
    """
    symbol_dir = os.path.join("data", "embeddings", symbol.upper())
    os.makedirs(symbol_dir, exist_ok=True)
    
    # 1. Parse PDF page-by-page
    reader = pypdf.PdfReader(file_path)
    new_chunks = []
    for idx, page in enumerate(reader.pages):
        page_num = idx + 1
        text = page.extract_text()
        if text and text.strip():
            page_ref = f"{doc_name} (Page {page_num})"
            new_chunks.extend(chunk_text(text, page_ref))
            
    if not new_chunks:
        return 0
        
    # Load existing chunks/metadata if any
    metadata_file = os.path.join(symbol_dir, "metadata.json")
    existing_chunks = []
    if os.path.exists(metadata_file):
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                existing_chunks = json.load(f)
        except Exception:
            existing_chunks = []
            
    # Combine chunks
    combined_chunks = existing_chunks + new_chunks
    
    # Save combined chunks metadata
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(combined_chunks, f, indent=2, ensure_ascii=False)
        
    # 2. Rebuild FAISS index
    print(f"Embedding {len(combined_chunks)} total chunks for {symbol}...")
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2")
        texts = [c["text"] for c in combined_chunks]
        embeddings = model.encode(texts, show_progress_bar=False)
        embeddings = np.array(embeddings).astype("float32")
        
        # L2 normalization for Cosine Similarity (via Inner Product index)
        faiss.normalize_L2(embeddings)
        
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatIP(dimension)
        index.add(embeddings)
        
        # Save FAISS index
        faiss.write_index(index, os.path.join(symbol_dir, "index.faiss"))
    except Exception as e:
        print(f"FAISS indexing failed: {str(e)}")
        
    # 3. Rebuild BM25 index
    try:
        # Tokenize by simple lowercasing and splitting words
        tokenized_corpus = [c["text"].lower().split() for c in combined_chunks]
        bm25_index = BM25Okapi(tokenized_corpus)
        
        # Save BM25 index
        bm25_file = os.path.join(symbol_dir, "bm25.pkl")
        with open(bm25_file, "wb") as f:
            pickle.dump(bm25_index, f)
    except Exception as e:
        print(f"BM25 indexing failed: {str(e)}")
        
    return len(new_chunks)
