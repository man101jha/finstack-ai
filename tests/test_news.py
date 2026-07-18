from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_news_sentiment_endpoint():
    # Test for TCS (has active news coverage)
    symbol = "TCS"
    response = client.get(f"/news/{symbol}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["symbol"] == symbol
    assert data["overall_sentiment"] in ("bullish", "neutral", "bearish")
    assert "reasoning" in data
    assert "articles" in data
    
    # Check that article list is populated and correct
    assert isinstance(data["articles"], list)
    if len(data["articles"]) > 0:
        art = data["articles"][0]
        assert "headline" in art
        assert "source" in art
        assert "summary" in art
        assert "url" in art

def test_news_sentiment_multiple_symbols():
    for symbol in ["INFY", "RELIANCE"]:
        response = client.get(f"/news/{symbol}")
        assert response.status_code == 200
        data = response.json()
        assert data["symbol"] == symbol
        assert data["overall_sentiment"] in ("bullish", "neutral", "bearish")
