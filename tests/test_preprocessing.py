
from app.data.preprocessing import (
    normalize_url,
    is_valid_http_url,
)


def test_normalize_uppercase_url():
    result = normalize_url(
        "HTTPS://Example.COM:443/login#section"
    )

    assert result == "https://example.com/login"


def test_remove_default_http_port():
    result = normalize_url("http://example.com:80/")

    assert result == "http://example.com/"


def test_reject_javascript_url():
    assert normalize_url("javascript:alert(1)") is None


def test_reject_ftp_url():
    assert normalize_url("ftp://example.com/file") is None


def test_reject_missing_host():
    assert normalize_url("https:///missing-host") is None


def test_domain_without_scheme():
    assert normalize_url("example.com") == "http://example.com/"


def test_valid_https_url():
    assert is_valid_http_url("https://example.com")
