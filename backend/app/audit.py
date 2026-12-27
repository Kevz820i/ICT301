from ipaddress import ip_address

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import SecurityAuditLog


def record_security_event(
    db: Session,
    event_type: str,
    outcome: str,
    *,
    request: Request | None = None,
    user_id: int | None = None,
    target_user_id: int | None = None,
    reason: str | None = None,
    details: dict[str, str | int | None] | None = None,
) -> SecurityAuditLog:
    peer_ip = None
    if request is not None and request.client is not None:
        try:
            peer_ip = str(ip_address(request.client.host))
        except ValueError:
            peer_ip = None
    event = SecurityAuditLog(
        user_id=user_id,
        target_user_id=target_user_id,
        event_type=event_type,
        outcome=outcome,
        reason=reason,
        ip_address=peer_ip,
        details=details,
    )
    db.add(event)
    return event
