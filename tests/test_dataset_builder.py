
from app.data.dataset_builder import build_dataset


def test_dataset_labels():
    records, stats = build_dataset([
        (
            "openphish",
            1,
            ["https://bad.example"],
        ),
        (
            "tranco_top_sites_proxy",
            0,
            ["https://good.example"],
        ),
    ])

    assert len(records) == 2

    labels = {
        item["normalized_url"]: item["label"]
        for item in records
    }

    assert labels["https://bad.example/"] == 1
    assert labels["https://good.example/"] == 0


def test_duplicate_urls_removed():
    records, stats = build_dataset([
        (
            "openphish",
            1,
            ["https://bad.example"],
        ),
        (
            "other_source",
            1,
            ["https://bad.example/"],
        ),
    ])

    assert len(records) == 1
    assert stats["duplicate_records"] == 1


def test_phishing_label_wins_conflict():
    records, stats = build_dataset([
        (
            "tranco_top_sites_proxy",
            0,
            ["https://example.org"],
        ),
        (
            "openphish",
            1,
            ["https://example.org/"],
        ),
    ])

    assert len(records) == 1
    assert records[0]["label"] == 1
    assert stats["label_conflicts"] == 1


def test_invalid_records_removed():
    records, stats = build_dataset([
        (
            "openphish",
            1,
            [
                "https://good.example",
                "javascript:alert(1)",
            ],
        )
    ])

    assert len(records) == 1
    assert stats["invalid_records"] == 1
