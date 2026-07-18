import os
import time
import datetime
import redis
from typing import Optional

def is_market_hours() -> bool:
    """
    Checks if the current time falls within Indian market hours (NSE/BSE).
    Market hours: Monday to Friday, 9:15 AM to 3:30 PM IST (UTC +5:30).
    """
    tz_offset = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(tz_offset)
    
    # Weekends are closed (5 = Saturday, 6 = Sunday)
    if now_ist.weekday() >= 5:
        return False
        
    market_start = now_ist.replace(hour=9, minute=15, second=0, microsecond=0)
    market_end = now_ist.replace(hour=15, minute=30, second=0, microsecond=0)
    
    return market_start <= now_ist <= market_end

# Local in-memory caching fallback
_in_memory_cache = {}
_in_memory_ttls = {}

class CacheService:
    def __init__(self):
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
        try:
            # Set short connect/socket timeouts so fallback registers quickly
            self.client = redis.from_url(redis_url, socket_connect_timeout=1.0, socket_timeout=1.0)
            self.client.ping()
            self.enabled = True
            print(f"Redis Cache connection successful at: {redis_url}")
        except Exception:
            self.client = None
            self.enabled = False
            print("[WARNING] Redis server not active. Falling back to local in-memory caching.")

    def get(self, key: str) -> Optional[str]:
        """Fetches a key value from the cache."""
        if self.enabled:
            try:
                val = self.client.get(key)
                if val:
                    return val.decode("utf-8")
                return None
            except Exception:
                pass
                
        # In-memory fallback
        if key in _in_memory_cache:
            expire_at = _in_memory_ttls.get(key, 0.0)
            if expire_at == 0.0 or time.time() < expire_at:
                return _in_memory_cache[key]
            else:
                # Cache expired
                _in_memory_cache.pop(key, None)
                _in_memory_ttls.pop(key, None)
        return None

    def set(self, key: str, value: str, ttl: int):
        """Sets a key value in cache with a TTL (seconds)."""
        if self.enabled:
            try:
                self.client.set(key, value, ex=ttl)
                return
            except Exception:
                pass
                
        # In-memory fallback
        _in_memory_cache[key] = value
        _in_memory_ttls[key] = time.time() + ttl

    def clear(self):
        """Clear cache (mostly for tests)."""
        if self.enabled:
            try:
                self.client.flushdb()
            except Exception:
                pass
        _in_memory_cache.clear()
        _in_memory_ttls.clear()

# Global Singleton instance
cache_service = CacheService()
