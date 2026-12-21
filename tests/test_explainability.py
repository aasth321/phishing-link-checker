
"""Tests for Day 2 prediction explanations."""

import pytest

from app.ml.explain import explain_prediction
from app.ml.predict_day2 import (
    load_day2_model,
    predict_day2_url,
)


@pytest.fixture(scope="module")
def day2_model():
    return load_day2_model()


def test_day2_model_loads(day2_model):
    assert day2_model is not None
    assert "features" in day2_model.named_steps
    assert "classifier" in day2_model.named_steps


def test_explanation_has_required_fields(day2_model):
    result = explain_prediction(
        "https://example.com/login",
        day2_model,
    )

    assert result["verdict"] in {
        "phishing",
        "legitimate",
    }

    assert result["method"] == (
        "logistic_regression_additive_feature_contributions"
    )

    assert "top_supporting_features" in result
    assert "top_opposing_features" in result
    assert "reasons" in result


def test_contributions_reconstruct_decision_score(day2_model):
    result = explain_prediction(
        "https://example.com/login",
        day2_model,
    )

    reconstructed_score = (
        result["intercept"] + result["contribution_sum"]
    )

    assert reconstructed_score == pytest.approx(
        result["decision_score"],
        abs=1e-6,
    )


def test_explanation_rejects_invalid_url(day2_model):
    with pytest.raises(ValueError):
        explain_prediction(
            "javascript:alert(1)",
            day2_model,
        )


def test_day2_prediction_contains_explanation(day2_model):
    result = predict_day2_url(
        "https://example.com/account",
        day2_model,
    )

    assert result["verdict"] in {
        "phishing",
        "legitimate",
    }

    assert result["model_version"] == "day2-v1"
    assert isinstance(result["explanation"]["reasons"], list)
    assert 0 <= result["phishing_probability"] <= 1


def test_explanation_identifies_supporting_and_opposing_features(
    day2_model,
):
    result = explain_prediction(
        "https://example.com/login?id=123",
        day2_model,
    )

    for item in result["top_supporting_features"]:
        assert item["contribution"] != 0

    for item in result["top_opposing_features"]:
        assert item["contribution"] != 0
