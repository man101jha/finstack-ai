import os
import time
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_large_cap_fundamentals():
    symbol = "TCS"
    cache_path = os.path.join("data", "cache", "screener", f"{symbol}.html")
    
    # 1. Clear cache if exists for a fresh run
    if os.path.exists(cache_path):
        os.remove(cache_path)
        
    # 2. First call (should scrape and cache)
    response = client.get(f"/fundamentals/{symbol}")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == symbol
    assert "pe" in data
    assert "pb" in data
    assert "roe" in data
    assert "roce" in data
    assert "debt_to_equity" in data
    assert "current_ratio" in data
    assert "dividend_yield" in data
    assert "sales_growth_yoy" in data
    assert "sales_growth_3yr" in data
    assert "profit_growth_yoy" in data
    assert "profit_growth_3yr" in data
    assert "promoter_holding" in data
    assert "quarterly_results" in data
    assert len(data["quarterly_results"]) == 4
    
    # Verify cache file exists
    assert os.path.exists(cache_path)
    
    # 3. Second call (should hit cache)
    mtime_before = os.path.getmtime(cache_path)
    time.sleep(0.2)  # brief wait to ensure file mtime wouldn't match if rewritten
    
    response_cached = client.get(f"/fundamentals/{symbol}")
    assert response_cached.status_code == 200
    
    mtime_after = os.path.getmtime(cache_path)
    # The file mtime must be identical, indicating cache hit (no fetch/rewrite)
    assert mtime_before == mtime_after

def test_small_cap_fundamentals():
    # Use FILATEX (a small cap company)
    symbol = "FILATEX"
    cache_path = os.path.join("data", "cache", "screener", f"{symbol}.html")
    
    if os.path.exists(cache_path):
        os.remove(cache_path)
        
    response = client.get(f"/fundamentals/{symbol}")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == symbol
    assert "pe" in data
    assert "current_ratio" in data
    assert len(data["quarterly_results"]) == 4
    assert os.path.exists(cache_path)

def test_invalid_symbol_fundamentals():
    response = client.get("/fundamentals/INVALID999XYZ")
    assert response.status_code in (400, 404)
    data = response.json()
    assert "detail" in data
