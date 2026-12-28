from app.detection_history import (
    bounded_address_preview,
    bounded_sender_preview,
    bounded_subject_preview,
)


def test_subject_sender_and_address_preview_privacy_bounds():
    email_text = (
        "Subject: " + ("A" * 100) + "\n"
        "From: Example Person <private.sender@example.com>\n\n"
        "PRIVATE EMAIL BODY MARKER 5f2c"
    )
    assert bounded_subject_preview(email_text) == ("A" * 80)
    assert bounded_sender_preview(email_text) == "private.sender@example.com"

    url = "https://evil.example/login?token=abc&email=a@b.com#fragment"
    assert bounded_address_preview(url, "url") == "evil.example/login"
    assert "token" not in bounded_address_preview(url, "url")
    assert "a@b.com" not in bounded_address_preview(url, "url")
    assert "fragment" not in bounded_address_preview(url, "url")


def test_detection_result_creation_saves_no_email_body(client):
    csrf_token = None
    registration = client.post(
        "/auth/register",
        json={
            "name": "History User",
            "email": "history-preview@example.com",
            "password": "Correct horse battery1!",
        },
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={
            "email": "history-preview@example.com",
            "password": "Correct horse battery1!",
        },
    )
    assert login.status_code == 200
    from app.config import settings
    csrf_token = client.cookies.get(settings.csrf_cookie_name)

    marker = "PRIVATE-EMAIL-BODY-MARKER-6aa1"
    response = client.post(
        "/detection/email-check",
        json={"email_text": f"Subject: Invoice review\nFrom: Billing <billing@example.com>\n\n{marker}"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 200

    with client.app.state.testing_session() as db:
        from app.models import EmailDetectionResult
        result = db.query(EmailDetectionResult).one()
        assert result.subject_preview == "Invoice review"
        assert result.sender_preview == "billing@example.com"
        assert result.ai_completed is False
        assert result.findings is not None
        assert result.advice
        assert result.sources == ["Rule-based check"]
        assert marker not in str([
            result.subject_preview,
            result.sender_preview,
            result.address_preview,
            result.findings,
            result.advice,
            result.sources,
        ])


def test_url_check_saves_domain_path_only(client):
    from app.config import settings

    assert client.post(
        "/auth/register",
        json={
            "name": "URL History",
            "email": "url-history@example.com",
            "password": "Correct horse battery1!",
        },
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={
            "email": "url-history@example.com",
            "password": "Correct horse battery1!",
        },
    ).status_code == 200
    csrf_token = client.cookies.get(settings.csrf_cookie_name)

    response = client.post(
        "/detection/url-domain-sender-check",
        json={
            "input_type": "url",
            "value": "https://evil.example/login?token=abc&email=a@b.com#fragment",
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 200

    with client.app.state.testing_session() as db:
        from app.models import EmailDetectionResult
        result = db.query(EmailDetectionResult).one()
        assert result.address_preview == "evil.example/login"
        assert "token" not in result.address_preview
        assert "a@b.com" not in result.address_preview
        assert "fragment" not in result.address_preview
