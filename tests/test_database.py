
from app.database.models import URLRecord, Verdict


def test_insert_url(db_session):
    record = URLRecord(
        original_url="https://example.com/",
        normalized_url="https://example.com/",
        source="test",
        true_label=0,
    )

    db_session.add(record)
    db_session.commit()

    saved = db_session.query(URLRecord).first()

    assert saved is not None
    assert saved.normalized_url == "https://example.com/"
    assert saved.true_label == 0


def test_insert_unknown_ground_truth_url(db_session):
    record = URLRecord(
        original_url="https://new-example.com/",
        normalized_url="https://new-example.com/",
        source="api_submission",
        true_label=None,
    )

    db_session.add(record)
    db_session.commit()

    assert record.true_label is None


def test_store_prediction(db_session):
    record = URLRecord(
        original_url="https://phishing-test.example/",
        normalized_url="https://phishing-test.example/",
        source="test",
        true_label=1,
    )

    db_session.add(record)
    db_session.flush()

    verdict = Verdict(
        url_id=record.id,
        predicted_label="phishing",
        confidence_score=0.95,
        model_version="baseline-v1",
    )

    db_session.add(verdict)
    db_session.commit()

    saved = db_session.query(Verdict).first()

    assert saved is not None
    assert saved.url_id == record.id
    assert saved.predicted_label == "phishing"
    assert saved.model_version == "baseline-v1"
    assert saved.url.normalized_url == record.normalized_url
