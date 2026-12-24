"""
Retrain the phishing URL model.

Run from the project folder:
    python -m scripts.retrain_model

Steps:
  1. Load the datasets.
  2. Clean (normalize) and de-duplicate the URLs.
  3. Split into training and test sets by domain.
  4. Train the model.
  5. Evaluate it on the test set.
  6. Save the model, its information file, the report and the
     popular-domain list. Restart the API afterwards to use the new model.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

# Allow "python scripts/retrain_model.py" as well as "python -m ...".
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import (  # noqa: E402
    MODEL_INFO_PATH,
    MODEL_PATH,
    PHISHING_THRESHOLD,
    TRUSTED_DOMAINS_PATH,
)
from app.data.preprocessing import get_hostname, normalize_url  # noqa: E402
from app.database.connection import SessionLocal  # noqa: E402
from app.database.init_db import initialize_database  # noqa: E402
from app.database.models import ModelVersion  # noqa: E402
from app.ml.domain_split import domain_aware_split  # noqa: E402
from app.ml.evaluate import evaluate_model  # noqa: E402
from app.ml.pipeline import build_pipeline  # noqa: E402
from app.services.domain_trust import get_site_domain  # noqa: E402

PROJECT_DATASET = PROJECT_ROOT / "datasets" / "processed" / "urls.csv"
PUBLIC_DATASET = PROJECT_ROOT / "datasets" / "external" / "public_urls_sample.csv.gz"
REPORT_PATH = PROJECT_ROOT / "reports" / "model_evaluation.json"
CONFUSION_PATH = PROJECT_ROOT / "reports" / "confusion_matrix.csv"

POPULAR_SITES_SOURCE = "tranco_top_sites_proxy"
# Recent, verified phishing feeds collected by scripts/collect_data.py.
VERIFIED_PHISHING_SOURCES = ["openphish", "phishtank"]


def load_data() -> pd.DataFrame:
    """Load both datasets into one table with columns url, label, source."""

    # Our own data: Tranco popular sites (label 0) and OpenPhish (label 1).
    project = pd.read_csv(PROJECT_DATASET)[["normalized_url", "label", "source"]]
    project = project.rename(columns={"normalized_url": "url"})

    # Public research dataset: benign URLs with real paths (label 0)
    # and malicious URLs (label 1). See README "Datasets".
    public = pd.read_csv(PUBLIC_DATASET)[["url", "label"]]
    public["source"] = "public_dataset"

    data = pd.concat([project, public], ignore_index=True)

    # Preprocess: normalize every URL, drop invalid rows.
    data["url"] = data["url"].astype(str).map(normalize_url)
    data["label"] = pd.to_numeric(data["label"], errors="coerce")
    data = data.dropna(subset=["url", "label"])
    data = data[data["label"].isin([0, 1])]
    data["label"] = data["label"].astype(int)

    # Remove duplicates. If a URL has both labels, keep "phishing".
    data = (
        data.sort_values("label", ascending=False)
        .drop_duplicates(subset="url", keep="first")
        .reset_index(drop=True)
    )
    return data


def build_trusted_domains(data: pd.DataFrame) -> list[str]:
    """
    Popular domains = site domains of the Tranco rows, minus every domain
    where our verified phishing data (OpenPhish/PhishTank) found phishing pages.
    That removes shared hosting sites such as weebly.com automatically.
    """
    def site_domains(urls):
        return {get_site_domain(get_hostname(url)) for url in urls}

    popular = site_domains(data.loc[data["source"] == POPULAR_SITES_SOURCE, "url"])
    phishing = site_domains(data.loc[data["source"].isin(VERIFIED_PHISHING_SOURCES), "url"])

    removed = sorted(popular & phishing)
    if removed:
        print(f"Removed {len(removed)} popular domains that host phishing: {', '.join(removed)}")

    return sorted(popular - phishing)


def metrics_at(y_true, probabilities, threshold: float) -> dict:
    """Evaluate predictions made with a given probability threshold."""
    predictions = (probabilities >= threshold).astype(int)
    return evaluate_model(y_true, predictions)


def register_model(version: str, metrics: dict, dataset_size: int) -> None:
    """Record the new model and its test results in the database."""
    initialize_database()
    with SessionLocal() as db:
        db.add(
            ModelVersion(
                version=version,
                model_name="Character TF-IDF + URL features + Logistic Regression",
                dataset_size=dataset_size,
                accuracy=metrics["accuracy"],
                precision=metrics["precision"],
                recall=metrics["recall"],
                f1_score=metrics["f1_score"],
                model_path=str(MODEL_PATH.relative_to(PROJECT_ROOT)),
            )
        )
        db.commit()


def main() -> None:
    print("\n===== RETRAINING THE PHISHING MODEL =====")

    # 1-2. Load and preprocess.
    data = load_data()
    print(f"\nUnique URLs: {len(data)}")
    print(data.groupby(["source", "label"]).size().to_string())

    # 3. Split by domain so test sites were never seen during training.
    urls = data["url"].to_numpy()
    labels = data["label"].to_numpy()
    train_idx, test_idx, groups = domain_aware_split(urls, labels, test_size=0.2, random_state=42)
    print(f"\nTraining URLs: {len(train_idx)}   Test URLs: {len(test_idx)}")

    # 4. Train.
    print("Training (this takes a few minutes)...")
    model = build_pipeline()
    model.fit(urls[train_idx].tolist(), labels[train_idx])

    # 5. Evaluate on the unseen test domains.
    probabilities = model.predict_proba(urls[test_idx].tolist())[:, 1]
    y_test = labels[test_idx]
    at_threshold = metrics_at(y_test, probabilities, PHISHING_THRESHOLD)
    at_half = metrics_at(y_test, probabilities, 0.5)

    sources = data["source"].to_numpy()[test_idx]
    # How many of the recent feed phishing URLs in the test set were caught.
    feed_mask = np.isin(sources, VERIFIED_PHISHING_SOURCES)
    feed_detection = (
        float(np.mean(probabilities[feed_mask] >= PHISHING_THRESHOLD))
        if feed_mask.any()
        else None
    )

    # 6. Save everything.
    version = "url-lr-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    trained_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH, compress=3)

    trusted = build_trusted_domains(data)
    TRUSTED_DOMAINS_PATH.write_text("\n".join(trusted) + "\n", encoding="utf-8")

    summary = {
        key: round(at_threshold[key], 4)
        for key in ("accuracy", "precision", "recall", "f1_score")
    }
    matrix = at_threshold["confusion_matrix"]
    summary["false_positive_rate"] = round(matrix[0][1] / max(1, sum(matrix[0])), 4)

    model_info = {
        "model_version": version,
        "trained_at": trained_at,
        "algorithm": "Character TF-IDF (3-5 chars) + 32 URL features + Logistic Regression",
        "evaluated_with_threshold": PHISHING_THRESHOLD,
        "dataset_size": int(len(data)),
        "test_metrics": summary,
    }
    MODEL_INFO_PATH.write_text(json.dumps(model_info, indent=2), encoding="utf-8")

    report = {
        **model_info,
        "split": "Domain-aware (StratifiedGroupKFold): no domain is in both sets",
        "training_size": int(len(train_idx)),
        "test_size": int(len(test_idx)),
        "class_counts": {str(k): int(v) for k, v in data["label"].value_counts().items()},
        "source_counts": {str(k): int(v) for k, v in data["source"].value_counts().items()},
        "metrics_at_threshold": at_threshold,
        "metrics_at_0_5": at_half,
        "recent_feed_phishing_in_test": int(feed_mask.sum()),
        "recent_feed_phishing_detection_rate": feed_detection,
        "trusted_popular_domains": len(trusted),
        "notes": (
            "Metrics are for the ML model alone on held-out domains. "
            "Tranco domains are popular sites, not verified-safe URLs. "
            "The public dataset is older than the OpenPhish data."
        ),
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    pd.DataFrame(
        matrix,
        index=["actual_legitimate", "actual_phishing"],
        columns=["predicted_legitimate", "predicted_phishing"],
    ).to_csv(CONFUSION_PATH)

    register_model(version, at_threshold, len(data))

    print(f"\n===== TEST RESULTS (threshold {PHISHING_THRESHOLD}) =====")
    for name, value in summary.items():
        print(f"{name:<20} {value:.4f}")
    if feed_detection is not None:
        print(f"{'recent feed caught':<20} {feed_detection:.4f} ({int(feed_mask.sum())} URLs)")
    print(f"\nModel saved:        {MODEL_PATH}")
    print(f"Popular domains:    {len(trusted)} saved to {TRUSTED_DOMAINS_PATH}")
    print(f"Report:             {REPORT_PATH}")
    print("Restart the API to use the new model.")


if __name__ == "__main__":
    main()
