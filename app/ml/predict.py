"""Load the trained model and use it to classify URLs."""

import json

import joblib

from app.core.config import MODEL_INFO_PATH, MODEL_PATH
from app.ml.explain import explain_prediction
from app.ml.prediction_cache import prediction_cache


def load_model() -> dict:
    """
    Load the trained pipeline and its information file.

    Returns {"pipeline": <sklearn Pipeline>, "info": {...}}.
    Raises FileNotFoundError when scripts/retrain_model.py has not been run.
    """
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}. Run: python -m scripts.retrain_model"
        )

    info = {}
    if MODEL_INFO_PATH.is_file():
        info = json.loads(MODEL_INFO_PATH.read_text(encoding="utf-8"))

    return {"pipeline": joblib.load(MODEL_PATH), "info": info}


def predict_url(normalized_url: str, model: dict, threshold: float) -> dict:
    """
    Classify one normalized URL with the ML model.

    The model gives a phishing probability between 0 and 1. The URL is
    called phishing when that probability is at least `threshold`.
    """
    version = model["info"].get("model_version", "unknown")
    cache_key = (normalized_url, version, threshold)

    cached = prediction_cache.get(cache_key)
    if cached is not None:
        return cached

    pipeline = model["pipeline"]
    phishing_probability = float(pipeline.predict_proba([normalized_url])[0][1])
    is_phishing = phishing_probability >= threshold

    explanation = explain_prediction(normalized_url, pipeline, is_phishing)

    result = {
        "verdict": "phishing" if is_phishing else "legitimate",
        "phishing_probability": round(phishing_probability, 4),
        # Confidence = the model's probability for the verdict it gave.
        "confidence": round(
            phishing_probability if is_phishing else 1 - phishing_probability, 4
        ),
        "model_version": version,
        "reasons": explanation["reasons"],
        "top_features": explanation["top_features"],
    }

    prediction_cache.set(cache_key, result)
    return result
