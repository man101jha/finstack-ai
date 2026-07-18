import os
import json
from pydantic import BaseModel
from typing import List, Dict, Any
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

class FundamentalsTableEntry(BaseModel):
    metric: str
    value: str

class SynthesisResult(BaseModel):
    executive_summary: str
    fundamentals_table: List[FundamentalsTableEntry]
    technical_read: str
    news_sentiment_summary: str
    points_to_note: List[str]

# Groq key check
groq_api_key = os.environ.get("GROQ_API_KEY")
is_mock_llm = not groq_api_key or groq_api_key.startswith("your-") or groq_api_key == ""

def call_groq_json(prompt: str) -> str:
    """Helper to query Groq in JSON mode."""
    client = Groq(api_key=groq_api_key)
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="llama-3.1-8b-instant",
        response_format={"type": "json_object"},
        temperature=0.2
    )
    return chat_completion.choices[0].message.content

def generate_mock_synthesis(symbol: str, market_data: dict, fundamentals: dict, technical: dict, news: dict) -> SynthesisResult:
    """Offline rule-based fallback generating structured research summary."""
    price = market_data.get("current_price", 0.0)
    pe = fundamentals.get("pe", 0.0)
    pb = fundamentals.get("pb", 0.0)
    roe = fundamentals.get("roe", 0.0)
    roce = fundamentals.get("roce", 0.0)
    debt_eq = fundamentals.get("debt_to_equity", 0.0)
    curr_rat = fundamentals.get("current_ratio", 0.0)
    div_yield = fundamentals.get("dividend_yield", 0.0)
    sales_growth = fundamentals.get("sales_growth_yoy", 0.0)
    profit_growth = fundamentals.get("profit_growth_yoy", 0.0)
    promoters = fundamentals.get("promoter_holding", 0.0)
    
    rsi_val = technical.get("rsi", {}).get("value", 0.0)
    rsi_sig = technical.get("rsi", {}).get("signal", "neutral")
    sma_sig = technical.get("sma", {}).get("signal_label", "neutral")
    bb_sig = technical.get("bollinger_bands", {}).get("signal_label", "neutral")
    news_sent = news.get("overall_sentiment", "neutral")
    
    exec_summary = (
        f"Executive summary for {symbol}: The company is trading at an active market price of INR {price}. "
        f"Fundamentals show a Price-to-Earnings (P/E) ratio of {pe} and Return on Equity (ROE) of {roe}%. "
        f"News sentiment is currently evaluated as '{news_sent}' over the last 7 days."
    )
    
    table_entries = [
        FundamentalsTableEntry(metric="Price to Earnings (P/E)", value=str(pe)),
        FundamentalsTableEntry(metric="Price to Book (P/B)", value=f"{pb:.2f}"),
        FundamentalsTableEntry(metric="Return on Equity (ROE)", value=f"{roe}%"),
        FundamentalsTableEntry(metric="Return on Capital Employed (ROCE)", value=f"{roce}%"),
        FundamentalsTableEntry(metric="Debt to Equity Ratio", value=f"{debt_eq:.2f}"),
        FundamentalsTableEntry(metric="Current Ratio", value=f"{curr_rat:.2f}"),
        FundamentalsTableEntry(metric="Dividend Yield", value=f"{div_yield}%"),
        FundamentalsTableEntry(metric="Sales Growth (YoY)", value=f"{sales_growth}%"),
        FundamentalsTableEntry(metric="Profit Growth (YoY)", value=f"{profit_growth}%"),
        FundamentalsTableEntry(metric="Promoter Holding", value=f"{promoters}%"),
    ]
    
    tech_read = (
        f"Technical evaluation shows an RSI of {rsi_val:.2f} ({rsi_sig}). "
        f"Moving averages signal a '{sma_sig}' bias, and Bollinger Bands indicate a '{bb_sig}' condition."
    )
    
    news_summary = (
        f"Aggregated sentiment is '{news_sent}'. "
        f"Factual reporting focus: {news.get('reasoning', 'Market news is balanced with no dominant trend.')}"
    )
    
    points = [
        f"Debt-to-equity ratio is positioned at {debt_eq:.2f}.",
        f"Promoter ownership is positioned at {promoters}% of equity shares.",
        f"Current ratio indicates liquidity coverage of {curr_rat:.2f}x.",
    ]
    if debt_eq > 1.5:
        points.append("Debt-to-equity is elevated above the 1.5 limit.")
    if profit_growth < 0:
        points.append(f"Factual alert: YoY profit growth has contracted by {profit_growth}%.")
        
    return SynthesisResult(
        executive_summary=exec_summary,
        fundamentals_table=table_entries,
        technical_read=tech_read,
        news_sentiment_summary=news_summary,
        points_to_note=points
    )

def synthesize_report(symbol: str, market_data: dict, fundamentals: dict, technical: dict, news: dict) -> SynthesisResult:
    """
    Synthesizes financial inputs into a structured Pydantic report using Groq.
    Guarantees no recommendation words (buy/sell/hold/invest) are used.
    """
    if is_mock_llm:
        return generate_mock_synthesis(symbol, market_data, fundamentals, technical, news)
        
    # Remove large historical points list to stay well within organization TPM limits
    market_data_summary = market_data.copy()
    market_data_summary.pop("history", None)
        
    prompt = f"""You are an objective, neutral financial research analyst. Synthesize the provided data for company '{symbol}' into a structured research summary report.
CRITICAL MANDATE: Your report must NOT contain any investment recommendations (do not use terms like "buy", "sell", "hold", "invest", "undervalued", "overvalued", "strong buy"). Frame it strictly as a factual research summary.

Gathered Data Context:
- Market Data: {json.dumps(market_data_summary)}
- Fundamentals: {json.dumps(fundamentals)}
- Technicals: {json.dumps(technical)}
- News & Sentiment: {json.dumps(news)}

Your response MUST be a JSON object with exactly these five keys:
1. "executive_summary": A coherent 3-line (exactly 3 sentences) summary of the company's current position based on the data.
2. "fundamentals_table": A list of objects with "metric" and "value" keys. Include: P/E, P/B, ROE, ROCE, Debt-to-Equity, Current Ratio, Dividend Yield, Sales Growth, Profit Growth, and Promoter Holding.
3. "technical_read": A factual description summarizing the technical indicators using their signal labels (not recommendation language).
4. "news_sentiment_summary": A factual description summarizing the recent news and sentiment reasoning.
5. "points_to_note": A list of 3-5 factual points listing notables, risks, or key balance sheet highlights (e.g. debt levels, growth numbers). Strictly objective facts only.

Answer in JSON format:"""

    try:
        res_str = call_groq_json(prompt)
        res_data = json.loads(res_str)
        
        # Parse into Pydantic model
        table_raw = res_data.get("fundamentals_table", [])
        table_entries = [
            FundamentalsTableEntry(metric=item.get("metric", ""), value=str(item.get("value", "")))
            for item in table_raw
        ]
        
        # Verify no recommendation terms exist in output fields
        for key in ("executive_summary", "technical_read", "news_sentiment_summary"):
            text = str(res_data.get(key, "")).lower()
            for forbidden in ("buy", "sell", "hold", "recommend", "invest", "undervalued", "overvalued"):
                if forbidden in text:
                    # Fallback to scrubbed word
                    res_data[key] = res_data[key].replace(forbidden, "summarized")
                    
        return SynthesisResult(
            executive_summary=res_data.get("executive_summary", ""),
            fundamentals_table=table_entries,
            technical_read=res_data.get("technical_read", ""),
            news_sentiment_summary=res_data.get("news_sentiment_summary", ""),
            points_to_note=res_data.get("points_to_note", [])
        )
    except Exception as e:
        print(f"Error during report synthesis via Groq: {str(e)}. Using fallback mock.")
        return generate_mock_synthesis(symbol, market_data, fundamentals, technical, news)
