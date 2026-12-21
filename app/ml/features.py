
"""Day 1 baseline and Day 2 improved ML pipelines."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.url_features import URLFeatureExtractor


def build_baseline_pipeline() -> Pipeline:
    """
    Original Day 1 character-level TF-IDF baseline.
    """

    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                min_df=1,
                max_features=200000,
                lowercase=True,
                sublinear_tf=True,
                dtype=None,
            ),
        ),
        (
            "classifier",
            LogisticRegression(
                alpha=1.0,
                class_weight="balanced",
                max_iter=1000,
                solver="lbfgs",
                random_state=42,
            ),
        ),
    ])


def build_day2_pipeline() -> Pipeline:
    """
    Improved Day 2 model combining:

    1. Character-level TF-IDF features.
    2. Engineered numerical URL features.
    3. Logistic Regression classification.
    """

    combined_features = FeatureUnion([
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                min_df=1,
                max_features=200000,
                lowercase=True,
                sublinear_tf=True,
            ),
        ),
        (
            "url_numeric",
            Pipeline([
                ("extract", URLFeatureExtractor()),
                ("scale", StandardScaler(with_mean=False)),
            ]),
        ),
    ])

    return Pipeline([
        ("features", combined_features),
        (
            "classifier",
            LogisticRegression(
                alpha=1.0,
                class_weight="balanced",
                max_iter=1500,
                solver="lbfgs",
                random_state=42,
            ),
        ),
    ])
