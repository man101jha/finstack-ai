import yfinance as yf
import pandas as pd
from pydantic import BaseModel
from typing import List, Optional
from services.cache import cache_service, is_market_hours

class MarketDataError(Exception):
    """Custom exception wrapper for market data fetching failures."""
    pass

class OHLCPoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class MarketDataResult(BaseModel):
    symbol: str
    current_price: float
    day_change_percent: float
    fifty_two_week_high: float
    fifty_two_week_low: float
    volume: int
    market_cap: int
    history: List[OHLCPoint]

def fetch_market_data(symbol: str, force_refresh: bool = False) -> MarketDataResult:
    """
    Fetches market data for a given NSE symbol using yfinance.
    Appends the .NS suffix for Indian listed companies.
    """
    cache_key = f"market_data:{symbol.upper()}"
    if not force_refresh:
        cached = cache_service.get(cache_key)
        if cached:
            return MarketDataResult.model_validate_json(cached)
            
    ticker_symbol = f"{symbol}.NS"
    try:
        ticker = yf.Ticker(ticker_symbol)
        
        # Fetch 1-year OHLC history DataFrame to support 200-day SMA
        history = ticker.history(period="1y")
        
        if history.empty:
            raise MarketDataError(
                f"No history found for symbol '{symbol}'. "
                "The symbol may be invalid, delisted, or not listed on NSE."
            )
            
        # Attempt to fetch info, with fallback to empty dict if it fails/times out
        try:
            info = ticker.info
        except Exception:
            info = {}
            
        # current price resolution with fallback
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        if current_price is None:
            current_price = float(history["Close"].iloc[-1])
            
        # 52-week high resolution with fallback
        fifty_two_week_high = info.get("fiftyTwoWeekHigh")
        if fifty_two_week_high is None:
            fifty_two_week_high = float(history["High"].max())
            
        # 52-week low resolution with fallback
        fifty_two_week_low = info.get("fiftyTwoWeekLow")
        if fifty_two_week_low is None:
            fifty_two_week_low = float(history["Low"].min())
            
        # Day change percentage resolution with fallback
        day_change_percent = info.get("regularMarketChangePercent")
        if day_change_percent is None:
            if len(history) >= 2:
                prev_close = float(history["Close"].iloc[-2])
                last_close = float(history["Close"].iloc[-1])
                if prev_close != 0:
                    day_change_percent = ((last_close - prev_close) / prev_close) * 100
                else:
                    day_change_percent = 0.0
            else:
                day_change_percent = 0.0
                
        # Volume resolution with fallback
        volume = info.get("regularMarketVolume") or info.get("volume")
        if volume is None:
            volume = int(history["Volume"].iloc[-1])
            
        # Market Cap resolution with fallback
        market_cap = info.get("marketCap")
        if market_cap is None:
            market_cap = 0
            
        # Format history points
        history_points = []
        for index, row in history.iterrows():
            date_str = index.strftime("%Y-%m-%d")
            history_points.append(OHLCPoint(
                date=date_str,
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=int(row["Volume"])
            ))
            
        result = MarketDataResult(
            symbol=symbol,
            current_price=float(current_price),
            day_change_percent=float(day_change_percent),
            fifty_two_week_high=float(fifty_two_week_high),
            fifty_two_week_low=float(fifty_two_week_low),
            volume=int(volume),
            market_cap=int(market_cap),
            history=history_points
        )
        
        # Save to cache
        ttl = 300 if is_market_hours() else 3600
        cache_service.set(cache_key, result.model_dump_json(), ttl)
        return result
        
    except MarketDataError:
        raise
    except Exception as e:
        raise MarketDataError(f"Failed to fetch market data for '{symbol}': {str(e)}") from e
