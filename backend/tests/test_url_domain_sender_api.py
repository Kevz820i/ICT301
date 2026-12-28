import logging

from sqlalchemy import select

from app.config import settings
from app.models import EmailDetectionResult, User


def register_and_login(client):
    registration = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"},
    )
    assert registration.status_code == 201
    login = client.post(
        "/auth/login",
        json={"email": "person@example.com", "password": "Correct horse battery1!"},
    )
    assert login.status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def submit_check(client, csrf_token, payload):
    return client.post(
        "/detection/url-domain-sender-check",
        json=payload,
        headers={"X-CSRF-Token": csrf_token} if csrf_token else {},
    )


def test_url_domain_sender_check_requires_authentication_and_csrf(client):
    payload = {"input_type": "domain", "value": "example.com"}
    assert submit_check(client, None, payload).status_code == 401

    register_and_login(client)
    response = submit_check(client, None, payload)

    assert response.status_code == 403
    with client.app.state.testing_session() as db:
        assert db.scalar(select(EmailDetectionResult.id)) is None


def test_url_domain_sender_check_handles_each_input_type(client):
    csrf_token = register_and_login(client)
    payloads = [
        {"input_type": "url", "value": "https://bit.ly/example"},
        {"input_type": "domain", "value": "example.com"},
        {
            "input_type": "sender",
            "sender_address": "billing@acme.example",
            "display_name": "Acme Billing",
            "reply_to": "reply@other.example",
        },
    ]

    responses = [submit_check(client, csrf_token, payload) for payload in payloads]

    assert all(response.status_code == 200 for response in responses)
    assert [response.json()["result_source"] for response in responses] == ["rules"] * 3
    assert responses[0].json()["findings"][0]["warning_sign"] == "SHORTENED_URL"
    assert responses[2].json()["findings"][0]["warning_sign"] == "REPLY_TO_MISMATCH"

    with client.app.state.testing_session() as db:
        records = db.scalars(select(EmailDetectionResult).order_by(EmailDetectionResult.id)).all()
        assert [record.input_type for record in records] == ["url", "domain", "sender"]


def test_medium_rule_result_is_returned_unchanged_when_ai_is_unavailable(client):
    csrf_token = register_and_login(client)

    response = submit_check(
        client,
        csrf_token,
        {"input_type": "url", "value": "http://192.0.2.10"},
    )

    assert response.status_code == 200
    assert response.json()["score"] == 45
    assert response.json()["risk_level"] == "Medium risk"
    assert response.json()["result_source"] == "rules"


def test_invalid_and_oversized_checks_create_no_result_or_echo_input(client, caplog):
    csrf_token = register_and_login(client)
    caplog.set_level(logging.INFO)
    private_marker = "PRIVATE-URL-INPUT-9b11"
    invalid_payloads = [
        {"input_type": "domain", "value": private_marker},
        {"input_type": "url", "value": "http://example.com/" + ("x" * 2_000)},
    ]

    for payload in invalid_payloads:
        response = submit_check(client, csrf_token, payload)
        assert response.status_code == 422
        assert private_marker not in response.text

    assert private_marker not in caplog.text
    with client.app.state.testing_session() as db:
        assert db.scalar(select(EmailDetectionResult.id)) is None


def test_scan_persists_only_metadata_and_does_not_log_or_return_submitted_values(client, caplog):
    csrf_token = register_and_login(client)
    caplog.set_level(logging.INFO)
    private_values = (
        "https://private-url-marker-9b11.example/path",
        "private-domain-marker-9b11.example",
        "private-sender-marker-9b11@example.com",
        "private-display-marker-9b11",
        "private-reply-marker-9b11@other.example",
    )

    payloads = [
        {"input_type": "url", "value": private_values[0]},
        {"input_type": "domain", "value": private_values[1]},
        {
            "input_type": "sender",
            "sender_address": private_values[2],
            "display_name": private_values[3],
            "reply_to": private_values[4],
        },
    ]
    responses = [submit_check(client, csrf_token, payload) for payload in payloads]

    assert all(response.status_code == 200 for response in responses)
    assert all(value not in response.text for response in responses for value in private_values)
    assert all(value not in caplog.text for value in private_values)

    with client.app.state.testing_session() as db:
        results = db.scalars(select(EmailDetectionResult).order_by(EmailDetectionResult.id)).all()
        user = db.scalar(select(User).where(User.email == "person@example.com"))
        assert [result.input_type for result in results] == ["url", "domain", "sender"]
        assert all(result.user_id == user.id for result in results)
        assert all(result.result_source == "rules" for result in results)
        assert results[2].score == 30
        assert results[2].risk_level == "Medium risk"
        assert results[2].warning_signs == ["REPLY_TO_MISMATCH"]
        assert all(
            value not in str(
                [(result.input_type, result.score, result.risk_level, result.warning_signs) for result in results]
            )
            for value in private_values
        )
