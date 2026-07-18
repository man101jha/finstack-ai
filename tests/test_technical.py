import pandas as pd
import pandas_ta_classic
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_technical_analysis_endpoint():
    symbol = "TCS"
    response = client.get(f"/technical/{symbol}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["symbol"] == symbol
    assert "close_price" in data
    assert "rsi" in data
    assert "macd" in data
    assert "sma" in data
    assert "bollinger_bands" in data
    
    # Check structures
    assert "value" in data["rsi"]
    assert "signal" in data["rsi"]
    assert "macd" in data["macd"]
    assert "signal" in data["macd"]
    assert "signal_label" in data["macd"]
    assert "sma_50" in data["sma"]
    assert "sma_200" in data["sma"]
    assert "signal_label" in data["sma"]
    assert "lower" in data["bollinger_bands"]
    assert "upper" in data["bollinger_bands"]
    assert "signal_label" in data["bollinger_bands"]

def test_indicator_value_verification():
    # Fetch market data first
    symbol = "INFY"
    
    # 1. Fetch raw market data through API
    market_response = client.get(f"/market-data/{symbol}")
    assert market_response.status_code == 200
    market_data = market_response.json()
    history = market_data["history"]
    
    # 2. Get technical indicators through API
    tech_response = client.get(f"/technical/{symbol}")
    assert tech_response.status_code == 200
    tech_data = tech_response.json()
    
    # 3. Perform identical calculation manually using pandas-ta-classic on the history we just got
    df = pd.DataFrame(history)
    df.set_index(pd.to_datetime(df["date"]), inplace=True)
    
    expected_rsi = df.ta.rsi(length=14)
    expected_sma_50 = df.ta.sma(length=50)
    expected_sma_200 = df.ta.sma(length=200)
    expected_bb = df.ta.bbands(length=20, std=2)
    expected_macd = df.ta.macd(fast=12, slow=26, signal=9)
    
    # Compare latest values
    assert float(tech_data["rsi"]["value"]) == pytest.approx(float(expected_rsi.iloc[-1]))
    assert float(tech_data["sma"]["sma_50"]) == pytest.approx(float(expected_sma_50.iloc[-1]))
    
    # If INFY has enough history (1y has 250 points, so yes), compare SMA 200
    if len(df) >= 200:
        assert float(tech_data["sma"]["sma_200"]) == pytest.approx(float(expected_sma_200.iloc[-1]))
        
    assert float(tech_data["bollinger_bands"]["lower"]) == pytest.approx(float(expected_bb["BBL_20_2.0"].iloc[-1]))
    assert float(tech_data["bollinger_bands"]["upper"]) == pytest.approx(float(expected_bb["BBU_20_2.0"].iloc[-1]))
    assert float(tech_data["macd"]["macd"]) == pytest.approx(float(expected_macd["MACD_12_26_9"].iloc[-1]))
