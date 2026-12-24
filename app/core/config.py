"""Application settings, read from environment variables or the .env file."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

# Project root folder (the folder that contains app/, models/, .env).
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


def _get_float(name: str, default: float) -> float:
    """Read a number from the environment, falling back to a default."""
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


PROJECT_NAME = os.getenv("PROJECT_NAME", "Phishing Link Protector")

# SQLite database file. Both the API and the dashboard (through the API) use it.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(PROJECT_ROOT / 'phishing_protector.db').as_posix()}",
)

# Trained model files created by scripts/retrain_model.py.
MODEL_PATH = PROJECT_ROOT / os.getenv("MODEL_PATH", "models/phishing_model.joblib")
MODEL_INFO_PATH = PROJECT_ROOT / "models" / "model_info.json"
TRUSTED_DOMAINS_PATH = PROJECT_ROOT / "models" / "trusted_domains.txt"

# A URL is called phishing when the model's phishing probability is at
# least this value. 0.8 was chosen from the test results: it catches
# about 3 in 4 malicious test URLs while wrongly warning on only about
# 1 in 100 unfamiliar legitimate URLs (see reports/model_evaluation.json).
# Lower = catches more phishing, but more false alarms.
PHISHING_THRESHOLD = _get_float("PHISHING_THRESHOLD", 0.8)

# Turn off the "popular domain" rule to rely on the ML model only.
TRUST_POPULAR_DOMAINS = os.getenv("TRUST_POPULAR_DOMAINS", "true").lower() == "true"

# Web pages allowed to call the API from a browser (the React dashboard).
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# Requests allowed per client IP address per minute.
CHECK_RATE_LIMIT_PER_MINUTE = int(_get_float("CHECK_RATE_LIMIT_PER_MINUTE", 120))
ADMIN_RATE_LIMIT_PER_MINUTE = int(_get_float("ADMIN_RATE_LIMIT_PER_MINUTE", 60))

# Largest request body the API accepts, in bytes.
MAX_REQUEST_BYTES = int(_get_float("MAX_REQUEST_BYTES", 10_000))


def _load_or_create_admin_key() -> str:
    """
    Return the admin API key used to protect admin endpoints.

    If no key is configured, a random key is generated once and saved
    in .env, so there is never a default password in the source code.
    """
    key = os.getenv("ADMIN_API_KEY", "").strip()

    if key:
        return key

    key = secrets.token_urlsafe(24)

    # Fill in an empty "ADMIN_API_KEY=" line, or add a new line.
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    lines = [line for line in lines if line.strip() != "ADMIN_API_KEY="]
    lines.append(f"ADMIN_API_KEY={key}")
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    os.environ["ADMIN_API_KEY"] = key
    print(
        "[SETUP] A new admin API key was generated and saved in .env "
        "(open .env and copy ADMIN_API_KEY to log in to the dashboard)."
    )
    return key


ADMIN_API_KEY = _load_or_create_admin_key()
