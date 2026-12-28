from datetime import datetime, timedelta, timezone
from ipaddress import ip_address

from fastapi import Request
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.database import get_db
from app.models import AuthRequestLimit


def allow_auth_request(request: Request) -> bool:
    if request.client is None:
        raise ValueError("Authentication request has no peer address")
    peer_ip = str(ip_address(request.client.host))
    db_generator = request.app.dependency_overrides.get(get_db, get_db)()
    try:
        db = next(db_generator)
        now = datetime.now(timezone.utc)
        dialect = db.get_bind().dialect.name
        if dialect == "postgresql":
            insert = postgres_insert(AuthRequestLimit)
        elif dialect == "sqlite":
            insert = sqlite_insert(AuthRequestLimit)
        else:
            raise RuntimeError(f"Unsupported database for authentication rate limiting: {dialect}")
        db.execute(delete(AuthRequestLimit).where(AuthRequestLimit.last_seen < now - timedelta(days=1)))
        db.execute(
            insert.values(peer_ip=peer_ip, timestamps=[], last_seen=now)
            .on_conflict_do_nothing(index_elements=["peer_ip"])
        )
        limit = db.scalar(select(AuthRequestLimit).where(AuthRequestLimit.peer_ip == peer_ip).with_for_update())
        if limit is None:
            raise RuntimeError("Could not establish authentication request limit")
        now = datetime.now(timezone.utc)
        recent = [timestamp for timestamp in limit.timestamps if timestamp > now.timestamp() - 60]
        allowed = len(recent) < 60
        if allowed:
            recent.append(now.timestamp())
        limit.timestamps = recent
        limit.last_seen = now
        db.commit()
        return allowed
    finally:
        db_generator.close()
