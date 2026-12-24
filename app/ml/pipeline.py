"""The machine learning pipeline used to classify URLs."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.url_features import URLFeatureExtractor, clean_url_text


def build_pipeline() -> Pipeline:
    """
    Build the phishing classifier.

    Two kinds of features are combined:
      1. char_tfidf  - groups of 3 to 5 characters found in the URL text,
                       e.g. "log", "ogin", "verif" (TF-IDF weighted).
      2. url_numeric - 32 measured values such as URL length, number of
                       dots, digits, special characters and keywords.

    Logistic Regression then learns one weight per feature. Because the
    model is linear, every prediction can be explained by listing the
    features with the largest weights (see app/ml/explain.py).
    """
    features = FeatureUnion([
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                max_features=200_000,
                sublinear_tf=True,
                # Remove http(s):// and www. before reading characters.
                preprocessor=clean_url_text,
                dtype=np.float64,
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
        ("features", features),
        (
            "classifier",
            LogisticRegression(
                class_weight="balanced",  # the classes have different sizes
                max_iter=2000,
                random_state=42,
            ),
        ),
    ])
