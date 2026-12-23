
"""Main FastAPI application."""
from app.ml.prediction_cache import clear_prediction_cache
from app.api.day2_routes import router as day2_router
from app.ml.predict_day2 import load_day2_model
import logging
from contextlib import asynccontextmanager
from app.api.admin_routes import router as admin_router
from fastapi import FastAPI

from app.api.routes import router
from app.core.config import PROJECT_NAME, MODEL_VERSION
from app.database.init_db import initialize_database
from app.ml.predict import load_model
from fastapi.middleware.cors import CORSMiddleware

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
    clear_prediction_cache()
    # Load the Day 2 model.
    app.state.day2_model = None

    try:
       app.state.day2_model = load_day2_model()

       logger.info(
         "Day 2 model loaded successfully: day2-v1"
    )

    except Exception:
         logger.exception(
            "Day 2 model could not be loaded."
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
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(day2_router)
app.include_router(admin_router)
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
