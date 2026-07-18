import os
import time
import datetime
import json
import httpx
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import List
from groq import Groq
from dotenv import load_dotenv
from services.cache import cache_service

# Load local environment if available
load_dotenv()

class NewsArticle(BaseModel):
    headline: str
    source: str
    summary: str
    url: str

class NewsResult(BaseModel):
    symbol: str
    overall_sentiment: str
    reasoning: str
    articles: List[NewsArticle]

# Check LLM key availability
groq_api_key = os.environ.get("GROQ_API_KEY")
is_mock_llm = not groq_api_key or groq_api_key.startswith("your-") or groq_api_key == ""

def call_groq_llm(prompt: str, json_mode: bool = False) -> str:
    """Helper to call Groq API completions."""
    if is_mock_llm:
        return "{}"
    client = Groq(api_key=groq_api_key)
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="llama-3.1-8b-instant",
        response_format={"type": "json_object"} if json_mode else None,
        temperature=0.2
    )
    return chat_completion.choices[0].message.content

def fetch_google_news_rss(symbol: str) -> List[dict]:
    """Fallback fetcher using Google News RSS parser (XML)."""
    url = f"https://news.google.com/rss/search?q={symbol}+stock+India&hl=en-IN&gl=IN&ceid=IN:en"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = httpx.get(url, headers=headers, timeout=10.0)
        if response.status_code != 200:
            return []
            
        root = ET.fromstring(response.content)
        articles = []
        for item in root.findall(".//item")[:10]:
            title = item.find("title").text if item.find("title") is not None else ""
            link = item.find("link").text if item.find("link") is not None else ""
            source = item.find("source").text if item.find("source") is not None else "Google News"
            
            articles.append({
                "title": title,
                "link": link,
                "source": source
            })
        return articles
    except Exception:
        return []

def fetch_news_articles(symbol: str) -> List[dict]:
    """Fetches articles from NewsAPI with a fallback to Google News RSS."""
    news_api_key = os.environ.get("NEWS_API_KEY")
    # If NewsAPI key is a placeholder or empty, use fallback directly
    if not news_api_key or news_api_key.startswith("your-") or news_api_key == "":
        return fetch_google_news_rss(symbol)
        
    from_date = (datetime.date.today() - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    # Query tailored for Indian markets
    query = f'("{symbol}" OR "{symbol} Share") AND (stock OR market OR earnings OR profit OR BSE OR NSE)'
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "from": from_date,
        "sortBy": "publishedAt",
        "language": "en",
        "apiKey": news_api_key
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = httpx.get(url, params=params, headers=headers, timeout=12.0)
        if response.status_code == 200:
            data = response.json()
            articles = []
            for item in data.get("articles", [])[:10]:
                articles.append({
                    "title": item.get("title", ""),
                    "link": item.get("url", ""),
                    "source": item.get("source", {}).get("name", "NewsAPI")
                })
            return articles
        else:
            # Fallback on HTTP errors
            return fetch_google_news_rss(symbol)
    except Exception:
        return fetch_google_news_rss(symbol)

def summarize_article(title: str, source: str) -> str:
    """Uses Groq to generate a 1-2 line factual summary of the headline."""
    if is_mock_llm:
        clean_title = title.split(" - ")[0].strip()
        return f"Recent report from {source} regarding: {clean_title}."
        
    prompt = f"""You are a factual financial assistant. Summarize the following news headline and source in exactly 1 to 2 lines. Do not add any commentary, analysis, or opinion. Focus only on the facts.

Headline: {title}
Source: {source}"""
    try:
        summary = call_groq_llm(prompt).strip()
        # Ensure it fits in 1-2 lines and strip any LLM fluff
        return summary
    except Exception:
        clean_title = title.split(" - ")[0].strip()
        return f"Recent report from {source} regarding: {clean_title}."

def aggregate_sentiment(symbol: str, articles: List[dict]) -> tuple:
    """Uses Groq to aggregate article summaries into an overall sentiment score and reasoning."""
    if not articles:
        return "neutral", "No recent news found for this company."
        
    summaries_text = "\n".join([f"- Source: {a['source']} | Summary: {a['summary']}" for a in articles])
    
    if is_mock_llm:
        # Rule-based mock fallback
        pos_words = ["gain", "rise", "up", "jump", "high", "growth", "bullish", "rebound", "climb", "positive", "profit", "buy"]
        neg_words = ["loss", "fall", "down", "drop", "low", "crash", "bearish", "slide", "decline", "decrease", "poor", "sell"]
        
        pos_count = 0
        neg_count = 0
        for a in articles:
            text = (a["title"] + " " + a["summary"]).lower()
            pos_count += sum(1 for w in pos_words if w in text)
            neg_count += sum(1 for w in neg_words if w in text)
            
        if pos_count > neg_count:
            return "bullish", "Aggregated sentiment is bullish. Positive keywords outweighed negative indicators in the headlines."
        elif neg_count > pos_count:
            return "bearish", "Aggregated sentiment is bearish. Challenging market indicators and downward pressure dominate recent coverage."
        else:
            return "neutral", "Aggregated sentiment is neutral. The recent news coverage presents a balanced view with no clear directional bias."
            
    prompt = f"""You are an expert financial analyst. Analyze the following news summaries for the company '{symbol}' and aggregate them into an overall sentiment label: 'bullish', 'neutral', or 'bearish'. Also provide a short, concise reasoning string (1-2 sentences) explaining your decision.

Summaries:
{summaries_text}

Return your response in JSON format with exactly two keys: "overall_sentiment" and "reasoning".
"overall_sentiment" must be exactly one of: "bullish", "neutral", "bearish".
"reasoning" must be a short string.
"""
    try:
        res_str = call_groq_llm(prompt, json_mode=True)
        res_data = json.loads(res_str)
        sentiment = res_data.get("overall_sentiment", "neutral").lower()
        if sentiment not in ("bullish", "neutral", "bearish"):
            sentiment = "neutral"
        reasoning = res_data.get("reasoning", "Parsed coverage contains balanced sentiments.")
        return sentiment, reasoning
    except Exception as e:
        return "neutral", f"Failed to aggregate sentiment due to error: {str(e)}"

def get_news_sentiment(symbol: str, force_refresh: bool = False) -> NewsResult:
    """Main function to fetch, summarize, and aggregate news sentiment."""
    cache_key = f"news:{symbol.upper()}"
    if not force_refresh:
        cached = cache_service.get(cache_key)
        if cached:
            return NewsResult.model_validate_json(cached)
            
    raw_articles = fetch_news_articles(symbol)
    
    # Process and summarize each article
    processed_articles = []
    for art in raw_articles:
        # Rate limit between summaries if active LLM is used
        if not is_mock_llm:
            time.sleep(0.3)
            
        summary = summarize_article(art["title"], art["source"])
        processed_articles.append(NewsArticle(
            headline=art["title"],
            source=art["source"],
            summary=summary,
            url=art["link"]
        ))
        
    # Aggregate sentiment
    # We must convert processed articles back to simple dicts for aggregation helper
    articles_dicts = []
    for idx, art in enumerate(raw_articles):
        articles_dicts.append({
            "title": art["title"],
            "source": art["source"],
            "summary": processed_articles[idx].summary
        })
        
    sentiment, reasoning = aggregate_sentiment(symbol, articles_dicts)
    
    result = NewsResult(
        symbol=symbol,
        overall_sentiment=sentiment,
        reasoning=reasoning,
        articles=processed_articles
    )
    
    # Cache for 1 hour (3600 seconds)
    cache_service.set(cache_key, result.model_dump_json(), 3600)
    return result
