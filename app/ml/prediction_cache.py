
"""In-memory TTL and LRU cache for Day 2 predictions."""

from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic

from app.data.preprocessing import normalize_url
from app.ml.predict_day2 import (
    DAY2_MODEL_VERSION,
    predict_day2_url,
)


class PredictionCache:
    """Thread-safe bounded cache with TTL and model-version invalidation."""

    def __init__(
        self,
        ttl_seconds: int = 300,
        max_entries: int = 1000,
    ):
        if ttl_seconds <= 0:
            raise ValueError("TTL must be greater than zero.")

        if max_entries <= 0:
            raise ValueError("Maximum entries must be greater than zero.")

        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries

        self._entries = OrderedDict()
        self._active_model_version = None
        self._hits = 0
        self._misses = 0

        self._lock = RLock()

    def _check_model_version(self, model_version: str):
        """Clear old entries when the active model version changes."""

        if self._active_model_version != model_version:
            self._entries.clear()
            self._active_model_version = model_version

    def get(self, url: str, model_version: str):
        """Retrieve a valid cached prediction."""

        key = (url, model_version)

        with self._lock:
            self._check_model_version(model_version)

            cached = self._entries.get(key)

            if cached is None:
                self._misses += 1
                return None

            created_at, result = cached

            if monotonic() - created_at >= self.ttl_seconds:
                del self._entries[key]
                self._misses += 1
                return None

            self._entries.move_to_end(key)
            self._hits += 1

            # Prevent callers from modifying the stored cache object.
            return deepcopy(result)

    def set(
        self,
        url: str,
        model_version: str,
        result: dict,
    ):
        """Save a prediction and enforce the cache size limit."""

        key = (url, model_version)

        with self._lock:
            self._check_model_version(model_version)

            self._entries[key] = (
                monotonic(),
                deepcopy(result),
            )

            self._entries.move_to_end(key)

            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def clear(self):
        """Remove all entries and reset statistics."""

        with self._lock:
            self._entries.clear()
            self._active_model_version = None
            self._hits = 0
            self._misses = 0

    def stats(self):
        """Return cache statistics."""

        with self._lock:
            total = self._hits + self._misses

            return {
                "entries": len(self._entries),
                "maximum_entries": self.max_entries,
                "ttl_seconds": self.ttl_seconds,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": (
                    round(self._hits / total, 4)
                    if total
                    else 0.0
                ),
                "model_version": self._active_model_version,
            }


# One cache instance shared by the application process.
prediction_cache = PredictionCache(
    ttl_seconds=300,
    max_entries=1000,
)


def get_cached_day2_prediction(
    url: str,
    model,
) -> dict:
    """Return a cached prediction or generate a new model prediction."""

    normalized_url = normalize_url(url)

    if normalized_url is None:
        raise ValueError("Invalid HTTP or HTTPS URL.")

    cached = prediction_cache.get(
        normalized_url,
        DAY2_MODEL_VERSION,
    )

    if cached is not None:
        return cached

    result = predict_day2_url(
        normalized_url,
        model,
    )

    prediction_cache.set(
        normalized_url,
        DAY2_MODEL_VERSION,
        result,
    )

    return result


def clear_prediction_cache():
    """Public function for clearing the prediction cache."""
    prediction_cache.clear()


def get_prediction_cache_stats() -> dict:
    """Public function for retrieving cache statistics."""
    return prediction_cache.stats()
