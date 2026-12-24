"""
FastAPI application entry point.

Run from the project folder with:
    uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs for the interactive API documentation.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin_routes, check_routes, list_routes
from app.core import config
from app.core.security import SecurityMiddleware
from app.database.init_db import initialize_database
from app.ml.predict import load_model
from app.ml.prediction_cache import prediction_cache
from app.services.domain_trust import load_trusted_domains

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("phishing_link_protector")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts: prepare database, model and settings."""

    initialize_database()

    try:
        app.state.model = load_model()
        logger.info("Model loaded: %s", app.state.model["info"].get("model_version"))
    except Exception:
        # The API still starts so /health can report the problem.
        app.state.model = None
        logger.exception("Model could not be loaded. /api/check will return 503.")

    app.state.settings = {
        "threshold": config.PHISHING_THRESHOLD,
        "trust_popular_domains": config.TRUST_POPULAR_DOMAINS,
        "trusted_domains": load_trusted_domains(),
    }
    logger.info("Popular domains loaded: %d", len(app.state.settings["trusted_domains"]))

    prediction_cache.clear()
    yield
    logger.info("Server stopped.")


app = FastAPI(
    title=config.PROJECT_NAME,
    description=(
        "Machine-learning phishing URL detection API used by the Chrome extension "
        "and the admin dashboard.\n\n"
        "Public: `/health`, `/api/check`. Admin endpoints need the `X-API-Key` "
        "header: click **Authorize** and paste the key from your `.env` file."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# Only the dashboard's own address may call the API from a web page.
# (The Chrome extension is allowed through its host_permissions instead.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.add_middleware(SecurityMiddleware)

app.include_router(check_routes.router)
app.include_router(list_routes.router)
app.include_router(admin_routes.router)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, error: Exception):
    """Log unexpected errors but never send internal details to the client."""
    logger.exception("Unexpected error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/", include_in_schema=False)
def root():
    return {
        "project": config.PROJECT_NAME,
        "documentation": "/docs",
        "health": "/health",
        "check_endpoint": "POST /api/check",
    }
