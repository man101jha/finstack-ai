import pandas as pd
import pandas_ta_classic
from pydantic import BaseModel
from typing import List, Optional

class RsiResult(BaseModel):
    value: float
    signal: str

class MacdResult(BaseModel):
    macd: float
    signal: float
    histogram: float
    signal_label: str

class SmaResult(BaseModel):
    sma_50: float
    sma_200: float
    signal_label: str

class BollingerBandsResult(BaseModel):
    lower: float
    middle: float
    upper: float
    signal_label: str

class TechnicalResult(BaseModel):
    symbol: str
    close_price: float
    rsi: RsiResult
    macd: MacdResult
    sma: SmaResult
    bollinger_bands: BollingerBandsResult

def calculate_technical_indicators(symbol: str, history_points: List) -> TechnicalResult:
    """
    Computes technical indicators on historical OHLC data.
    Input: symbol (str) and history_points (list of OHLCPoint models/dicts).
    """
    if not history_points:
        raise ValueError(f"No history points provided for technical analysis on '{symbol}'.")
        
    # Convert list of points to a Pandas DataFrame
    data_list = []
    for pt in history_points:
        # Support both Pydantic models and raw dicts
        if hasattr(pt, "model_dump"):
            data_list.append(pt.model_dump())
        else:
            data_list.append(dict(pt))
            
    df = pd.DataFrame(data_list)
    df.set_index(pd.to_datetime(df["date"]), inplace=True)
    
    # 1. RSI(14)
    rsi_series = df.ta.rsi(length=14)
    rsi_val = 0.0
    rsi_signal = "insufficient data"
    
    if rsi_series is not None and not rsi_series.empty:
        last_rsi = rsi_series.iloc[-1]
        if not pd.isna(last_rsi):
            rsi_val = float(last_rsi)
            if rsi_val > 70:
                rsi_signal = "overbought"
            elif rsi_val < 30:
                rsi_signal = "oversold"
            else:
                rsi_signal = "neutral"
                
    # 2. MACD(12, 26, 9)
    macd_df = df.ta.macd(fast=12, slow=26, signal=9)
    macd_val = 0.0
    macd_sig_val = 0.0
    macd_hist_val = 0.0
    macd_signal_label = "insufficient data"
    
    if macd_df is not None and not macd_df.empty:
        # Col names: 'MACD_12_26_9', 'MACDh_12_26_9', 'MACDs_12_26_9'
        m_col = 'MACD_12_26_9'
        h_col = 'MACDh_12_26_9'
        s_col = 'MACDs_12_26_9'
        
        if m_col in macd_df.columns and s_col in macd_df.columns:
            m_val = macd_df[m_col].iloc[-1]
            s_val = macd_df[s_col].iloc[-1]
            h_val = macd_df[h_col].iloc[-1] if h_col in macd_df.columns else 0.0
            
            if not pd.isna(m_val) and not pd.isna(s_val):
                macd_val = float(m_val)
                macd_sig_val = float(s_val)
                macd_hist_val = float(h_val)
                
                if macd_val > macd_sig_val:
                    macd_signal_label = "bullish crossover"
                elif macd_val < macd_sig_val:
                    macd_signal_label = "bearish crossover"
                else:
                    macd_signal_label = "neutral"
                    
    # 3. SMA(50) & SMA(200)
    sma_50_val = 0.0
    sma_200_val = 0.0
    sma_signal_label = "insufficient data"
    
    # We ensure we have enough data for 50 SMA
    if len(df) >= 50:
        sma_50_series = df.ta.sma(length=50)
        # pandas-ta can fall back to df if it fails, so check type
        if sma_50_series is not None and not isinstance(sma_50_series, pd.DataFrame):
            sma_50_val = float(sma_50_series.iloc[-1])
            
    # We ensure we have enough data for 200 SMA
    if len(df) >= 200:
        sma_200_series = df.ta.sma(length=200)
        if sma_200_series is not None and not isinstance(sma_200_series, pd.DataFrame):
            sma_200_val = float(sma_200_series.iloc[-1])
            
    if sma_50_val > 0.0 and sma_200_val > 0.0:
        if sma_50_val > sma_200_val:
            sma_signal_label = "golden cross bullish bias"
        elif sma_50_val < sma_200_val:
            sma_signal_label = "death cross bearish bias"
        else:
            sma_signal_label = "neutral"
            
    # 4. Bollinger Bands(20, 2)
    bb_lower = 0.0
    bb_middle = 0.0
    bb_upper = 0.0
    bb_signal_label = "insufficient data"
    close_price = float(df["close"].iloc[-1])
    
    if len(df) >= 20:
        bb_df = df.ta.bbands(length=20, std=2)
        if bb_df is not None and not bb_df.empty:
            # Col names: 'BBL_20_2.0', 'BBM_20_2.0', 'BBU_20_2.0'
            l_col = 'BBL_20_2.0'
            m_col = 'BBM_20_2.0'
            u_col = 'BBU_20_2.0'
            
            if l_col in bb_df.columns and u_col in bb_df.columns:
                lower_val = bb_df[l_col].iloc[-1]
                mid_val = bb_df[m_col].iloc[-1]
                up_val = bb_df[u_col].iloc[-1]
                
                if not pd.isna(lower_val) and not pd.isna(up_val):
                    bb_lower = float(lower_val)
                    bb_middle = float(mid_val)
                    bb_upper = float(up_val)
                    
                    if close_price > bb_upper:
                        bb_signal_label = "upper band breakout (overbought)"
                    elif close_price < bb_lower:
                        bb_signal_label = "lower band breakout (oversold)"
                    else:
                        bb_signal_label = "inside bands"
                        
    return TechnicalResult(
        symbol=symbol,
        close_price=close_price,
        rsi=RsiResult(value=rsi_val, signal=rsi_signal),
        macd=MacdResult(
            macd=macd_val,
            signal=macd_sig_val,
            histogram=macd_hist_val,
            signal_label=macd_signal_label
        ),
        sma=SmaResult(
            sma_50=sma_50_val,
            sma_200=sma_200_val,
            signal_label=sma_signal_label
        ),
        bollinger_bands=BollingerBandsResult(
            lower=bb_lower,
            middle=bb_middle,
            upper=bb_upper,
            signal_label=bb_signal_label
        )
    )
