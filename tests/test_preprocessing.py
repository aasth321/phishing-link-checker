"""URL validation and preprocessing."""

import pytest

from app.data.preprocessing import (
    get_hostname,
    is_valid_http_url,
    normalize_url,
)
from app.ml.url_features import FEATURE_NAMES, clean_url_text, extract_url_features


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("https://Example.COM", "https://example.com/"),
        ("HTTP://example.com:80/path", "http://example.com/path"),
        ("https://example.com:443/a?b=1", "https://example.com/a?b=1"),
        ("https://example.com:8443/a", "https://example.com:8443/a"),
        ("https://example.com/page#section", "https://example.com/page"),
        ("example.com/login", "http://example.com/login"),
        ("  https://example.com/  ", "https://example.com/"),
        ("https://bücher.de/", "https://xn--bcher-kva.de/"),
    ],
)
def test_normalize_valid_urls(raw, expected):
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "ftp://example.com/file",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://exa\nmple.com/",
        "https://",
        "https://example.com:99999/",
        "https://example.com/" + "a" * 5000,
        None,
        123,
    ],
)
def test_normalize_rejects_invalid_urls(raw):
    assert normalize_url(raw) is None
    assert not is_valid_http_url(raw)


def test_user_at_host_trick_is_kept_but_password_dropped():
    # "paypal.com@evil.xyz" really goes to evil.xyz - a classic phishing trick.
    assert normalize_url("http://paypal.com@evil.xyz/login") == "http://paypal.com@evil.xyz/login"
    assert normalize_url("http://user:secret@evil.xyz/") == "http://user@evil.xyz/"
    assert get_hostname("http://paypal.com@evil.xyz/login") == "evil.xyz"


def test_clean_url_text_removes_scheme_and_www():
    assert clean_url_text("https://www.Example.com/Login") == "example.com/login"
    assert clean_url_text("http://example.com/") == "example.com/"


def test_feature_extraction():
    features = extract_url_features(clean_url_text("http://192.168.0.1/secure/login.php?user=1&x=2"))
    assert set(features) == set(FEATURE_NAMES)
    assert len(FEATURE_NAMES) == 32
    assert features["has_ip_address"] == 1
    assert features["query_parameter_count"] == 2
    assert features["suspicious_keyword_count"] == 2  # "secure" and "login"

    assert extract_url_features("xn--pypal-4ve.com/")["has_punycode"] == 1
    assert extract_url_features("bit.ly/abc")["has_shortener_domain"] == 1
