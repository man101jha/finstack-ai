import os
import time
import httpx
import logging
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import List

logger = logging.getLogger("finstack-ai.fundamentals")

class FundamentalsError(Exception):
    """Custom exception raised for fundamentals scraping errors."""
    pass

class QuarterlyResult(BaseModel):
    quarter: str
    revenue: float
    net_profit: float
    opm_percent: float

class FundamentalsResult(BaseModel):
    symbol: str
    pe: float
    pb: float
    roe: float
    roce: float
    debt_to_equity: float
    current_ratio: float
    dividend_yield: float
    sales_growth_yoy: float
    sales_growth_3yr: float
    profit_growth_yoy: float
    profit_growth_3yr: float
    promoter_holding: float
    quarterly_results: List[QuarterlyResult]

def clean_value(val_str: str) -> float:
    """Helper to convert string numbers with commas/percents to float."""
    if not val_str or val_str.strip() in ("", "-", "N/A"):
        return 0.0
    val_str = val_str.replace(",", "").replace("%", "").strip()
    try:
        return float(val_str)
    except ValueError:
        return 0.0

from services.cache import cache_service

def fetch_fundamentals(symbol: str, force_refresh: bool = False) -> FundamentalsResult:
    """
    Scrapes company fundamentals from Screener.in for a given NSE symbol.
    Uses local HTML caching with a 24-hour TTL and polite rate limiting.
    """
    cache_key = f"fundamentals:{symbol.upper()}"
    if not force_refresh:
        cached = cache_service.get(cache_key)
        if cached:
            return FundamentalsResult.model_validate_json(cached)
            
    TTL_SECONDS = 86400  # 24 hours
    cache_dir = os.path.join("data", "cache", "screener")
    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(cache_dir, f"{symbol}.html")
    
    html_content = ""
    use_cache = False
    
    # Check if a valid cache file exists within the TTL
    if not force_refresh and os.path.exists(cache_file):
        mtime = os.path.getmtime(cache_file)
        if time.time() - mtime < TTL_SECONDS:
            use_cache = True
            with open(cache_file, "r", encoding="utf-8") as f:
                html_content = f.read()
                
    if not use_cache:
        # Polite delay to respect rate limits
        time.sleep(1.0)
        
        url = f"https://www.screener.in/company/{symbol}/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        max_retries = 3
        retry_delay = 2.0
        for attempt in range(max_retries):
            try:
                logger.info(f"Scraping Screener.in for symbol '{symbol}' (Attempt {attempt+1}/{max_retries})...")
                response = httpx.get(url, headers=headers, timeout=15.0)
                if response.status_code == 200:
                    html_content = response.text
                    logger.info(f"Successfully scraped Screener.in for symbol '{symbol}'")
                    break
                elif response.status_code == 404:
                    raise FundamentalsError(f"Company symbol '{symbol}' was not found on Screener.in.")
                elif response.status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                    logger.warning(f"Transient HTTP status {response.status_code} received. Retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2.0
                else:
                    raise FundamentalsError(
                        f"Screener.in returned status code {response.status_code} for symbol '{symbol}'."
                    )
            except (httpx.HTTPError, httpx.TimeoutException) as he:
                if attempt < max_retries - 1:
                    logger.warning(f"HTTP request failed: {str(he)}. Retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2.0
                else:
                    raise FundamentalsError(f"HTTP request failed for '{symbol}' after multiple retries: {str(he)}") from he
                    
        # Save the fetched HTML to cache
        with open(cache_file, "w", encoding="utf-8") as f:
            f.write(html_content)
    else:
        logger.info(f"Cache hit: Using local HTML cache for Screener.in scraping of '{symbol}'")
            
    # Parse the HTML content
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        
        # 1. Parse Top Ratios list
        ratios_dict = {}
        top_ratios = soup.find("ul", id="top-ratios")
        if not top_ratios:
            raise FundamentalsError(
                f"Failed to find '#top-ratios' list for symbol '{symbol}'. "
                "The Screener.in page format may have changed."
            )
            
        for li in top_ratios.find_all("li"):
            name_span = li.find("span", class_=["name"])
            value_span = li.find("span", class_=["number"])
            if name_span and value_span:
                name = name_span.text.strip().lower()
                val = clean_value(value_span.text)
                ratios_dict[name] = val
                
        # 2. Extract standard ratio fields
        pe = ratios_dict.get("stock p/e", 0.0)
        current_price = ratios_dict.get("current price", 0.0)
        book_value = ratios_dict.get("book value", 0.0)
        pb = (current_price / book_value) if book_value > 0 else 0.0
        roe = ratios_dict.get("roe", 0.0)
        roce = ratios_dict.get("roce", 0.0)
        dividend_yield = ratios_dict.get("dividend yield", 0.0)
        
        # 3. Parse Balance Sheet for Debt-to-Equity and Current Ratio
        balance_sheet = {}
        bs_sec = soup.find("section", id="balance-sheet")
        if not bs_sec:
            raise FundamentalsError(f"Failed to find '#balance-sheet' section for symbol '{symbol}'.")
        table = bs_sec.find("table")
        if table:
            for row in table.find_all("tr"):
                cols = [td.text.strip() for td in row.find_all(["td", "th"])]
                if cols and len(cols) > 1:
                    row_name = cols[0].replace("\xa0", "").replace("+", "").strip().lower()
                    latest_val = clean_value(cols[-1])
                    balance_sheet[row_name] = latest_val
                    
        borrowings = balance_sheet.get("borrowings", 0.0)
        equity_capital = balance_sheet.get("equity capital", 0.0)
        reserves = balance_sheet.get("reserves", 0.0)
        total_equity = equity_capital + reserves
        debt_to_equity = (borrowings / total_equity) if total_equity > 0 else 0.0
        
        other_liabilities = balance_sheet.get("other liabilities", 0.0)
        other_assets = balance_sheet.get("other assets", 0.0)
        current_ratio = (other_assets / other_liabilities) if other_liabilities > 0 else 0.0
        
        # 4. Parse P&L tables for Compounded Growth
        sales_growth_yoy = 0.0
        sales_growth_3yr = 0.0
        profit_growth_yoy = 0.0
        profit_growth_3yr = 0.0
        
        pl_sec = soup.find("section", id="profit-loss")
        if not pl_sec:
            raise FundamentalsError(f"Failed to find '#profit-loss' section for symbol '{symbol}'.")
        tables = pl_sec.find_all("table")
        for table in tables:
            headers = [th.text.strip().lower() for th in table.find_all("th")]
            if headers and "compounded sales growth" in headers[0]:
                for row in table.find_all("tr"):
                    cells = [td.text.strip() for td in row.find_all("td")]
                    if cells and len(cells) == 2:
                        name = cells[0].lower()
                        val = clean_value(cells[1])
                        if "3 years" in name:
                            sales_growth_3yr = val
                        elif "ttm" in name or "last year" in name:
                            sales_growth_yoy = val
            elif headers and "compounded profit growth" in headers[0]:
                for row in table.find_all("tr"):
                    cells = [td.text.strip() for td in row.find_all("td")]
                    if cells and len(cells) == 2:
                        name = cells[0].lower()
                        val = clean_value(cells[1])
                        if "3 years" in name:
                            profit_growth_3yr = val
                        elif "ttm" in name or "last year" in name:
                            profit_growth_yoy = val
                            
        # 5. Parse Shareholding Pattern for Promoter holding % (defaults to 0.0 if not listed)
        promoter_holding = 0.0
        sh_sec = soup.find("section", id="shareholding")
        if sh_sec:
            table = sh_sec.find("table")
            if table:
                for row in table.find_all("tr"):
                    cells = [td.text.strip() for td in row.find_all("td")]
                    if cells and len(cells) > 1:
                        row_name = cells[0].replace("\xa0", "").replace("+", "").strip().lower()
                        if "promoters" in row_name:
                            promoter_holding = clean_value(cells[-1])
                            break
                            
        # 6. Parse Quarterly results table
        quarterly_results = []
        quarters_sec = soup.find("section", id="quarters")
        if not quarters_sec:
            raise FundamentalsError(f"Failed to find '#quarters' section for symbol '{symbol}'.")
        table = quarters_sec.find("table")
        if table:
            thead = table.find("thead")
            tbody = table.find("tbody")
            if thead and tbody:
                headers = [th.text.strip() for th in thead.find_all("th")]
                num_cols = len(headers)
                if num_cols > 4:
                    sales_row = None
                    net_profit_row = None
                    opm_row = None
                    
                    for row in tbody.find_all("tr"):
                        cells = [td.text.strip() for td in row.find_all("td")]
                        if cells and len(cells) > 0:
                            row_name = cells[0].replace("\xa0", "").replace("+", "").strip().lower()
                            if row_name.startswith("sales") or row_name.startswith("revenue") or row_name.startswith("interest"):
                                if not sales_row:
                                    sales_row = cells
                            elif row_name.startswith("net profit"):
                                net_profit_row = cells
                            elif row_name.startswith("opm") or "margin" in row_name:
                                if not opm_row:
                                    opm_row = cells
                                    
                    if not sales_row:
                        # Fallback to the first row of table body if no matching label is found
                        for row in tbody.find_all("tr"):
                            cells = [td.text.strip() for td in row.find_all("td")]
                            if cells:
                                sales_row = cells
                                break
                                
                    if not opm_row:
                        # Default to 0.0 values if no margin row is listed (e.g. for banks)
                        opm_row = ["0.0"] * num_cols
                        
                    if not sales_row or not net_profit_row:
                        raise FundamentalsError(
                            f"Missing Sales/Revenue or Net Profit rows in Quarterly Results for '{symbol}'."
                        )
                        
                    # Extract the latest 4 columns
                    for i in range(-4, 0):
                        q_name = headers[i]
                        sales_val = clean_value(sales_row[i]) if len(sales_row) >= num_cols else 0.0
                        np_val = clean_value(net_profit_row[i]) if len(net_profit_row) >= num_cols else 0.0
                        opm_val = clean_value(opm_row[i]) if len(opm_row) >= num_cols else 0.0
                        
                        quarterly_results.append(QuarterlyResult(
                            quarter=q_name,
                            revenue=sales_val,
                            net_profit=np_val,
                            opm_percent=opm_val
                        ))
                else:
                    raise FundamentalsError(f"Fewer than 4 quarters of data available for '{symbol}'.")
            else:
                raise FundamentalsError(f"Quarterly Results table has invalid header/body structure for '{symbol}'.")
        else:
            raise FundamentalsError(f"Quarterly Results table missing for symbol '{symbol}'.")
            
        result = FundamentalsResult(
            symbol=symbol,
            pe=pe,
            pb=pb,
            roe=roe,
            roce=roce,
            debt_to_equity=debt_to_equity,
            current_ratio=current_ratio,
            dividend_yield=dividend_yield,
            sales_growth_yoy=sales_growth_yoy,
            sales_growth_3yr=sales_growth_3yr,
            profit_growth_yoy=profit_growth_yoy,
            profit_growth_3yr=profit_growth_3yr,
            promoter_holding=promoter_holding,
            quarterly_results=quarterly_results
        )
        cache_service.set(cache_key, result.model_dump_json(), 86400)
        return result
    except FundamentalsError:
        raise
    except Exception as e:
        raise FundamentalsError(f"Failed parsing fundamentals for '{symbol}': {str(e)}") from e
