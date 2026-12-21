
"""Train and compare Day 1 and Day 2 phishing classifiers."""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from app.core.config import PROJECT_ROOT
from app.data.preprocessing import normalize_url
from app.database.connection import SessionLocal
from app.database.models import ModelVersion
from app.ml.domain_split import domain_aware_split
from app.ml.evaluate import evaluate_model
from app.ml.features import (
    build_baseline_pipeline,
    build_day2_pipeline,
)


DATASET_PATH = PROJECT_ROOT / "datasets" / "processed" / "urls.csv"
DAY2_MODEL_PATH = PROJECT_ROOT / "models" / "phishing_model_day2.joblib"
REPORT_PATH = PROJECT_ROOT / "reports" / "day2_model_comparison.json"
DAY2_CONFUSION_PATH = PROJECT_ROOT / "reports" / "day2_confusion_matrix.csv"

DAY2_VERSION = "day2-v1"


def load_dataset():
    """Load and validate unique URL records."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    required = {"normalized_url", "label", "source"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing dataset columns: {missing}")

    df["normalized_url"] = (
        df["normalized_url"]
        .fillna("")
        .astype(str)
        .map(normalize_url)
    )

    df["label"] = pd.to_numeric(
        df["label"],
        errors="coerce",
    )

    df = df.dropna(
        subset=["normalized_url", "label"]
    ).copy()

    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    # Resolve conflicting labels for the exact same URL.
    # A phishing observation takes priority.
    df = (
        df.sort_values("label", ascending=False)
        .drop_duplicates(
            subset=["normalized_url"],
            keep="first",
        )
        .reset_index(drop=True)
    )

    if set(df["label"].unique()) != {0, 1}:
        raise ValueError("Dataset must contain both classes.")

    return df


def register_day2_model(metrics, dataset_size):
    """Register the Day 2 model in the existing model_versions table."""

    with SessionLocal() as db:
        record = (
            db.query(ModelVersion)
            .filter(ModelVersion.version == DAY2_VERSION)
            .one_or_none()
        )

        values = {
            "model_name": "Day 2 TF-IDF + Engineered URL Features + Logistic Regression",
            "training_date": datetime.now(timezone.utc),
            "dataset_size": int(dataset_size),
            "accuracy": metrics["accuracy"],
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1_score": metrics["f1_score"],
            "model_path": str(
                DAY2_MODEL_PATH.relative_to(PROJECT_ROOT)
            ),
        }

        if record is None:
            record = ModelVersion(
                version=DAY2_VERSION,
                **values,
            )
            db.add(record)
        else:
            for key, value in values.items():
                setattr(record, key, value)

        db.commit()


def train_and_evaluate(name, pipeline, X_train, X_test, y_train, y_test):
    """Train one pipeline and return actual test metrics."""

    print(f"\nTraining {name}...")

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)

    return evaluate_model(y_test, predictions)


def main():
    """Train both models using one shared domain-aware split."""

    print("\n========== DAY 2 MODEL TRAINING ==========")

    df = load_dataset()

    urls = df["normalized_url"].to_numpy()
    labels = df["label"].to_numpy()

    train_idx, test_idx, groups = domain_aware_split(
        urls,
        labels,
        test_size=0.20,
        random_state=42,
    )

    X_train = urls[train_idx].tolist()
    X_test = urls[test_idx].tolist()

    y_train = labels[train_idx]
    y_test = labels[test_idx]

    train_domains = set(groups[train_idx])
    test_domains = set(groups[test_idx])

    if train_domains.intersection(test_domains):
        raise RuntimeError("Domain overlap detected.")

    print("Dataset records:", len(df))
    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Training domains:", len(train_domains))
    print("Testing domains:", len(test_domains))
    print("Training class distribution:")
    print(pd.Series(y_train).value_counts().to_dict())
    print("Testing class distribution:")
    print(pd.Series(y_test).value_counts().to_dict())

    # Both models receive exactly the same records.
    baseline = build_baseline_pipeline()
    improved = build_day2_pipeline()

    baseline_metrics = train_and_evaluate(
        "Day 1 baseline",
        baseline,
        X_train,
        X_test,
        y_train,
        y_test,
    )

    day2_metrics = train_and_evaluate(
        "Day 2 improved model",
        improved,
        X_train,
        X_test,
        y_train,
        y_test,
    )

    DAY2_MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(improved, DAY2_MODEL_PATH)

    # Save the Day 2 confusion matrix.
    confusion = pd.DataFrame(
        day2_metrics["confusion_matrix"],
        index=[
            "actual_legitimate",
            "actual_phishing",
        ],
        columns=[
            "predicted_legitimate",
            "predicted_phishing",
        ],
    )

    confusion.to_csv(DAY2_CONFUSION_PATH)

    report = {
        "model_version": DAY2_VERSION,
        "training_date": datetime.now(timezone.utc).isoformat(),
        "dataset_size": len(df),
        "training_size": len(X_train),
        "testing_size": len(X_test),
        "split_method": "StratifiedGroupKFold using registered domains",
        "random_state": 42,
        "train_test_registered_domain_overlap": len(
            train_domains.intersection(test_domains)
        ),
        "baseline": baseline_metrics,
        "day2_improved_model": day2_metrics,
        "metric_differences_day2_minus_baseline": {
            metric: (
                day2_metrics[metric] - baseline_metrics[metric]
            )
            for metric in (
                "accuracy",
                "precision",
                "recall",
                "f1_score",
            )
        },
        "dataset_quality_note": (
            "Tranco popular-domain labels are provisional benign "
            "candidates, not independently verified safe URLs. "
            "Domain-aware splitting keeps each registered domain "
            "in only one partition."
        ),
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    register_day2_model(
        day2_metrics,
        len(df),
    )

    print("\n========== MODEL COMPARISON ==========")

    print(
        f"{'Metric':<15} {'Day 1':>10} {'Day 2':>10} {'Difference':>12}"
    )

    for metric in (
        "accuracy",
        "precision",
        "recall",
        "f1_score",
    ):
        old = baseline_metrics[metric]
        new = day2_metrics[metric]

        print(
            f"{metric:<15} {old:>10.4f} {new:>10.4f} "
            f"{new-old:>+12.4f}"
        )

    print("\nDomain overlap:", len(
        train_domains.intersection(test_domains)
    ))
    print("Day 2 model:", DAY2_MODEL_PATH)
    print("Comparison report:", REPORT_PATH)
    print("Confusion matrix:", DAY2_CONFUSION_PATH)
    print("Registered model version:", DAY2_VERSION)

    print("\nDay 2 training completed successfully.")


if __name__ == "__main__":
    main()
