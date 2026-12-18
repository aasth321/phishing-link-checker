
"""Main FastAPI application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import PROJECT_NAME, MODEL_VERSION
from app.database.init_db import initialize_database
from app.ml.predict import load_model


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the database and load the saved model."""

    logger.info("Starting Phishing Link Checker...")

    initialize_database()

    app.state.model = None
    app.state.model_version = None

    try:
        app.state.model = load_model()
        app.state.model_version = MODEL_VERSION

        logger.info(
            "Model loaded successfully: %s",
            MODEL_VERSION,
        )

    except Exception:
        logger.exception(
            "Model could not be loaded. "
            "Prediction API will remain unavailable."
        )

    yield

    app.state.model = None

    logger.info("Shutting down Phishing Link Checker.")


app = FastAPI(
    title=PROJECT_NAME,
    description=(
        "Machine learning based phishing URL classification service."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/")
def root():
    """Basic API information."""

    return {
        "project": PROJECT_NAME,
        "message": "Phishing Link Checker API is running.",
        "documentation": "/docs",
        "health_endpoint": "/health",
        "prediction_endpoint": "/api/v1/check",
    }
