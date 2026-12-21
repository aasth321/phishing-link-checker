
"""Tests for registered-domain-aware data splitting."""

import numpy as np

from app.ml.domain_split import (
    domain_aware_split,
    get_registered_domain,
)


def test_extract_registered_domain():
    result = get_registered_domain(
        "https://login.shop.example.co.uk/account"
    )

    assert result == "example.co.uk"


def test_extract_ip_address():
    result = get_registered_domain(
        "https://192.0.2.10/login"
    )

    assert result == "192.0.2.10"


def test_same_domain_is_grouped():
    urls = [
        "https://login.example.com/a",
        "https://shop.example.com/b",
        "https://account.example.com/c",
    ]

    domains = {
        get_registered_domain(url)
        for url in urls
    }

    assert len(domains) == 1


def test_domain_aware_train_test_split():
    phishing_urls = [
        f"https://phish{i}.com/login"
        for i in range(30)
    ]

    legitimate_urls = [
        f"https://good{i}.org/"
        for i in range(30)
    ]

    urls = np.asarray(
        phishing_urls + legitimate_urls,
        dtype=object,
    )

    labels = np.asarray(
        [1] * 30 + [0] * 30
    )

    train_idx, test_idx, groups = domain_aware_split(
        urls,
        labels,
        test_size=0.20,
        random_state=42,
    )

    train_groups = set(groups[train_idx])
    test_groups = set(groups[test_idx])

    assert train_groups.isdisjoint(test_groups)
    assert set(labels[train_idx]) == {0, 1}
    assert set(labels[test_idx]) == {0, 1}
