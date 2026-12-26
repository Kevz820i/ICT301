from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import AuthRequestLimit


def test_rate_limit_is_shared_and_expires(client):
    other_app = create_app()
    other_app.dependency_overrides = client.app.dependency_overrides.copy()
    with TestClient(other_app, client=("127.0.0.1", 50001)) as other:
        for _ in range(60):
            assert client.get("/auth/me").status_code == 401
        denied = other.get("/auth/me")
        assert denied.status_code == 429
        assert denied.headers["retry-after"] == "60"
        assert other.get("/health").status_code == 200
        with client.app.state.testing_session() as db:
            row = db.query(AuthRequestLimit).one()
            row.timestamps = [(datetime.now(timezone.utc) - timedelta(seconds=61)).timestamp()] * 60
            db.commit()
        assert other.get("/auth/me").status_code == 401


def test_rate_limit_is_independent_for_different_ips(client):
    with TestClient(client.app, client=("192.0.2.1", 50000)) as other:
        for _ in range(60):
            assert client.get("/auth/me").status_code == 401
        assert client.get("/auth/me").status_code == 429
        assert other.get("/auth/me").status_code == 401


def test_concurrent_requests_cannot_exceed_limit(client):
    def request(_):
        with TestClient(client.app, client=("192.0.2.2", 50000)) as peer:
            return peer.get("/auth/me").status_code

    with ThreadPoolExecutor(max_workers=12) as pool:
        statuses = list(pool.map(request, range(61)))
    assert statuses.count(401) == 60
    assert statuses.count(429) == 1
