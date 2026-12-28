from datetime import datetime, timezone
from uuid import uuid4

from app.config import settings
from app.models import AuthSession, User
from app.security import token_digest, verify_password


def register_and_login(client, email="person@example.com", password="Correct horse battery1!"):
    response = client.post("/auth/register", json={"name": "Test Person", "email": email, "password": password})
    assert response.status_code == 201
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_profile_owner_can_view_and_update_without_returning_password_hash(client):
    register_and_login(client)

    response = client.get("/users/me/profile")
    assert response.status_code == 200
    assert "password_hash" not in response.json()

    csrf = client.cookies.get(settings.csrf_cookie_name)
    updated = client.patch(
        "/users/me/profile",
        json={"name": "Priya Sharma", "email": "Priya@Example.com"},
        headers={"X-CSRF-Token": csrf},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Priya Sharma"
    assert updated.json()["email"] == "priya@example.com"
    assert "password_hash" not in updated.json()


def test_profile_ownership_returns_403_for_another_user(client):
    csrf = register_and_login(client)
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="person@example.com").one()
        owner_id = owner.id

    second = client.post(
        "/auth/register",
        json={"name": "Second Person", "email": "second@example.com", "password": "Correct horse battery1!"},
    )
    assert second.status_code == 201
    with client.app.state.testing_session() as db:
        other = db.query(User).filter_by(email="second@example.com").one()
        other_id = other.id

    get_response = client.get(f"/users/{other_id}/profile")
    patch_response = client.patch(
        f"/users/{other_id}/profile",
        json={"name": "Not The Owner"},
        headers={"X-CSRF-Token": csrf},
    )

    assert get_response.status_code == 403
    assert patch_response.status_code == 403
    assert "Not The Owner" not in patch_response.text
    assert owner_id != other_id


def test_profile_rejects_duplicate_email(client):
    csrf = register_and_login(client)
    client.post("/auth/register", json={"name": "Second Person", "email": "second@example.com", "password": "Correct horse battery1!"})

    response = client.patch(
        "/users/me/profile",
        json={"email": "second@example.com"},
        headers={"X-CSRF-Token": csrf},
    )

    assert response.status_code == 409
    assert "already in use" in response.json()["detail"]


def test_password_change_updates_bcrypt_and_revokes_other_sessions(client):
    csrf = register_and_login(client)
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="person@example.com").one()
        db.add(
            AuthSession(
                id=str(uuid4()),
                user_id=user.id,
                token_hash=token_digest("another-session-token"),
                csrf_token_hash=token_digest("another-csrf-token"),
                created_at=datetime.now(timezone.utc),
                last_activity_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
        user_id = user.id

    response = client.post(
        "/users/me/password",
        json={
            "current_password": "Correct horse battery1!",
            "new_password": "VeryUniquePassword123!",
            "confirm_password": "VeryUniquePassword123!",
        },
        headers={"X-CSRF-Token": csrf},
    )

    assert response.status_code == 200
    assert "password_hash" not in response.json()
    assert "$2" not in response.text
    assert "password_hash" not in response.text.lower()

    with client.app.state.testing_session() as db:
        user = db.get(User, user_id)
        assert verify_password("VeryUniquePassword123!", user.password_hash)
        sessions = db.query(AuthSession).filter_by(user_id=user_id).all()
        active = [session for session in sessions if session.revoked_at is None]
        revoked = [session for session in sessions if session.revoked_at is not None]
        assert len(active) == 1
        assert len(revoked) == 1


def test_password_change_rejects_wrong_current_password(client):
    csrf = register_and_login(client)

    response = client.post(
        "/users/me/password",
        json={
            "current_password": "WrongPassword123!",
            "new_password": "VeryUniquePassword123!",
            "confirm_password": "VeryUniquePassword123!",
        },
        headers={"X-CSRF-Token": csrf},
    )

    assert response.status_code == 401
