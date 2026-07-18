from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_valid_symbols():
    for symbol in ["TCS", "RELIANCE", "INFY"]:
        response = client.get(f"/market-data/{symbol}")
        assert response.status_code == 200
        data = response.json()
        assert data["symbol"] == symbol
        assert "current_price" in data
        assert "day_change_percent" in data
        assert "fifty_two_week_high" in data
        assert "fifty_two_week_low" in data
        assert "volume" in data
        assert "market_cap" in data
        assert "history" in data
        
        # Verify history structure
        assert isinstance(data["history"], list)
        assert len(data["history"]) > 0
        first_point = data["history"][0]
        assert "date" in first_point
        assert "open" in first_point
        assert "high" in first_point
        assert "low" in first_point
        assert "close" in first_point
        assert "volume" in first_point

def test_invalid_symbol():
    response = client.get("/market-data/INVALID123XYZ")
    # Should fail with 400 (if invalid string) or 404 (if not found on Yahoo Finance)
    assert response.status_code in (400, 404)
    data = response.json()
    assert "detail" in data
