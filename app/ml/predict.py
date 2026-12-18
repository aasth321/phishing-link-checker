
"""Load the saved model and generate URL predictions."""

import joblib

from app.core.config import MODEL_PATH, MODEL_VERSION
from app.data.preprocessing import normalize_url


def load_model():
    """Load the saved model pipeline."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained model not found: {MODEL_PATH}. "
            "Run the training module first."
        )

    return joblib.load(MODEL_PATH)


def predict_url(url: str, model=None) -> dict:
    """Predict whether a URL is phishing or legitimate."""

    normalized_url = normalize_url(url)

    if normalized_url is None:
        raise ValueError("Invalid HTTP or HTTPS URL.")

    if model is None:
        model = load_model()

    predicted_value = int(
        model.predict([normalized_url])[0]
    )

    probabilities = model.predict_proba(
        [normalized_url]
    )[0]

    classes = list(
        model.named_steps["classifier"].classes_
    )

    phishing_probability = float(
        probabilities[classes.index(1)]
    )

    confidence = float(
        max(probabilities)
    )

    verdict = (
        "phishing"
        if predicted_value == 1
        else "legitimate"
    )

    return {
        "url": url,
        "normalized_url": normalized_url,
        "verdict": verdict,
        "is_phishing": predicted_value == 1,
        "confidence": confidence,
        "phishing_probability": phishing_probability,
        "model_version": MODEL_VERSION,
    }
