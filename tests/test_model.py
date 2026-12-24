"""ML model predictions, explanations, cache and training helpers."""

import numpy as np
import pandas as pd
import pytest

from app.core.config import PHISHING_THRESHOLD
from app.ml.domain_split import domain_aware_split, get_registered_domain
from app.ml.pipeline import build_pipeline
from app.ml.predict import load_model, predict_url
from app.ml.prediction_cache import PredictionCache, prediction_cache
from app.services.domain_trust import find_trusted_domain, get_site_domain, load_trusted_domains

# Ordinary pages that the model itself should score as legitimate.
LEGITIMATE_URLS = [
    "https://en.wikipedia.org/wiki/Phishing",
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.google.com/search?q=weather+today",
    "https://www.netflix.com/browse",
    "https://www.flipkart.com/search?q=laptop",
]

# Made-up URLs that copy common phishing tricks (they are not real sites).
PHISHING_LIKE_URLS = [
    "http://paypal-secure-login.verify-account.xyz/signin",
    "http://appleid.apple.com.verify-user.info/login",
    "http://amaz0n-account-update.com/verify/index.php",
    "http://45.77.12.9/wp-includes/hdfc/netbanking/login.php",
    "https://secure-update-billing.netlify.app/",
]


@pytest.fixture(scope="module")
def model():
    return load_model()


def test_model_files_load(model):
    assert model["pipeline"] is not None
    assert model["info"]["model_version"].startswith("url-lr-")
    assert "test_metrics" in model["info"]


@pytest.mark.parametrize("url", LEGITIMATE_URLS)
def test_legitimate_urls(model, url):
    result = predict_url(url, model, PHISHING_THRESHOLD)
    assert result["verdict"] == "legitimate"
    assert result["phishing_probability"] < PHISHING_THRESHOLD


@pytest.mark.parametrize("url", PHISHING_LIKE_URLS)
def test_phishing_like_urls(model, url):
    result = predict_url(url, model, PHISHING_THRESHOLD)
    assert result["verdict"] == "phishing"
    assert result["phishing_probability"] >= PHISHING_THRESHOLD
    assert result["confidence"] == result["phishing_probability"]


def test_explanation_supports_the_verdict(model):
    phishing = predict_url(PHISHING_LIKE_URLS[0], model, PHISHING_THRESHOLD)
    assert phishing["top_features"]
    assert all(item["contribution"] > 0 for item in phishing["top_features"])

    legit = predict_url(LEGITIMATE_URLS[0], model, PHISHING_THRESHOLD)
    assert all(item["contribution"] < 0 for item in legit["top_features"])
    assert legit["confidence"] == pytest.approx(1 - legit["phishing_probability"], abs=1e-3)


def test_predictions_are_cached(model):
    prediction_cache.clear()
    first = predict_url("https://example.org/cache-test", model, PHISHING_THRESHOLD)
    second = predict_url("https://example.org/cache-test", model, PHISHING_THRESHOLD)
    assert first == second
    assert prediction_cache.stats()["hits"] == 1


def test_cache_expiry_and_size_limit(monkeypatch):
    cache = PredictionCache(ttl_seconds=10, max_entries=2)
    cache.set(("a",), {"v": 1})
    cache.set(("b",), {"v": 2})
    cache.set(("c",), {"v": 3})  # pushes out "a"
    assert cache.get(("a",)) is None
    assert cache.get(("c",)) == {"v": 3}

    import app.ml.prediction_cache as module

    now = module.monotonic()
    monkeypatch.setattr(module, "monotonic", lambda: now + 11)
    assert cache.get(("c",)) is None


def test_site_domains_respect_hosting_platforms():
    assert get_site_domain("mail.google.com") == "google.com"
    assert get_site_domain("shop.example.co.uk") == "example.co.uk"
    assert get_site_domain("evil.netlify.app") == "evil.netlify.app"
    assert get_site_domain("someone.github.io") == "someone.github.io"


def test_popular_domain_rule():
    trusted = load_trusted_domains()
    assert len(trusted) > 10_000
    assert find_trusted_domain("accounts.google.com", trusted) == "google.com"
    # Hosting sites where phishing was found are not trusted.
    assert "weebly.com" not in trusted
    assert find_trusted_domain("evil.weebly.com", trusted) is None
    assert find_trusted_domain("evil.netlify.app", trusted) is None
    assert find_trusted_domain("sites.google.com", trusted) is None


def test_domain_aware_split_has_no_overlap():
    urls = [f"https://site{i % 20}.com/page{i}" for i in range(200)]
    labels = np.array([1 if i % 20 < 6 else 0 for i in range(200)])
    train_idx, test_idx, groups = domain_aware_split(np.array(urls), labels)
    assert not set(groups[train_idx]) & set(groups[test_idx])
    assert get_registered_domain("https://a.b.example.com/x") == "example.com"


def test_pipeline_trains_on_small_data():
    data = pd.DataFrame({
        "url": [f"https://shop{i}.com/item/{i}" for i in range(30)]
        + [f"http://verify-login{i}.xyz/account/update.php" for i in range(30)],
        "label": [0] * 30 + [1] * 30,
    })
    pipeline = build_pipeline()
    pipeline.fit(data["url"], data["label"])
    probability = pipeline.predict_proba(["http://verify-login99.xyz/account/update.php"])[0][1]
    assert probability > 0.5
