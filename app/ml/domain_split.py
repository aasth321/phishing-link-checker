
"""Domain-aware train/test splitting for phishing URL datasets."""

import ipaddress
from urllib.parse import urlsplit

import numpy as np
import tldextract

from sklearn.model_selection import StratifiedGroupKFold


# Use the packaged Public Suffix List snapshot.
# This avoids downloading a new suffix list during execution.
_extract_domain = tldextract.TLDExtract(suffix_list_urls=())


def get_registered_domain(url: str) -> str:
    """Return the registered domain or IP address of a URL."""

    try:
        hostname = (urlsplit(url).hostname or "").lower()

        if not hostname:
            return "unknown:" + str(url)

        try:
            return str(ipaddress.ip_address(hostname))
        except ValueError:
            pass

        result = _extract_domain(hostname)

        domain = result.top_domain_under_public_suffix

        if domain:
            return domain.lower()

        return hostname

    except (ValueError, AttributeError):
        return "unknown:" + str(url)


def domain_aware_split(
    urls,
    labels,
    test_size: float = 0.20,
    random_state: int = 42,
):
    """
    Create a stratified group split.

    URLs from the same registered domain are assigned
    entirely to either training or testing.
    """

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    urls = np.asarray(urls, dtype=object)
    labels = np.asarray(labels, dtype=int)

    if len(urls) != len(labels) or len(urls) == 0:
        raise ValueError("URLs and labels must have equal nonzero lengths.")

    if set(np.unique(labels)) != {0, 1}:
        raise ValueError("Both classes 0 and 1 are required.")

    groups = np.asarray(
        [get_registered_domain(url) for url in urls],
        dtype=object,
    )

    group_counts = []

    for label in (0, 1):
        count = len(set(groups[labels == label]))
        group_counts.append(count)

    n_splits = min(
        5,
        min(group_counts),
    )

    if n_splits < 2:
        raise ValueError(
            "Not enough distinct registered domains per class "
            "for a group-aware train/test split."
        )

    splitter = StratifiedGroupKFold(
        n_splits=n_splits,
        shuffle=True,
        random_state=random_state,
    )

    overall_rate = float(np.mean(labels))

    best_split = None
    best_score = float("inf")

    for train_idx, test_idx in splitter.split(
        urls,
        labels,
        groups,
    ):
        if (
            set(np.unique(labels[train_idx])) != {0, 1}
            or set(np.unique(labels[test_idx])) != {0, 1}
        ):
            continue

        actual_test_size = len(test_idx) / len(labels)
        test_rate = float(np.mean(labels[test_idx]))

        score = (
            abs(actual_test_size - test_size)
            + abs(test_rate - overall_rate)
        )

        if score < best_score:
            best_score = score
            best_split = (train_idx, test_idx)

    if best_split is None:
        raise ValueError(
            "Unable to create a valid stratified domain-aware split. "
            "Check the dataset's class and domain distribution."
        )

    train_idx, test_idx = best_split

    train_domains = set(groups[train_idx])
    test_domains = set(groups[test_idx])

    if train_domains.intersection(test_domains):
        raise RuntimeError(
            "Domain leakage detected in train/test split."
        )

    return train_idx, test_idx, groups
