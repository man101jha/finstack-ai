import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_analyze_tcs_success():
    """Verify that a direct search for 'TCS' populates all 4 agent results successfully."""
    response = client.post("/analyze?stream=false", json={"query": "TCS"})
    assert response.status_code == 200
    data = response.json()
    
    assert data["resolved_ticker"] == "TCS"
    assert data["market_data"] is not None
    assert data["fundamentals"] is not None
    assert data["technical"] is not None
    assert data["news"] is not None
    assert len(data["errors"]) == 0
    assert data["disambiguation_candidates"] is None
    
    # Assert fields are populated
    assert data["market_data"]["symbol"] == "TCS"
    assert data["fundamentals"]["symbol"] == "TCS"
    assert data["technical"]["symbol"] == "TCS"
    assert data["news"]["symbol"] == "TCS"

def test_analyze_disambiguation():
    """Verify that an ambiguous query like 'TATA' short-circuits and returns candidates."""
    response = client.post("/analyze?stream=false", json={"query": "TATA"})
    assert response.status_code == 200
    data = response.json()
    
    assert data["resolved_ticker"] is None
    assert data["disambiguation_candidates"] is not None
    assert len(data["disambiguation_candidates"]) > 1
    assert "TCS" in data["disambiguation_candidates"]
    assert "TATASTEEL" in data["disambiguation_candidates"]
    
    # None of the execution nodes should have run
    assert data["market_data"] is None
    assert data["fundamentals"] is None
    assert data["technical"] is None
    assert data["news"] is None

def test_analyze_partial_failure():
    """Verify that if one node fails (e.g. News Agent), the graph still succeeds with partial results."""
    with patch("core.orchestrator.get_news_sentiment", side_effect=Exception("Simulated News API failure")):
        response = client.post("/analyze?stream=false", json={"query": "TCS"})
        assert response.status_code == 200
        data = response.json()
        
        # Metadata and other successful agents should be present
        assert data["resolved_ticker"] == "TCS"
        assert data["market_data"] is not None
        assert data["fundamentals"] is not None
        assert data["technical"] is not None
        
        # Failed agent result must be None
        assert data["news"] is None
        
        # Check that error was captured in state.errors
        assert len(data["errors"]) > 0
        assert any("News Agent failed" in err for err in data["errors"])

def test_analyze_fundamentals_failure():
    """Verify that if the Fundamentals Agent fails, the graph still succeeds and synthesizes a report without fundamentals."""
    with patch("core.orchestrator.fetch_fundamentals", side_effect=Exception("Simulated Fundamentals scraper failure")):
        response = client.post("/analyze?stream=false", json={"query": "TCS"})
        assert response.status_code == 200
        data = response.json()
        
        # Successful agents and metadata should be populated
        assert data["resolved_ticker"] == "TCS"
        assert data["market_data"] is not None
        assert data["technical"] is not None
        assert data["news"] is not None
        
        # Failed agent result must be None
        assert data["fundamentals"] is None
        
        # Synthesis report must still be generated using remaining data
        assert data["synthesis"] is not None
        assert isinstance(data["synthesis"]["executive_summary"], str)
        
        # Error must be logged in state.errors
        assert len(data["errors"]) > 0
        assert any("Fundamentals Agent failed" in err for err in data["errors"])
