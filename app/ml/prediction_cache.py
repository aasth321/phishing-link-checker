"""Small in-memory cache so repeated checks of the same URL are instant."""

from collections import OrderedDict
from copy import deepcopy
from threading import Lock
from time import monotonic


class PredictionCache:
    """
    Remembers recent model predictions.

    - Entries expire after `ttl_seconds`.
    - When full, the least recently used entry is removed.
    - Keys include the model version, so a retrained model never
      returns old answers.
    """

    def __init__(self, ttl_seconds: int = 300, max_entries: int = 1000):
        if ttl_seconds <= 0 or max_entries <= 0:
            raise ValueError("ttl_seconds and max_entries must be positive.")

        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._entries = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._lock = Lock()

    def get(self, key: tuple):
        """Return a stored result, or None if missing or expired."""
        with self._lock:
            cached = self._entries.get(key)

            if cached is None or monotonic() - cached[0] >= self.ttl_seconds:
                self._entries.pop(key, None)
                self._misses += 1
                return None

            self._entries.move_to_end(key)
            self._hits += 1
            return deepcopy(cached[1])

    def set(self, key: tuple, result: dict) -> None:
        """Store a result and drop the oldest entry when full."""
        with self._lock:
            self._entries[key] = (monotonic(), deepcopy(result))
            self._entries.move_to_end(key)

            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        """Remove all entries and reset the counters."""
        with self._lock:
            self._entries.clear()
            self._hits = 0
            self._misses = 0

    def stats(self) -> dict:
        """Return cache size and hit rate."""
        with self._lock:
            total = self._hits + self._misses
            return {
                "entries": len(self._entries),
                "max_entries": self.max_entries,
                "ttl_seconds": self.ttl_seconds,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(self._hits / total, 4) if total else 0.0,
            }


# One shared cache for the whole application.
prediction_cache = PredictionCache(ttl_seconds=300, max_entries=1000)
