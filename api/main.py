from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from services.ticker_resolver import resolve_ticker
from agents.market_data_agent import fetch_market_data, MarketDataError, MarketDataResult
from agents.fundamentals_agent import fetch_fundamentals, FundamentalsError, FundamentalsResult
from agents.technical_agent import calculate_technical_indicators, TechnicalResult
from agents.news_agent import get_news_sentiment, NewsResult
from core.orchestrator import run_analysis, app as graph_app
from services.filings_ingest import ingest_pdf_file
from agents.filings_agent import ask_filings_question, AskFilingsResult
from fastapi.responses import StreamingResponse
import json
import logging
from pydantic import BaseModel
from typing import Optional, List
import os
import shutil

# Set up logging configuration for the app
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("finstack-ai.api")

class AnalysisRequest(BaseModel):
    query: str
    force_refresh: bool = False

class AskRequest(BaseModel):
    question: str

class ResolveRequest(BaseModel):
    query: str

class ResolveResponse(BaseModel):
    resolved_ticker: Optional[str] = None
    disambiguation_candidates: Optional[List[str]] = None

app = FastAPI(
    title="finstack-ai",
    description="Multi-agent financial analyst for Indian listed companies (NSE/BSE)",
    version="0.1.0"
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/market-data/{symbol}", response_model=MarketDataResult)
def get_market_data(symbol: str):
    try:
        resolved = resolve_ticker(symbol)
        result = fetch_market_data(resolved)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except MarketDataError as mde:
        raise HTTPException(status_code=404, detail=str(mde))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/fundamentals/{symbol}", response_model=FundamentalsResult)
def get_fundamentals(symbol: str):
    try:
        resolved = resolve_ticker(symbol)
        result = fetch_fundamentals(resolved)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except FundamentalsError as fe:
        raise HTTPException(status_code=404, detail=str(fe))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/technical/{symbol}", response_model=TechnicalResult)
def get_technical(symbol: str):
    try:
        resolved = resolve_ticker(symbol)
        # 1. Fetch market history data
        market_data = fetch_market_data(resolved)
        # 2. Compute technical indicators
        result = calculate_technical_indicators(resolved, market_data.history)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except MarketDataError as mde:
        raise HTTPException(status_code=404, detail=str(mde))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/news/{symbol}", response_model=NewsResult)
def get_news(symbol: str):
    try:
        resolved = resolve_ticker(symbol)
        result = get_news_sentiment(resolved)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/resolve", response_model=ResolveResponse)
def resolve_company_query(request: ResolveRequest):
    logger.info(f"Received resolution request for query: '{request.query}'")
    try:
        from services.ticker_resolver import resolve_ticker_with_disambiguation
        resolved, candidates = resolve_ticker_with_disambiguation(request.query)
        logger.info(f"Resolved query '{request.query}' -> ticker: '{resolved}', candidates count: {len(candidates) if candidates else 0}")
        return ResolveResponse(resolved_ticker=resolved, disambiguation_candidates=candidates)
    except ValueError as ve:
        logger.warning(f"Resolution failed for query '{request.query}': {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Failed to resolve query '{request.query}': {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to resolve query: {str(e)}")

@app.post("/analyze")
async def analyze_company(request: AnalysisRequest, stream: bool = True):
    logger.info(f"Received analysis request for query: '{request.query}' (force_refresh={request.force_refresh}, stream={stream})")
    if not stream:
        try:
            result = await run_analysis(request.query, request.force_refresh)
            logger.info(f"Synchronous analysis completed for query: '{request.query}'")
            return result
        except Exception as e:
            logger.error(f"Synchronous analysis failed for query '{request.query}': {str(e)}")
            raise HTTPException(status_code=500, detail=f"Graph execution failed: {str(e)}")
            
    # SSE Stream generator
    async def event_generator():
        initial_state = {
            "query": request.query,
            "resolved_ticker": None,
            "market_data": None,
            "fundamentals": None,
            "technical": None,
            "news": None,
            "synthesis": None,
            "force_refresh": request.force_refresh,
            "errors": [],
            "disambiguation_candidates": None
        }

        config = {}
        config = {}
        if os.getenv("LANGFUSE_PUBLIC_KEY"):
            from langfuse.langchain import CallbackHandler
            langfuse_handler = CallbackHandler()
            config["callbacks"] = [langfuse_handler]
            config["run_name"] = f"Stream - {request.query}"  # Trace name goes here!

        try:
            logger.info(f"Starting SSE stream for query: '{request.query}'")
            async for event in graph_app.astream(initial_state,config=config,  stream_mode="updates"):
                logger.info(f"Streaming event update keys: {list(event.keys())}")
                yield f"data: {json.dumps(event)}\n\n"
            logger.info(f"Successfully completed SSE stream for query: '{request.query}'")
        except Exception as e:
            logger.error(f"Error in SSE stream for query '{request.query}': {str(e)}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
            
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/filings/{symbol}/ingest")
async def ingest_filing(symbol: str, file: UploadFile = File(...), doc_type: str = Form(...)):
    logger.info(f"Filing ingestion request for symbol '{symbol}': filename='{file.filename}', doc_type='{doc_type}'")
    try:
        resolved = resolve_ticker(symbol)
        temp_dir = os.path.join("data", "raw_filings")
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, f"{resolved}_{file.filename}")
        
        # Save uploaded PDF locally to run parser
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
            
        try:
            chunks_added = ingest_pdf_file(resolved, temp_path, doc_type)
            logger.info(f"Successfully ingested '{file.filename}' for '{resolved}' ({chunks_added} chunks added)")
            return {"status": "success", "chunks_added": chunks_added, "document": doc_type}
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    except ValueError as ve:
        logger.warning(f"Filing ingestion validation failed for '{symbol}': {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Filing ingestion failed for '{symbol}': {str(e)}")
        raise HTTPException(status_code=500, detail=f"Filing ingestion failed: {str(e)}")

@app.post("/filings/{symbol}/ask", response_model=AskFilingsResult)
async def ask_filings(symbol: str, request: AskRequest):
    logger.info(f"Received filings Q&A request for symbol '{symbol}': question='{request.question}'")
    try:
        resolved = resolve_ticker(symbol)
        result = ask_filings_question(resolved, request.question)
        logger.info(f"Successfully answered filings Q&A for '{resolved}'")
        return result
    except ValueError as ve:
        logger.warning(f"Filings Q&A validation failed for '{symbol}': {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Filings Q&A failed for '{symbol}': {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to query filings RAG system: {str(e)}")






