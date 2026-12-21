
"""Tests for the Day 2 URL feature extractor."""

from app.ml.url_features import (
    FEATURE_NAMES,
    URLFeatureExtractor,
    extract_url_features,
)


def test_feature_count():
    features = extract_url_features(
        "https://example.com/login"
    )

    assert len(features) == 34


def test_https_feature():
    features = extract_url_features(
        "https://example.com/"
    )

    assert features["uses_https"] == 1


def test_http_feature():
    features = extract_url_features(
        "http://example.com/"
    )

    assert features["uses_https"] == 0


def test_ip_address_detection():
    features = extract_url_features(
        "http://192.0.2.10/login"
    )

    assert features["has_ip_address"] == 1


def test_subdomain_feature():
    features = extract_url_features(
        "https://login.account.example.com/"
    )

    assert features["subdomain_label_count"] == 2


def test_query_parameters():
    features = extract_url_features(
        "https://example.com/login?id=123&user=test"
    )

    assert features["query_parameter_count"] == 2


def test_suspicious_keyword_count():
    features = extract_url_features(
        "https://example.com/login/verify"
    )

    assert features["suspicious_keyword_count"] >= 2


def test_url_feature_extractor_matrix():
    extractor = URLFeatureExtractor()

    urls = [
        "https://example.com/",
        "http://192.0.2.10/login",
    ]

    matrix = extractor.fit_transform(urls)

    assert matrix.shape == (2, 34)


def test_feature_names():
    extractor = URLFeatureExtractor()

    names = extractor.get_feature_names_out()

    assert len(names) == 34
    assert "uses_https" in names
    assert "has_ip_address" in names


def test_missing_or_malformed_url():
    features = extract_url_features("")

    assert features["url_length"] == 0
    assert features["hostname_length"] == 0
