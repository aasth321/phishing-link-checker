
"""Tests for Day 2 allow and block list functionality."""
from app.ml.prediction_cache import (
    clear_prediction_cache,
)

def test_create_allow_entry(client):
    response = client.post(
        "/api/v2/lists",
        json={
            "url": "https://allow-test.example/",
            "list_type": "allow",
            "reason": "Approved test URL",
        },
    )

    assert response.status_code == 201
    assert response.json()["list_type"] == "allow"


def test_create_block_entry(client):
    response = client.post(
        "/api/v2/lists",
        json={
            "url": "https://block-test.example/",
            "list_type": "block",
            "reason": "Confirmed phishing test entry",
        },
    )

    assert response.status_code == 201
    assert response.json()["list_type"] == "block"


def test_allow_list_overrides_model(client):
    url = "https://allow-override.example/login"

    client.post(
        "/api/v2/lists",
        json={
            "url": url,
            "list_type": "allow",
            "reason": "Test allow override",
        },
    )

    response = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["verdict"] == "legitimate"
    assert data["decision_source"] == "allow_list"
    assert data["confidence_type"] == "policy_override"
    assert data["confidence"] == 1.0
    assert data["phishing_probability"] is None
    assert data["explanation"] is None


def test_block_list_overrides_model(client):
    url = "https://block-override.example/login"

    client.post(
        "/api/v2/lists",
        json={
            "url": url,
            "list_type": "block",
            "reason": "Test block override",
        },
    )

    response = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["verdict"] == "phishing"
    assert data["is_phishing"] is True
    assert data["decision_source"] == "block_list"
    assert data["confidence_type"] == "policy_override"
    assert data["phishing_probability"] is None


def test_block_list_has_priority(client):
    url = "https://conflicting-test.example/"

    client.post(
        "/api/v2/lists",
        json={
            "url": url,
            "list_type": "allow",
            "reason": "Allow entry",
        },
    )

    client.post(
        "/api/v2/lists",
        json={
            "url": url,
            "list_type": "block",
            "reason": "Block entry",
        },
    )

    response = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    assert response.status_code == 200
    assert response.json()["decision_source"] == "block_list"
    assert response.json()["verdict"] == "phishing"


def test_get_list_entries(client):
    client.post(
        "/api/v2/lists",
        json={
            "url": "https://list-view.example/",
            "list_type": "allow",
        },
    )

    response = client.get(
        "/api/v2/lists?list_type=allow"
    )

    assert response.status_code == 200

    assert all(
        item["list_type"] == "allow"
        for item in response.json()
    )


def test_delete_list_entry(client):
    created = client.post(
        "/api/v2/lists",
        json={
            "url": "https://delete-test.example/",
            "list_type": "block",
        },
    )

    entry_id = created.json()["id"]

    response = client.delete(
        f"/api/v2/lists/{entry_id}"
    )

    assert response.status_code == 204

    remaining = client.get(
        "/api/v2/lists"
    ).json()

    assert all(
        item["id"] != entry_id
        for item in remaining
    )


def test_invalid_list_url_rejected(client):
    response = client.post(
        "/api/v2/lists",
        json={
            "url": "javascript:alert(1)",
            "list_type": "block",
        },
    )

    assert response.status_code == 422


def test_day2_model_used_without_list_match(client):
    response = client.post(
        "/api/v2/check",
        json={
            "url": "https://ordinary-model-test.example/path"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["decision_source"] == "model"
    assert data["model_version"] == "day2-v1"
    assert data["explanation"] is not None

def test_repeated_model_predictions_use_cache(client):
    """Repeated ordinary predictions should use cached inference."""

    clear_prediction_cache()

    url = "https://cache-test.example/account"

    first = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    second = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["verdict"] == second.json()["verdict"]

    stats = client.get(
        "/api/v2/cache/stats"
    ).json()

    assert stats["misses"] == 1
    assert stats["hits"] == 1
    assert stats["entries"] == 1


def test_list_override_bypasses_model_cache(client):
    """Allow/block decisions should not create ML cache entries."""

    clear_prediction_cache()

    url = "https://cache-block.example/login"

    created = client.post(
        "/api/v2/lists",
        json={
            "url": url,
            "list_type": "block",
            "reason": "Cache override integration test",
        },
    )

    assert created.status_code == 201

    first = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    second = client.post(
        "/api/v2/check",
        json={"url": url},
    )

    assert first.json()["decision_source"] == "block_list"
    assert second.json()["decision_source"] == "block_list"

    stats = client.get(
        "/api/v2/cache/stats"
    ).json()

    assert stats["entries"] == 0
    assert stats["hits"] == 0
    assert stats["misses"] == 0
