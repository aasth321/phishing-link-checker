
"""Train, evaluate and register the baseline phishing classifier."""

import json
from datetime import datetime, timezone

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split

from app.core.config import MODEL_PATH, MODEL_VERSION, PROJECT_ROOT
from app.data.preprocessing import normalize_url
from app.database.connection import SessionLocal
from app.database.models import ModelVersion

from app.ml.features import build_baseline_pipeline
from app.ml.evaluate import evaluate_model


DATASET_PATH = (
    PROJECT_ROOT / "datasets" / "processed" / "urls.csv"
)

REPORT_PATH = (
    PROJECT_ROOT / "reports" / "model_evaluation.json"
)

CONFUSION_MATRIX_PATH = (
    PROJECT_ROOT / "reports" / "confusion_matrix.csv"
)


def load_training_data():
    """Load, validate and deduplicate the collected dataset."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    required_columns = {
        "normalized_url",
        "label",
        "source",
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Dataset missing columns: {missing}"
        )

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

    # Remove repeated URLs before creating the test set.
    # In case of label conflicts, retain the phishing label.
    df = (
        df.sort_values(
            "label",
            ascending=False,
        )
        .drop_duplicates(
            subset=["normalized_url"],
            keep="first",
        )
        .reset_index(drop=True)
    )

    class_counts = df["label"].value_counts()

    if set(class_counts.index) != {0, 1}:
        raise ValueError(
            "Training requires both phishing and "
            "legitimate candidate classes."
        )

    if class_counts.min() < 5:
        raise ValueError(
            "At least five unique records per class "
            "are required for this baseline split."
        )

    return df


def save_report(results: dict):
    """Save model evaluation results as JSON."""

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            results,
            file,
            indent=4,
        )


def register_model(metrics: dict, dataset_size: int):
    """Insert or update the trained model in SQLite."""

    with SessionLocal() as db:

        record = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.version == MODEL_VERSION
            )
            .one_or_none()
        )

        values = {
            "model_name": "Character TF-IDF + Logistic Regression",
            "training_date": datetime.now(timezone.utc),
            "dataset_size": dataset_size,
            "accuracy": metrics["accuracy"],
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1_score": metrics["f1_score"],
            "model_path": str(
                MODEL_PATH.relative_to(PROJECT_ROOT)
            ),
        }

        if record is None:
            record = ModelVersion(
                version=MODEL_VERSION,
                **values,
            )
            db.add(record)
        else:
            for key, value in values.items():
                setattr(record, key, value)

        db.commit()


def train_model():
    """Train and evaluate the complete baseline model."""

    print("\n===== BASELINE MODEL TRAINING =====")

    df = load_training_data()

    X = df["normalized_url"].tolist()
    y = df["label"].to_numpy()

    print(f"\nTotal unique URLs: {len(df)}")
    print("\nClass distribution:")
    print(df["label"].value_counts().to_string())

    # URL-level stratified split.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    print(f"\nTraining records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    print("\nBuilding baseline pipeline...")

    model = build_baseline_pipeline()

    print("Training model...")

    model.fit(
        X_train,
        y_train,
    )

    print("Generating test predictions...")

    predictions = model.predict(X_test)

    metrics = evaluate_model(
        y_test,
        predictions,
    )

    # Save the fitted pipeline, including TF-IDF.
    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model,
        MODEL_PATH,
    )

    source_distribution = {
        str(key): int(value)
        for key, value in (
            df["source"].value_counts().items()
        )
    }

    class_distribution = {
        str(key): int(value)
        for key, value in (
            df["label"].value_counts().items()
        )
    }

    report = {
        "model_version": MODEL_VERSION,
        "model_name": "Character TF-IDF + Logistic Regression",
        "training_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "dataset_size": len(df),
        "training_size": len(X_train),
        "testing_size": len(X_test),
        "split_method": "Stratified random URL-level 80:20 split",
        "random_state": 42,
        "class_distribution": class_distribution,
        "source_distribution": source_distribution,
        "metrics": metrics,
        "dataset_quality_note": (
            "Tranco top-site domains are provisional legitimate "
            "candidates, not independently verified safe URLs. "
            "Exact normalized URL duplicates are removed before "
            "splitting, but different URLs on the same domain may "
            "appear in both partitions. Metrics therefore describe "
            "URL-level held-out performance, not domain-level "
            "generalization."
        ),
    }

    save_report(report)

    # Save confusion matrix as a readable CSV.
    confusion = pd.DataFrame(
        metrics["confusion_matrix"],
        index=[
            "actual_legitimate",
            "actual_phishing",
        ],
        columns=[
            "predicted_legitimate",
            "predicted_phishing",
        ],
    )

    confusion.to_csv(CONFUSION_MATRIX_PATH)

    register_model(
        metrics,
        len(df),
    )

    print("\n===== MODEL EVALUATION =====")

    print(
        f"Accuracy:  {metrics['accuracy']:.4f}"
    )

    print(
        f"Precision: {metrics['precision']:.4f}"
    )

    print(
        f"Recall:    {metrics['recall']:.4f}"
    )

    print(
        f"F1-score:  {metrics['f1_score']:.4f}"
    )

    print("\nConfusion matrix:")
    print(
        pd.DataFrame(
            metrics["confusion_matrix"],
            index=["Actual Legitimate", "Actual Phishing"],
            columns=["Predicted Legitimate", "Predicted Phishing"],
        )
    )

    print("\nModel saved:", MODEL_PATH)
    print("Evaluation report saved:", REPORT_PATH)
    print("Confusion matrix saved:", CONFUSION_MATRIX_PATH)
    print("Model version registered in database.")

    return report


if __name__ == "__main__":
    train_model()
