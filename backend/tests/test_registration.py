import bcrypt
import pytest
from sqlalchemy import select

from app.models import SecurityAuditLog, User


def test_registration_persists_bcrypt_hash_and_safe_defaults(client):
    response = client.post(
        "/auth/register",
        json={"name": " Test Person ", "email": "Person@Example.com", "password": "Correct horse battery1!"},
    )

    assert response.status_code == 201
    assert response.json()["email"] == "person@example.com"
    assert response.json()["role"] == "user"
    assert response.json()["is_active"] is True
    assert "password" not in response.json()

    with client.app.state.testing_session() as db:
        user = db.scalar(select(User).where(User.email == "person@example.com"))
        assert user is not None
        assert user.name == "Test Person"
        assert bcrypt.checkpw(b"Correct horse battery1!", user.password_hash.encode("ascii"))
        assert user.password_hash.startswith("$2b$")
        assert db.query(SecurityAuditLog).filter_by(user_id=user.id, event_type="registration_succeeded").count() == 1


def test_registration_rejects_duplicate_email_case_insensitively(client):
    payload = {"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"}
    assert client.post("/auth/register", json=payload).status_code == 201
    response = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": "Person@Example.com", "password": "Correct horse battery1!"},
    )
    assert response.status_code == 409


def test_registration_does_not_accept_client_selected_role(client):
    response = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": "admin@example.com", "password": "Correct horse battery1!", "role": "admin"},
    )
    assert response.status_code == 422


def test_registration_rejects_password_over_bcrypt_byte_limit(client):
    response = client.post(
        "/auth/register",
        json={"name": "Test Person", "email": "person@example.com", "password": "é" * 37},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("password", ["alllowercase1!", "ALLUPPERCASE1!", "NoNumbers!!", "NoSpecial123", "Short1!", "ShortPass1!"])
def test_registration_rejects_missing_password_requirement(client, password):
    response = client.post("/auth/register", json={"name": "Test Person", "email": "person@example.com", "password": password})
    assert response.status_code == 422
    with client.app.state.testing_session() as db:
        assert db.query(User).count() == 0


def test_registration_requires_nonblank_name(client):
    response = client.post("/auth/register", json={"name": "   ", "email": "person@example.com", "password": "Correct horse battery1!"})
    assert response.status_code == 422


def test_registration_validation_does_not_echo_password(client):
    response = client.post("/auth/register", json={"name": "Test Person", "email": "person@example.com", "password": "ShortPass1!"})
    assert response.status_code == 422
    assert "ShortPass1!" not in response.text
    with client.app.state.testing_session() as db:
        assert db.query(SecurityAuditLog).filter_by(event_type="registration_failed").count() == 1