from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import AuthSession, SecurityAuditLog


def authenticated_client(client):
    client.post("/auth/register", json={"name": "Test Person", "email": "person@example.com", "password": "Correct horse battery1!"})
    response = client.post("/auth/login", json={"email": "person@example.com", "password": "Correct horse battery1!"})
    assert response.status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_current_user_refreshes_activity_and_prevents_private_caching(client):
    authenticated_client(client)
    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    with client.app.state.testing_session() as db:
        auth_session = db.query(AuthSession).one()
        assert auth_session.last_activity_at >= auth_session.created_at


def test_idle_session_expires_and_is_revoked(client):
    authenticated_client(client)
    with client.app.state.testing_session() as db:
        auth_session = db.query(AuthSession).one()
        auth_session.last_activity_at = datetime.now(timezone.utc) - timedelta(minutes=31)
        db.commit()

    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == {"code": "session_expired", "reason": "inactivity"}
    with client.app.state.testing_session() as db:
        assert db.query(AuthSession).one().revoked_at is not None


def test_absolute_session_limit_expires_even_after_recent_activity(client):
    authenticated_client(client)
    with client.app.state.testing_session() as db:
        auth_session = db.query(AuthSession).one()
        now = datetime.now(timezone.utc)
        auth_session.created_at = now - timedelta(hours=8, seconds=1)
        auth_session.last_activity_at = now
        db.commit()

    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == {"code": "session_expired", "reason": "maximum_duration"}


def test_csrf_protected_logout_revokes_session_immediately(client):
    csrf_token = authenticated_client(client)
    response = client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 200
    assert response.json() == {"status": "signed_out"}
    assert client.get("/auth/me").status_code == 401
    with client.app.state.testing_session() as db:
        assert db.query(AuthSession).one().revoked_at is not None
        events = [entry.event_type for entry in db.query(SecurityAuditLog).all()]
        assert "sign_in_succeeded" in events
        assert "sign_out" in events


def test_logout_without_csrf_is_rejected(client):
    authenticated_client(client)
    response = client.post("/auth/logout")
    assert response.status_code == 403