import pytest
import re
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

FORBIDDEN_WORDS = [r"\bbuy\b", r"\bsell\b", r"\bhold\b", r"\brecommend", r"\binvest", r"\bundervalued\b", r"\bovervalued\b", r"\bstrong buy\b"]

def verify_no_recommendations(text: str):
    """Asserts that standard financial recommendation terminology is not present in the text."""
    lowered = text.lower()
    for pattern in FORBIDDEN_WORDS:
        match = re.search(pattern, lowered)
        assert not match, f"Forbidden recommendation pattern '{pattern}' found in report synthesis: '{text}'"

@pytest.mark.parametrize("symbol", ["TCS", "SBIN", "ITC"])
def test_report_synthesis_across_sectors(symbol):
    response = client.post("/analyze?stream=false", json={"query": symbol})
    assert response.status_code == 200
    data = response.json()
    
    # Verify graph execution resolved symbol and populated synthesis
    assert data["resolved_ticker"] == symbol
    assert data["synthesis"] is not None
    
    synthesis = data["synthesis"]
    assert "executive_summary" in synthesis
    assert "fundamentals_table" in synthesis
    assert "technical_read" in synthesis
    assert "news_sentiment_summary" in synthesis
    assert "points_to_note" in synthesis
    
    # Assert executive summary is a string and has content
    assert isinstance(synthesis["executive_summary"], str)
    assert len(synthesis["executive_summary"].strip()) > 0
    
    # Assert fundamentals table matches the schema
    assert isinstance(synthesis["fundamentals_table"], list)
    assert len(synthesis["fundamentals_table"]) > 0
    for entry in synthesis["fundamentals_table"]:
        assert "metric" in entry
        assert "value" in entry
        
    # Assert technical read and news summary are strings
    assert isinstance(synthesis["technical_read"], str)
    assert isinstance(synthesis["news_sentiment_summary"], str)
    assert isinstance(synthesis["points_to_note"], list)
    
    # Verify lack of recommendation terms across all generated content
    verify_no_recommendations(synthesis["executive_summary"])
    verify_no_recommendations(synthesis["technical_read"])
    verify_no_recommendations(synthesis["news_sentiment_summary"])
    for point in synthesis["points_to_note"]:
        verify_no_recommendations(point)
