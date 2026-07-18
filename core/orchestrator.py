import os
import sys
from typing import TypedDict, List, Optional, Annotated
from langgraph.graph import StateGraph, START, END

# Import services and agents
from services.ticker_resolver import resolve_ticker_with_disambiguation
from agents.market_data_agent import fetch_market_data, MarketDataError
from agents.fundamentals_agent import fetch_fundamentals, FundamentalsError
from agents.technical_agent import calculate_technical_indicators
from agents.news_agent import get_news_sentiment
from agents.synthesis_agent import synthesize_report

# Reducer to accumulate errors across parallel nodes
def append_error(left: list, right: list) -> list:
    return left + right

# Define the shared GraphState
class GraphState(TypedDict):
    query: str
    resolved_ticker: Optional[str]
    market_data: Optional[dict]
    fundamentals: Optional[dict]
    technical: Optional[dict]
    news: Optional[dict]
    synthesis: Optional[dict]
    force_refresh: bool
    errors: Annotated[List[str], append_error]
    disambiguation_candidates: Optional[List[str]]

# Define Node: Supervisor
def supervisor_node(state: GraphState) -> dict:
    query = state["query"]
    try:
        resolved, candidates = resolve_ticker_with_disambiguation(query)
        if candidates:
            return {
                "disambiguation_candidates": candidates,
                "resolved_ticker": None
            }
        else:
            return {
                "resolved_ticker": resolved,
                "disambiguation_candidates": None
            }
    except Exception as e:
        return {
            "errors": [f"Supervisor failed to resolve symbol: {str(e)}"],
            "resolved_ticker": None
        }

# Define Node: Market Data
def market_data_node(state: GraphState) -> dict:
    resolved = state.get("resolved_ticker")
    force_refresh = state.get("force_refresh", False)
    if not resolved:
        return {}
    try:
        result = fetch_market_data(resolved, force_refresh)
        # Store as dict for serialization in graph state
        return {"market_data": result.model_dump()}
    except Exception as e:
        return {"errors": [f"Market Data Agent failed for '{resolved}': {str(e)}"]}

# Define Node: Fundamentals
def fundamentals_node(state: GraphState) -> dict:
    resolved = state.get("resolved_ticker")
    force_refresh = state.get("force_refresh", False)
    if not resolved:
        return {}
    try:
        result = fetch_fundamentals(resolved, force_refresh)
        return {"fundamentals": result.model_dump()}
    except Exception as e:
        return {"errors": [f"Fundamentals Agent failed for '{resolved}': {str(e)}"]}

# Define Node: Technical Analysis (dependent on Market Data history)
def technical_node(state: GraphState) -> dict:
    resolved = state.get("resolved_ticker")
    market_data = state.get("market_data")
    if not resolved or not market_data:
        return {}
    try:
        # Convert raw history dict list to expected structures
        history = market_data.get("history", [])
        result = calculate_technical_indicators(resolved, history)
        return {"technical": result.model_dump()}
    except Exception as e:
        return {"errors": [f"Technical Analysis Agent failed for '{resolved}': {str(e)}"]}

# Define Node: News & Sentiment
def news_node(state: GraphState) -> dict:
    resolved = state.get("resolved_ticker")
    force_refresh = state.get("force_refresh", False)
    if not resolved:
        return {}
    try:
        result = get_news_sentiment(resolved, force_refresh)
        return {"news": result.model_dump()}
    except Exception as e:
        return {"errors": [f"News Agent failed for '{resolved}': {str(e)}"]}

# Define Node: Report Synthesis
def synthesis_node(state: GraphState) -> dict:
    resolved = state.get("resolved_ticker")
    if not resolved:
        return {}
    market_data = state.get("market_data") or {}
    fundamentals = state.get("fundamentals") or {}
    technical = state.get("technical") or {}
    news = state.get("news") or {}
    try:
        result = synthesize_report(resolved, market_data, fundamentals, technical, news)
        return {"synthesis": result.model_dump()}
    except Exception as e:
        return {"errors": [f"Synthesis Agent failed for '{resolved}': {str(e)}"]}

# Router function for supervisor
def supervisor_router(state: GraphState) -> List[str]:
    if state.get("disambiguation_candidates") or not state.get("resolved_ticker"):
        return [END]
    return ["market_data", "fundamentals", "news"]

# Construct State Graph
workflow = StateGraph(GraphState)

# Add Nodes
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("market_data", market_data_node)
workflow.add_node("fundamentals", fundamentals_node)
workflow.add_node("technical", technical_node)
workflow.add_node("news", news_node)
workflow.add_node("synthesis", synthesis_node)

# Define transitions
workflow.add_edge(START, "supervisor")

workflow.add_conditional_edges(
    "supervisor",
    supervisor_router
)

# Technical analysis depends on Market Data finish
workflow.add_edge("market_data", "technical")

# Concurrent nodes merge back to the synthesis synchronization node
workflow.add_edge("technical", "synthesis")
workflow.add_edge("fundamentals", "synthesis")
workflow.add_edge("news", "synthesis")

# Synthesis completes the graph
workflow.add_edge("synthesis", END)

# Compile graph
app = workflow.compile()

async def run_analysis(query: str, force_refresh: bool = False) -> dict:
    """
    Exposes graph invocation asynchronously.
    Returns the final GraphState dictionary.
    """
    initial_state = {
        "query": query,
        "resolved_ticker": None,
        "market_data": None,
        "fundamentals": None,
        "technical": None,
        "news": None,
        "synthesis": None,
        "force_refresh": force_refresh,
        "errors": [],
        "disambiguation_candidates": None
    }
    config = {}
    if os.getenv("LANGFUSE_PUBLIC_KEY"):
        from langfuse.langchain import CallbackHandler
        langfuse_handler = CallbackHandler()
        config["callbacks"] = [langfuse_handler]
        config["run_name"] = f"Invoke - {query}"  # Trace name goes here!
    result = await app.ainvoke(initial_state, config=config)
    return result
