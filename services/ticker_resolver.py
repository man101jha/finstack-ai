from typing import Tuple, List, Optional

# A known reference mapping of common Indian stocks for disambiguation
KNOWN_COMPANIES = {
    "TCS": "TCS",
    "TATA CONSULTANCY SERVICES": "TCS",
    "RELIANCE": "RELIANCE",
    "RELIANCE INDUSTRIES": "RELIANCE",
    "INFY": "INFY",
    "INFOSYS": "INFOSYS",
    "TATASTEEL": "TATASTEEL",
    "TATA STEEL": "TATASTEEL",
    "TATAMOTORS": "TATAMOTORS",
    "TATA MOTORS": "TATAMOTORS",
    "TATAPOWER": "TATAPOWER",
    "TATA POWER": "TATAPOWER",
    "FILATEX": "FILATEX",
    "FILATEX INDIA": "FILATEX",
    "WIPRO": "WIPRO",
    "HDFCBANK": "HDFCBANK",
    "HDFC BANK": "HDFCBANK",
    "SBIN": "SBIN",
    "STATE BANK OF INDIA": "SBIN",
}

def resolve_ticker(symbol: str) -> str:
    """
    Standard cleaning and direct resolution of ticker.
    Maintains compatibility with existing routes and agents.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string")
    
    cleaned = symbol.strip().upper()
    if cleaned.endswith(".NS"):
        cleaned = cleaned[:-3]
    elif cleaned.endswith(".BO"):
        cleaned = cleaned[:-3]
        
    valid_chars = "".join(c for c in cleaned if c.isalnum() or c in ("-", "&"))
    if not valid_chars:
        raise ValueError(f"Invalid symbol: {symbol}")
        
    return valid_chars

def resolve_ticker_with_disambiguation(query: str) -> Tuple[Optional[str], Optional[List[str]]]:
    """
    Resolves free-text company queries to NSE symbols.
    Returns:
        (resolved_ticker, None) if resolved successfully.
        (None, candidates_list) if the query is ambiguous.
    Raises:
        ValueError if the query cannot be resolved or is invalid.
    """
    if not query or not isinstance(query, str):
        raise ValueError("Query must be a non-empty string")
        
    cleaned_query = query.strip().upper()
    
    # 1. Direct match check
    if cleaned_query in KNOWN_COMPANIES:
        return KNOWN_COMPANIES[cleaned_query], None
        
    # Check resolved standard formats (e.g. INFY.NS)
    try:
        standard_symbol = resolve_ticker(query)
        if standard_symbol in KNOWN_COMPANIES.values():
            return standard_symbol, None
    except ValueError:
        pass
        
    # 2. Substring matching check (disambiguation)
    candidates = set()
    for name, ticker in KNOWN_COMPANIES.items():
        if cleaned_query in name:
            candidates.add(ticker)
            
    if len(candidates) == 1:
        return list(candidates)[0], None
    elif len(candidates) > 1:
        return None, sorted(list(candidates))
        
    # 3. Fallback: If no matches are found in our registry, but the query itself is a valid alphanumeric ticker,
    # we assume it is a direct symbol.
    try:
        fallback_symbol = resolve_ticker(query)
        return fallback_symbol, None
    except ValueError as ve:
        raise ValueError(f"Could not resolve query '{query}' to any company or valid ticker.") from ve
