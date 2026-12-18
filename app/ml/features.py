
"""Feature extraction and baseline classifier construction."""

import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def build_baseline_pipeline() -> Pipeline:
    """
    Create a character-level TF-IDF and Logistic Regression pipeline.
    """

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                min_df=1,
                max_features=200000,
                lowercase=True,
                sublinear_tf=True,
                dtype=np.float32,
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

    return pipeline
