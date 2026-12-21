
"""Tests for Day 2 prediction caching."""

import time

from app.ml.prediction_cache import (
    PredictionCache,
    clear_prediction_cache,
    get_prediction_cache_stats,
)


def test_cache_stores_and_returns_prediction():
    cache = PredictionCache(
        ttl_seconds=300,
        max_entries=10,
    )

    result = {
        "verdict": "legitimate",
        "confidence": 0.95,
    }

    cache.set(
        "https://example.com/",
        "day2-v1",
        result,
    )

    saved = cache.get(
        "https://example.com/",
        "day2-v1",
    )

    assert saved == result
    assert cache.stats()["hits"] == 1


def test_cache_miss():
    cache = PredictionCache()

    result = cache.get(
        "https://missing.example/",
        "day2-v1",
    )

    assert result is None
    assert cache.stats()["misses"] == 1


def test_cache_expires():
    cache = PredictionCache(
        ttl_seconds=0.02,
        max_entries=10,
    )

    cache.set(
        "https://expire.example/",
        "day2-v1",
        {"verdict": "legitimate"},
    )

    time.sleep(0.04)

    result = cache.get(
        "https://expire.example/",
        "day2-v1",
    )

    assert result is None


def test_model_version_change_invalidates_cache():
    cache = PredictionCache()

    cache.set(
        "https://example.com/",
        "day2-v1",
        {"verdict": "legitimate"},
    )

    assert cache.get(
        "https://example.com/",
        "day2-v1",
    ) is not None

    # A different model version clears previous entries.
    result = cache.get(
        "https://example.com/",
        "day2-v2",
    )

    assert result is None
    assert cache.stats()["entries"] == 0


def test_cache_maximum_capacity():
    cache = PredictionCache(
        ttl_seconds=300,
        max_entries=2,
    )

    for number in range(3):
        cache.set(
            f"https://example{number}.com/",
            "day2-v1",
            {"verdict": "legitimate"},
        )

    assert cache.stats()["entries"] == 2


def test_cache_clear():
    cache = PredictionCache()

    cache.set(
        "https://example.com/",
        "day2-v1",
        {"verdict": "legitimate"},
    )

    cache.clear()

    assert cache.stats()["entries"] == 0
    assert cache.stats()["hits"] == 0
    assert cache.stats()["misses"] == 0


def test_cached_result_is_not_mutable():
    cache = PredictionCache()

    original = {
        "verdict": "legitimate",
        "details": ["original"],
    }

    cache.set(
        "https://example.com/",
        "day2-v1",
        original,
    )

    retrieved = cache.get(
        "https://example.com/",
        "day2-v1",
    )

    retrieved["details"].append("changed")

    second = cache.get(
        "https://example.com/",
        "day2-v1",
    )

    assert second["details"] == ["original"]


def test_cache_stats_are_available():
    cache = PredictionCache()

    cache.set(
        "https://example.com/",
        "day2-v1",
        {"verdict": "legitimate"},
    )

    stats = cache.stats()

    assert stats["entries"] == 1
    assert stats["maximum_entries"] == 1000
    assert stats["ttl_seconds"] == 300
