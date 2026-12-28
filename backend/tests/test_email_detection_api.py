import logging

from sqlalchemy import select

from app.config import settings
from app.models import EmailDetectionResult, User
from scripts.seed_lessons import seed_learning_centre


def register_and_login(client, email="person@example.com"):
    registration = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": email, "password": "Correct horse battery1!"},
    )
    assert registration.status_code == 201
    login = client.post("/auth/login", json={"email": email, "password": "Correct horse battery1!"})
    assert login.status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def submit_email(client, csrf_token, email_text):
    return client.post(
        "/detection/email-check",
        json={"email_text": email_text},
        headers={"X-CSRF-Token": csrf_token},
    )


def test_email_check_persists_only_result_metadata_and_does_not_log_content(client, caplog):
    csrf_token = register_and_login(client)
    marker = "PRIVATE-CONTENT-MARKER-7a4d"
    email_text = f"Ordinary meeting update with no warning signs. {marker}"
    caplog.set_level(logging.INFO)

    response = submit_email(client, csrf_token, email_text)

    assert response.status_code == 200
    assert marker not in response.text
    assert marker not in caplog.text
    assert response.json()["score"] == 0
    assert response.json()["risk_level"] == "Low risk"
    assert response.json()["findings"] == []
    assert response.json()["result_source"] == "rules"

    with client.app.state.testing_session() as db:
        result = db.scalar(select(EmailDetectionResult))
        user = db.scalar(select(User).where(User.email == "person@example.com"))
        assert result is not None
        assert result.user_id == user.id
        assert result.input_type == "email"
        assert result.score == 0
        assert result.risk_level == "Low risk"
        assert result.warning_signs == []
        assert result.result_source == "rules"
        assert marker not in str(result.warning_signs)


def test_email_check_requires_authentication(client):
    response = client.post(
        "/detection/email-check",
        json={"email_text": "This message has enough content for validation."},
    )
    history = client.get("/detection/email-checks")

    assert response.status_code == 401
    assert history.status_code == 401


def test_email_check_validates_minimum_maximum_and_whitespace_without_echoing_content(client):
    csrf_token = register_and_login(client)
    oversized_marker = "PRIVATE-OVERSIZED-CONTENT"
    invalid_values = ["abc", " " * 20, oversized_marker + ("x" * 20_000)]

    for email_text in invalid_values:
        response = submit_email(client, csrf_token, email_text)
        assert response.status_code == 422
        assert email_text[:40] not in response.text

    with client.app.state.testing_session() as db:
        assert db.scalar(select(EmailDetectionResult.id)) is None


def test_email_history_is_owner_scoped_and_contains_no_submitted_text(client):
    first_csrf = register_and_login(client)
    first_result = submit_email(
        client,
        first_csrf,
        "Please act now and enter your password to keep access.",
    )
    assert first_result.status_code == 200
    first_result_id = first_result.json()["id"]

    client.post(
        "/auth/register",
        json={"name": "Second Person", "email": "second@example.com", "password": "Correct horse battery1!"},
    )
    second_login = client.post(
        "/auth/login",
        json={"email": "second@example.com", "password": "Correct horse battery1!"},
    )
    assert second_login.status_code == 200

    empty_history = client.get("/detection/email-checks")
    assert empty_history.status_code == 200
    assert empty_history.json() == {"items": []}

    second_csrf = client.cookies.get(settings.csrf_cookie_name)
    second_result = submit_email(
        client,
        second_csrf,
        "Please review this routine notice before the end of the week.",
    )
    assert second_result.status_code == 200
    history = client.get("/detection/email-checks")

    assert history.status_code == 200
    assert len(history.json()["items"]) == 1
    item = history.json()["items"][0]
    assert item["id"] == second_result.json()["id"]
    assert item["id"] != first_result_id
    assert "email_text" not in item
    assert "email_preview" not in item


def test_email_result_returns_matching_published_lesson_link_and_none_when_no_match(client):
    with client.app.state.testing_session() as db:
        seed_learning_centre(db)

    csrf_token = register_and_login(client)
    matching = submit_email(
        client,
        csrf_token,
        "URGENT: enter your password immediately or your account will be suspended.",
    )
    assert matching.status_code == 200
    links = matching.json()["lesson_links"]
    assert any(link["link"].startswith("/learning-centre/lessons/") for link in links)
    assert any(
        "password" in (link["slug"] or "").casefold()
        or "password" in (link["title"] or "").casefold()
        for link in links
    )

    no_match = submit_email(
        client,
        csrf_token,
        "A routine project update for the team with no suspicious request.",
    )
    assert no_match.status_code == 200
    assert no_match.json()["lesson_links"] == []
