from datetime import datetime, timezone

from app.config import settings
from app.feedback_status import transition_feedback_status
from app.models import (
    DetectionFeedback,
    DetectionFeedbackComment,
    EmailDetectionResult,
    User,
)


PASSWORD = "Correct horse battery1!"


def register_and_login(client, email):
    assert client.post(
        "/auth/register",
        json={"name": "Feedback User", "email": email, "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": email, "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def add_result(client, email="feedback-owner@example.com"):
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email=email).one()
        result = EmailDetectionResult(
            user_id=user.id,
            created_at=datetime.now(timezone.utc),
            input_type="email",
            score=70,
            risk_level="High risk",
            warning_signs=["CREDENTIAL_REQUEST"],
            result_source="rules",
            subject_preview="Password request",
            ai_completed=False,
        )
        db.add(result)
        db.commit()
        return result.id


def test_owner_submit_duplicate_resolved_and_new_report(client):
    csrf_token = register_and_login(client, "feedback-owner@example.com")
    result_id = add_result(client)

    first = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "SHOULD_BE_LOWER", "comment": "I verified it separately."},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert first.status_code == 200
    feedback_id = first.json()["id"]
    assert first.json()["status"] == "SUBMITTED"

    duplicate = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "OTHER"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["feedback_id"] == feedback_id

    with client.app.state.testing_session() as db:
        feedback = db.get(DetectionFeedback, feedback_id)
        transition_feedback_status(feedback, "IN_REVIEW")
        transition_feedback_status(
            feedback,
            "RESOLVED",
            outcome="CORRECTED",
            admin_note="The rule was updated.",
        )
        db.commit()

    resolved = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "EXPLANATION_WRONG"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "SUBMITTED"
    assert resolved.json()["id"] != feedback_id


def test_foreign_or_missing_result_gets_404_and_comment_limits(client):
    owner_csrf = register_and_login(client, "feedback-owner@example.com")
    result_id = add_result(client)
    submitted = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "OTHER"},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert submitted.status_code == 200
    feedback_id = submitted.json()["id"]

    over_limit = client.post(
        f"/feedback/{feedback_id}/comments",
        json={"text": "x" * 501},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert over_limit.status_code == 422

    register_and_login(client, "feedback-other@example.com")
    other_csrf = client.cookies.get(settings.csrf_cookie_name)
    assert client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "OTHER"},
        headers={"X-CSRF-Token": other_csrf},
    ).status_code == 404
    assert client.post(
        "/history/999999/feedback",
        json={"reason": "OTHER"},
        headers={"X-CSRF-Token": other_csrf},
    ).status_code == 404


def test_comment_open_only_and_resolved_refuses(client):
    csrf_token = register_and_login(client, "feedback-owner@example.com")
    result_id = add_result(client)
    submitted = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "SHOULD_BE_HIGHER"},
        headers={"X-CSRF-Token": csrf_token},
    )
    feedback_id = submitted.json()["id"]

    comment = client.post(
        f"/feedback/{feedback_id}/comments",
        json={"text": "Please review this again."},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert comment.status_code == 200
    assert comment.json()["text"] == "Please review this again."

    with client.app.state.testing_session() as db:
        feedback = db.get(DetectionFeedback, feedback_id)
        transition_feedback_status(feedback, "IN_REVIEW")
        transition_feedback_status(
            feedback,
            "RESOLVED",
            outcome="NO_CHANGE",
            admin_note="The original result is retained.",
        )
        db.commit()

    refused = client.post(
        f"/feedback/{feedback_id}/comments",
        json={"text": "Late comment"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert refused.status_code == 409


def test_feedback_list_detail_resolved_data_and_history_indicator(client):
    csrf_token = register_and_login(client, "feedback-owner@example.com")
    result_id = add_result(client)
    submitted = client.post(
        f"/history/{result_id}/feedback",
        json={"reason": "EXPLANATION_WRONG", "comment": "The explanation is unclear."},
        headers={"X-CSRF-Token": csrf_token},
    )
    feedback_id = submitted.json()["id"]

    open_detail = client.get(f"/history/{result_id}")
    assert open_detail.status_code == 200
    assert open_detail.json()["open_feedback"] is True
    assert open_detail.json()["open_feedback_id"] == feedback_id

    listed = client.get("/feedback")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["id"] == feedback_id
    assert listed.json()["items"][0]["status"] == "SUBMITTED"
    assert listed.json()["items"][0]["preview"] == "Password request"

    detail = client.get(f"/feedback/{feedback_id}")
    assert detail.status_code == 200
    assert detail.json()["comments"][0]["text"] == "The explanation is unclear."

    with client.app.state.testing_session() as db:
        feedback = db.get(DetectionFeedback, feedback_id)
        transition_feedback_status(feedback, "IN_REVIEW")
        transition_feedback_status(
            feedback,
            "RESOLVED",
            outcome="NO_CHANGE",
            admin_note="The original classification is correct.",
        )
        db.commit()

    resolved = client.get(f"/feedback/{feedback_id}")
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"
    assert resolved.json()["outcome"] == "NO_CHANGE"
    assert resolved.json()["admin_note"] == "The original classification is correct."
    assert resolved.json()["resolved_at"] is not None

    closed_history = client.get(f"/history/{result_id}")
    assert closed_history.json()["open_feedback"] is False
    assert closed_history.json()["open_feedback_id"] is None

    register_and_login(client, "feedback-other@example.com")
    assert client.get(f"/feedback/{feedback_id}").status_code == 404
