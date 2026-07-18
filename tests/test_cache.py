import json
from fastapi.testclient import TestClient
from api.main import app
from services.cache import cache_service
from agents.fundamentals_agent import FundamentalsResult

client = TestClient(app)

def test_caching_hit_and_bypass():
    symbol = "TCS"
    
    # 1. Clear cache to start clean
    cache_service.clear()
    
    # 2. Run first analysis (populates cache)
    response_first = client.post("/analyze?stream=false", json={"query": symbol, "force_refresh": False})
    assert response_first.status_code == 200
    data_first = response_first.json()
    
    # Confirm it was populated in cache
    cache_key = f"fundamentals:{symbol}"
    cached_val = cache_service.get(cache_key)
    assert cached_val is not None
    
    # 3. Inject a distinct mocked P/E ratio value in the cache to verify cache hits
    mocked_fundamentals = data_first["fundamentals"].copy()
    mocked_fundamentals["pe"] = 999.99
    
    # Re-serialize and set cache
    mock_model = FundamentalsResult(**mocked_fundamentals)
    cache_service.set(cache_key, mock_model.model_dump_json(), 3600)
    
    # 4. Call /analyze with force_refresh=False (should hit cache)
    response_cached = client.post("/analyze?stream=false", json={"query": symbol, "force_refresh": False})
    assert response_cached.status_code == 200
    data_cached = response_cached.json()
    
    # The P/E value must reflect our injected cache value (999.99)
    assert data_cached["fundamentals"]["pe"] == 999.99
    
    # 5. Call /analyze with force_refresh=True (should bypass cache and refresh)
    response_refresh = client.post("/analyze?stream=false", json={"query": symbol, "force_refresh": True})
    assert response_refresh.status_code == 200
    data_refresh = response_refresh.json()
    
    # The P/E ratio must have been recalculated to the real value (not 999.99)
    assert data_refresh["fundamentals"]["pe"] != 999.99
    
    # Clean up cache at the end of the test
    cache_service.clear()
