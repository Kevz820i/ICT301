import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import AuthSession, User
from app.security import new_opaque_token, token_digest


def issue_session(db: Session, user_id: int, *, second_factor_verified: bool = False) -> tuple[str, str]:
    session_token = new_opaque_token()
    csrf_token = new_opaque_token()
    now = datetime.now(timezone.utc)
    db.add(
        AuthSession(
            id=str(uuid4()),
            user_id=user_id,
            token_hash=token_digest(session_token),
            csrf_token_hash=token_digest(csrf_token),
            second_factor_verified=second_factor_verified,
            created_at=now,
            last_activity_at=now,
        )
    )
    db.commit()
    return session_token, csrf_token


def set_session_cookies(response, session_token: str, csrf_token: str) -> None:
    response.set_cookie(
        settings.session_cookie_name,
        session_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )


def get_current_session(request: Request, response: Response, db: Session = Depends(get_db)) -> AuthSession:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in required")
    auth_session = db.scalar(select(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    if auth_session is None or auth_session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in required")

    now = datetime.now(timezone.utc)
    created_at = auth_session.created_at.replace(tzinfo=timezone.utc) if auth_session.created_at.tzinfo is None else auth_session.created_at
    last_activity_at = auth_session.last_activity_at.replace(tzinfo=timezone.utc) if auth_session.last_activity_at.tzinfo is None else auth_session.last_activity_at
    expiry_reason = None
    if now - created_at >= timedelta(hours=8):
        expiry_reason = "maximum_duration"
    elif now - last_activity_at >= timedelta(minutes=30):
        expiry_reason = "inactivity"
    if expiry_reason:
        auth_session.revoked_at = now
        db.commit()
        response.delete_cookie(settings.session_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        response.delete_cookie(settings.csrf_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "session_expired", "reason": expiry_reason},
        )

    auth_session.last_activity_at = now
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return auth_session


def get_current_user(
    request: Request,
    auth_session: AuthSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> User:
    user = db.get(User, auth_session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in required")
    setup_required = user.totp_reenrollment_required or (user.role == "admin" and not user.totp_enabled)
    setup_routes = {"/auth/me", "/auth/totp/setup", "/auth/totp/confirm"}
    if setup_required and request.url.path not in setup_routes:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Two-step setup is required")
    if user.role == "admin" and user.totp_enabled and not auth_session.second_factor_verified:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in again with two-step verification")
    return user


def require_csrf(
    request: Request,
    auth_session: AuthSession = Depends(get_current_session),
) -> None:
    origin = request.headers.get("Origin")
    allowed_origins = {
        settings.frontend_origin.rstrip("/"),
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    }
    if origin and origin.rstrip("/") not in allowed_origins:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token is missing or invalid")
    cookie_token = request.cookies.get(settings.csrf_cookie_name, "")
    header_token = request.headers.get("X-CSRF-Token", "")
    if not cookie_token or not header_token or not secrets.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token is missing or invalid")
    if not secrets.compare_digest(token_digest(cookie_token), auth_session.csrf_token_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token is missing or invalid")