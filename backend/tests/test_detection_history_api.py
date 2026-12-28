from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import EmailDetectionResult, User


PASSWORD = "Correct horse battery1!"


def register_and_login(client, email):
    assert client.post(
        "/auth/register",
        json={"name": "History User", "email": email, "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": email, "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_history_is_owner_only_newest_and_private(client):
    register_and_login(client, "history-owner@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="history-owner@example.com").one()
        other = User(
            email="history-other@example.com",
            password_hash="unused",
            role="user",
        )
        db.add(other)
        db.flush()
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now,
                    input_type="email",
                    score=80,
                    risk_level="High risk",
                    warning_signs=["URGENCY_LANGUAGE"],
                    result_source="rules",
                    subject_preview="Urgent invoice",
                    sender_preview="billing@example.com",
                    findings=[{"warning_sign": "URGENCY_LANGUAGE", "explanation": "Act now"}],
                    advice="Verify separately.",
                    sources=["Rule-based check"],
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now - timedelta(days=5),
                    input_type="url",
                    score=20,
                    risk_level="Low risk",
                    warning_signs=[],
                    result_source="rules",
                    address_preview="evil.example/login",
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=other.id,
                    created_at=now,
                    input_type="email",
                    score=90,
                    risk_level="High risk",
                    warning_signs=["CREDENTIAL_REQUEST"],
                    result_source="rules",
                    subject_preview="PRIVATE-OTHER-SUBJECT",
                    ai_completed=False,
                ),
            ]
        )
        db.commit()

    first = client.get("/history")
    assert first.status_code == 200
    assert first.json()["total"] == 2
    assert [item["preview"] for item in first.json()["items"]] == [
        "Urgent invoice",
        "evil.example/login",
    ]
    assert "PRIVATE-OTHER-SUBJECT" not in first.text
    assert "email_text" not in first.text
    assert "body" not in first.text


def test_history_filters_search_pagination_and_sydney_dates(client):
    register_and_login(client, "history-filter@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="history-filter@example.com").one()
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now,
                    input_type="email",
                    score=80,
                    risk_level="High risk",
                    warning_signs=["URGENCY_LANGUAGE"],
                    result_source="rules",
                    subject_preview="Quarterly invoice",
                    sender_preview="accounts@example.com",
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now - timedelta(days=45),
                    input_type="email",
                    score=80,
                    risk_level="High risk",
                    warning_signs=["URGENCY_LANGUAGE"],
                    result_source="rules",
                    subject_preview="Old invoice",
                    sender_preview="old@example.com",
                    ai_completed=False,
                ),
            ]
            + [
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now - timedelta(days=10),
                    input_type="email",
                    score=30,
                    risk_level="Medium risk",
                    warning_signs=[],
                    result_source="rules",
                    subject_preview=f"Extra {index}",
                    ai_completed=False,
                )
                for index in range(25)
            ]
        )
        db.commit()

    combined = client.get("/history", params={"type": "email", "risk": "High risk", "q": "invoice", "page": 1})
    assert combined.status_code == 200
    assert combined.json()["total"] == 2

    thirty = (datetime.now(timezone.utc) - timedelta(days=30)).date().isoformat()
    today = datetime.now(timezone.utc).date().isoformat()
    high_recent = client.get(
        "/history",
        params={"type": "email", "risk": "High risk", "from": thirty, "to": today},
    )
    assert high_recent.status_code == 200
    assert high_recent.json()["total"] >= 1

    paged = client.get("/history", params={"page": 2})
    assert paged.status_code == 200
    assert paged.json()["page_size"] == 20
    assert paged.json()["total"] == 27
    assert len(paged.json()["items"]) == 7

    past_end = client.get("/history", params={"page": 99})
    assert past_end.status_code == 200
    assert past_end.json()["items"] == []
    assert past_end.json()["total"] == 27

    assert client.get("/history", params={"type": "bad"}).status_code == 422
    assert client.get("/history", params={"risk": "Dangerous"}).status_code == 422
    assert client.get("/history", params={"from": "2026-02-30"}).status_code == 422
    assert client.get(
        "/history",
        params={"from": "2026-12-28", "to": "2026-12-01"},
    ).status_code == 422


def test_history_requires_authentication_and_new_user_empty(client):
    assert client.get("/history").status_code == 401
    register_and_login(client, "new-history@example.com")
    response = client.get("/history")
    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_history_detail_rule_metadata_and_owner_404(client):
    register_and_login(client, "detail-owner@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="detail-owner@example.com").one()
        db.add(
            EmailDetectionResult(
                user_id=owner.id,
                created_at=datetime.now(timezone.utc),
                input_type="email",
                score=70,
                risk_level="High risk",
                warning_signs=["CREDENTIAL_REQUEST"],
                result_source="rules",
                subject_preview="Password request",
                sender_preview="billing@example.com",
                findings=[
                    {
                        "warning_sign": "CREDENTIAL_REQUEST",
                        "explanation": "The message asks for a password.",
                    }
                ],
                advice="Do not share credentials. Verify with a trusted contact.",
                sources=["Rule-based check"],
                ai_completed=False,
            )
        )
        db.commit()
        owned = db.query(EmailDetectionResult).filter_by(user_id=owner.id).one()
        owned_id = owned.id

    detail = client.get(f"/history/{owned_id}")
    assert detail.status_code == 200
    assert detail.json()["findings"][0]["warning_sign"] == "CREDENTIAL_REQUEST"
    assert detail.json()["advice"] == "Do not share credentials. Verify with a trusted contact."
    assert detail.json()["sources"] == ["Rule-based check"]
    assert detail.json()["ai_completed"] is False

    register_and_login(client, "detail-other@example.com")
    foreign = client.get(f"/history/{owned_id}")
    missing = client.get("/history/999999")
    assert foreign.status_code == 404
    assert missing.status_code == 404
    assert foreign.json() == missing.json()


def test_history_old_row_preview_and_findings_fallback(client):
    register_and_login(client, "old-history@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="old-history@example.com").one()
        db.add(
            EmailDetectionResult(
                user_id=owner.id,
                created_at=datetime.now(timezone.utc),
                input_type="email",
                score=0,
                risk_level="Low risk",
                warning_signs=[],
                result_source="rules",
                ai_completed=False,
            )
        )
        db.commit()
        result_id = db.query(EmailDetectionResult).filter_by(user_id=owner.id).one().id

    listed = client.get("/history")
    assert listed.json()["items"][0]["preview"] == "(no preview)"

    detail = client.get(f"/history/{result_id}")
    assert detail.status_code == 200
    assert detail.json()["preview"] == "(no preview)"
    assert detail.json()["findings"] is None
    assert detail.json()["findings_message"] == "No findings are available"


def test_history_loads_large_owner_page_and_never_selects_raw_body(client):
    import time

    register_and_login(client, "large-history@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="large-history@example.com").one()
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now - timedelta(seconds=index),
                    input_type="email" if index % 2 == 0 else "url",
                    score=index % 101,
                    risk_level="High risk" if index % 3 == 0 else "Low risk",
                    warning_signs=[],
                    result_source="rules",
                    subject_preview=f"Check {index}",
                    address_preview=f"example.com/path-{index}" if index % 2 else None,
                    ai_completed=False,
                )
                for index in range(1001)
            ]
        )
        db.commit()

    started = time.monotonic()
    response = client.get("/history")
    elapsed = time.monotonic() - started
    assert response.status_code == 200
    assert response.json()["total"] == 1001
    assert len(response.json()["items"]) == 20
    assert elapsed < 2.0
    assert "email_text" not in response.text
