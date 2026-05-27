"""
Simple in-memory cache with TTL (time-to-live) support.
Used to avoid redundant computations for repeated queries.
"""

import hashlib
import time
from collections import OrderedDict
from app.utils.logger import get_logger

logger = get_logger("cache")


class QueryCache:
    """LRU cache with TTL expiration for financial query results."""

    def __init__(self, max_size: int = 100, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl = ttl_seconds
        self._cache: OrderedDict = OrderedDict()
        self._timestamps: dict = {}

    def _make_key(self, query: str, income: float = 0, risk_appetite: str = "") -> str:
        """Generate a deterministic cache key from query parameters."""
        raw = f"{query.lower().strip()}|{income}|{risk_appetite}"
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, query: str, income: float = 0, risk_appetite: str = ""):
        """Look up a cached result. Returns None if not found or expired."""
        key = self._make_key(query, income, risk_appetite)

        if key not in self._cache:
            return None

        # Check TTL
        if time.time() - self._timestamps[key] > self.ttl:
            self._evict(key)
            logger.debug(f"Cache entry expired for key {key[:8]}...")
            return None

        # Move to end (most recently used)
        self._cache.move_to_end(key)
        logger.debug(f"Cache hit for key {key[:8]}...")
        return self._cache[key]

    def put(self, query: str, result: dict, income: float = 0, risk_appetite: str = ""):
        """Store a result in the cache."""
        key = self._make_key(query, income, risk_appetite)

        # Evict oldest if at capacity
        if len(self._cache) >= self.max_size:
            oldest_key = next(iter(self._cache))
            self._evict(oldest_key)

        self._cache[key] = result
        self._timestamps[key] = time.time()
        logger.debug(f"Cached result for key {key[:8]}...")

    def _evict(self, key: str):
        """Remove a single entry from the cache."""
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def clear(self):
        """Empty the entire cache."""
        self._cache.clear()
        self._timestamps.clear()
        logger.info("Cache cleared")

    @property
    def size(self) -> int:
        return len(self._cache)
