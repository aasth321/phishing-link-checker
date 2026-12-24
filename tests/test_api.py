"""Backend API: checking, authentication, lists, history, security and errors."""

import socket

import pytest

from app.core.security import RateLimiter
from app.main import app
from tests.conftest import AUTH, check

PHISHING_LIKE = "http://paypal-secure-login.verify-account.xyz/signin"


# ---------- health and URL checking ----------

def test_health(client):
    data = client.get("/health").json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["database"] == "connected"


def test_swagger_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert "/api/check" in client.get("/openapi.json").json()["paths"]


def test_check_legitimate_url(client):
    data = check(client, "https://en.wikipedia.org/wiki/Phishing")
    assert data["verdict"] == "legitimate"
    assert data["is_phishing"] is False
    assert data["decision_source"] in {"model", "popular_domain"}


def test_check_phishing_like_url(client):
    data = check(client, PHISHING_LIKE)
    assert data["verdict"] == "phishing"
    assert data["decision_source"] == "model"
    assert data["phishing_probability"] >= data["threshold"]
    assert data["reasons"] and data["top_features"]


def test_popular_domain_is_not_sent_to_model(client):
    data = check(client, "https://accounts.google.com/signin")
    assert data["verdict"] == "legitimate"
    assert data["decision_source"] == "popular_domain"
    assert data["phishing_probability"] is None  # no invented score


@pytest.mark.parametrize(
    "body",
    [
        {"url": "not a url"},
        {"url": "ftp://example.com/"},
        {"url": ""},
        {"url": "https://example.com/" + "a" * 5000},
        {"url": "https://example.com/", "client": "hacker"},
        {},
    ],
)
def test_invalid_input_is_rejected(client, body):
    assert client.post("/api/check", json=body).status_code == 422


def test_request_size_limit(client):
    response = client.post(
        "/api/check",
        content=b'{"url": "https://example.com/' + b"a" * 20_000 + b'"}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413


def test_chunked_body_is_rejected(client):
    def body():
        yield b'{"url": "https://example.com/"}'

    response = client.post(
        "/api/check", content=body(), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 411


def test_security_headers(client):
    headers = client.get("/health").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"


def test_cors_allows_only_the_dashboard(client):
    allowed = client.options(
        "/api/check",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.options(
        "/api/check",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in blocked.headers


def test_check_never_opens_network_connections(client, monkeypatch):
    """SSRF protection: URLs are analysed as text, the server never visits them."""

    def no_network(*args, **kwargs):
        raise AssertionError("The API tried to open a network connection")

    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    data = check(client, "http://169.254.169.254/latest/meta-data/")
    assert data["verdict"] in {"phishing", "legitimate"}


def test_rate_limit(client, monkeypatch):
    import app.api.check_routes as routes

    small_limiter = RateLimiter(max_requests_per_minute=3)
    app.dependency_overrides[routes.check_rate_limit] = small_limiter
    try:
        codes = [
            client.post("/api/check", json={"url": "https://example.com/"}).status_code
            for _ in range(4)
        ]
    finally:
        app.dependency_overrides.clear()

    assert codes == [200, 200, 200, 429]


def test_model_unavailable_returns_503_not_a_guess(client):
    saved_model = app.state.model
    app.state.model = None
    try:
        response = client.post("/api/check", json={"url": "https://unknown-site-xyz.com/a"})
    finally:
        app.state.model = saved_model

    assert response.status_code == 503
    assert client.get("/health").json()["status"] == "healthy"


# ---------- authentication ----------

@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/api/stats"),
        ("get", "/api/history"),
        ("get", "/api/lists"),
        ("get", "/api/auth/verify"),
        ("post", "/api/lists"),
        ("delete", "/api/lists/1"),
    ],
)
def test_admin_endpoints_require_api_key(client, method, path):
    assert getattr(client, method)(path).status_code == 401
    assert getattr(client, method)(path, headers={"X-API-Key": "wrong"}).status_code == 401


def test_valid_api_key_is_accepted(client):
    assert client.get("/api/auth/verify", headers=AUTH).json() == {"valid": True}


# ---------- allowlist and blocklist ----------

def add_entry(client, value, list_type, reason=None):
    response = client.post(
        "/api/lists",
        json={"value": value, "list_type": list_type, "reason": reason},
        headers=AUTH,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_blocklist_overrides_model_and_popular_domains(client):
    entry = add_entry(client, "https://www.google.com/", "block", "Demo block")
    assert entry["value"] == "google.com"
    assert entry["match_type"] == "domain"

    data = check(client, "https://mail.google.com/mail/u/0/")
    assert data["verdict"] == "phishing"
    assert data["decision_source"] == "block_list"
    assert "Demo block" in data["reasons"]


def test_allowlist_domain_covers_subdomains(client):
    assert check(client, PHISHING_LIKE)["verdict"] == "phishing"

    add_entry(client, "verify-account.xyz", "allow")

    data = check(client, PHISHING_LIKE)
    assert data["verdict"] == "legitimate"
    assert data["decision_source"] == "allow_list"


def test_url_entry_matches_only_that_page(client):
    entry = add_entry(client, "https://example.com/bad-page?id=1", "block")
    assert entry["match_type"] == "url"

    assert check(client, "https://example.com/bad-page?id=1")["decision_source"] == "block_list"
    assert check(client, "https://example.com/other")["decision_source"] != "block_list"


def test_entry_moves_between_lists_and_can_be_deleted(client):
    add_entry(client, "example.net", "block")
    allow = add_entry(client, "example.net", "allow")

    entries = client.get("/api/lists", headers=AUTH).json()
    assert [(e["value"], e["list_type"]) for e in entries] == [("example.net", "allow")]

    assert client.delete(f"/api/lists/{allow['id']}", headers=AUTH).status_code == 204
    assert client.get("/api/lists?list_type=allow", headers=AUTH).json() == []
    assert client.delete(f"/api/lists/{allow['id']}", headers=AUTH).status_code == 404


def test_invalid_list_entries_are_rejected(client):
    for body in (
        {"value": "not a domain", "list_type": "allow"},
        {"value": "example.com", "list_type": "maybe"},
    ):
        assert client.post("/api/lists", json=body, headers=AUTH).status_code == 422


# ---------- history and statistics (database) ----------

def test_history_search_and_filters(client):
    check(client, "https://en.wikipedia.org/wiki/Phishing", "extension")
    check(client, PHISHING_LIKE, "dashboard")

    all_items = client.get("/api/history", headers=AUTH).json()
    assert all_items["total"] == 2
    assert all_items["items"][0]["url"] == PHISHING_LIKE  # newest first

    phishing = client.get("/api/history?verdict=phishing", headers=AUTH).json()
    assert [item["url"] for item in phishing["items"]] == [PHISHING_LIKE]

    search = client.get("/api/history?search=wikipedia", headers=AUTH).json()
    assert search["total"] == 1

    extension = client.get("/api/history?client=extension", headers=AUTH).json()
    assert extension["items"][0]["client"] == "extension"

    # "%" must be searched literally, not as a wildcard.
    assert client.get("/api/history?search=%25", headers=AUTH).json()["total"] == 0


def test_stats(client):
    check(client, "https://en.wikipedia.org/wiki/Phishing", "extension")
    check(client, PHISHING_LIKE)
    check(client, PHISHING_LIKE)
    add_entry(client, "example.org", "allow")

    stats = client.get("/api/stats", headers=AUTH).json()
    assert stats["totals"]["checks"] == 3
    assert stats["totals"]["phishing"] == 2
    assert stats["totals"]["unique_urls"] == 2
    assert stats["totals"]["allowlist_entries"] == 1
    assert sum(day["phishing"] for day in stats["daily"]) == 2
    assert stats["top_phishing_hosts"][0]["count"] == 2
    assert stats["extension"]["last_check_at"] is not None
    assert stats["model"]["loaded"] is True
