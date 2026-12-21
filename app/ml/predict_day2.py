
"""Prediction functions for the Day 2 explainable classifier."""

import joblib

from app.core.config import PROJECT_ROOT
from app.data.preprocessing import normalize_url
from app.ml.explain import explain_prediction


DAY2_MODEL_PATH = (
    PROJECT_ROOT / "models" / "phishing_model_day2.joblib"
)

DAY2_MODEL_VERSION = "day2-v1"


def load_day2_model():
    """Load the saved Day 2 classifier without retraining."""

    if not DAY2_MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Day 2 model not found: {DAY2_MODEL_PATH}. "
            "Run python -m scripts.train_day2 first."
        )

    return joblib.load(DAY2_MODEL_PATH)


def predict_day2_url(url: str, model=None) -> dict:
    """Generate a Day 2 prediction with actual feature contributions."""

    normalized_url = normalize_url(url)

    if normalized_url is None:
        raise ValueError("Invalid HTTP or HTTPS URL.")

    if model is None:
        model = load_day2_model()

    predicted_label = int(model.predict([normalized_url])[0])

    probabilities = model.predict_proba([normalized_url])[0]

    phishing_probability = float(probabilities[1])
    confidence = float(max(probabilities))

    explanation = explain_prediction(
        normalized_url,
        model,
    )

    verdict = (
        "phishing"
        if predicted_label == 1
        else "legitimate"
    )

    return {
        "url": url,
        "normalized_url": normalized_url,
        "verdict": verdict,
        "is_phishing": predicted_label == 1,
        "confidence": confidence,
        "phishing_probability": phishing_probability,
        "model_version": DAY2_MODEL_VERSION,
        "explanation": explanation,
    }
