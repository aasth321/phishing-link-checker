
"""Application configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

PROJECT_NAME = os.getenv(
    "PROJECT_NAME",
    "Phishing Link Checker"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(PROJECT_ROOT / 'phishing_checker.db').as_posix()}"
)

MODEL_PATH = PROJECT_ROOT / os.getenv(
    "MODEL_PATH",
    "models/phishing_model.joblib"
)

MODEL_VERSION = os.getenv(
    "MODEL_VERSION",
    "baseline-v1"
)

PHISHTANK_APP_KEY = os.getenv("PHISHTANK_APP_KEY", "")
