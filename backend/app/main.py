from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pyotp
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
<<<<<<< HEAD
from sqlalchemy import delete, func, select, update
=======
from sqlalchemy import delete, func, select
>>>>>>> 694c9f62445c56fbbb88e5042edc4dc6870c7fe5
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.auth import get_current_session, get_current_user, issue_session, require_csrf, set_session_cookies
from app.database import get_db
from app.models import AuthSession, BackupCode, PendingAuthChallenge, User
<<<<<<< HEAD
from app.schemas import (
    AuthStateResponse,
    COMMON_PASSWORDS,
    DisableTotpRequest,
    LoginRequest,
    PasswordChangeRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegistrationRequest,
    ResetPasswordRequest,
    TotpCodeRequest,
    UserResponse,
)
=======
from app.schemas import AuthStateResponse, DisableTotpRequest, LoginRequest, RegistrationRequest, TotpCodeRequest, UserResponse
>>>>>>> 694c9f62445c56fbbb88e5042edc4dc6870c7fe5
from app.security import (
    decrypt_totp_secret,
    backup_code_digest,
    encrypt_totp_secret,
    generate_backup_codes,
    hash_password,
    make_totp_qr_data_url,
    matching_totp_step,
    new_opaque_token,
    safe_return_path,
    token_digest,
    verify_password,
)


def create_app() -> FastAPI:
    application = FastAPI(title="ICT301 Authentication API")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            settings.frontend_origin,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/auth/me", response_model=AuthStateResponse)
    def current_user(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
        remaining = db.scalar(
            select(func.count(BackupCode.id)).where(BackupCode.user_id == user.id, BackupCode.used_at.is_(None))
        ) or 0
        return {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "totp_enabled": user.totp_enabled,
            "backup_codes_remaining": remaining,
        }

    @application.post("/auth/logout", dependencies=[Depends(require_csrf)])
    def logout(
        response: Response,
        auth_session=Depends(get_current_session),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        auth_session.revoked_at = datetime.now(timezone.utc)
        db.commit()
        response.delete_cookie(settings.session_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        response.delete_cookie(settings.csrf_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        return {"status": "signed_out"}

    @application.post(
        "/auth/register",
        response_model=UserResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def register(payload: RegistrationRequest, db: Session = Depends(get_db)) -> User:
        email = str(payload.email).strip().lower()
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

        user = User(email=email, password_hash=hash_password(payload.password))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists") from None
        db.refresh(user)
        return user

    @application.post("/auth/login")
    def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict[str, object]:
        email = str(payload.email).strip().lower()
        user = db.scalar(select(User).where(User.email == email))
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email or password is incorrect",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is deactivated. Contact an administrator.",
            )

        return_to = safe_return_path(payload.return_to)
        if user.totp_enabled:
            challenge_token = new_opaque_token()
            challenge = PendingAuthChallenge(
                id=str(uuid4()),
                user_id=user.id,
                token_hash=token_digest(challenge_token),
                return_to=return_to,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            )
            db.add(challenge)
            db.commit()
            response.set_cookie(
                "ict301_challenge",
                challenge_token,
                max_age=300,
                httponly=True,
                secure=settings.cookie_secure,
                samesite="strict",
                path="/auth",
            )
            return {"status": "requires_totp", "return_to": return_to}

        session_token, csrf_token = issue_session(db, user.id)
        set_session_cookies(response, session_token, csrf_token)
<<<<<<< HEAD
        user.last_sign_in_at = datetime.now(timezone.utc)
        db.commit()
=======
>>>>>>> 694c9f62445c56fbbb88e5042edc4dc6870c7fe5
        if user.role == "admin":
            return {"status": "requires_totp_setup", "return_to": "/settings/security"}
        return {"status": "authenticated", "return_to": return_to}

    @application.post("/auth/totp/setup", dependencies=[Depends(require_csrf)])
    def start_totp_setup(
        response: Response,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        if user.totp_enabled:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Two-step verification is already enabled")
        try:
            secret = pyotp.random_base32()
            encrypted_secret = encrypt_totp_secret(secret)
        except (RuntimeError, ValueError):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Two-step setup is not configured") from None

        user.pending_totp_secret_encrypted = encrypted_secret
        db.commit()
        uri = pyotp.TOTP(secret, digits=6, interval=30).provisioning_uri(name=user.email, issuer_name="ICT301")
        response.headers["Cache-Control"] = "no-store"
        return {"secret": secret, "qr_code_data_url": make_totp_qr_data_url(uri)}

    @application.post("/auth/totp/confirm", dependencies=[Depends(require_csrf)])
    def confirm_totp_setup(
        payload: TotpCodeRequest,
        response: Response,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if user.totp_enabled or not user.pending_totp_secret_encrypted:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No pending two-step setup")
        try:
            secret = decrypt_totp_secret(user.pending_totp_secret_encrypted)
        except (RuntimeError, ValueError):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Two-step setup is not configured") from None

        step = matching_totp_step(secret, payload.code, now=datetime.now(timezone.utc).timestamp())
        if step is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The authenticator code is incorrect")

        user.totp_secret_encrypted = user.pending_totp_secret_encrypted
        user.pending_totp_secret_encrypted = None
        user.totp_enabled = True
        user.last_totp_step = step
        backup_codes = generate_backup_codes()
        db.add_all(BackupCode(user_id=user.id, code_hash=backup_code_digest(code)) for code in backup_codes)
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"status": "enabled", "backup_codes": backup_codes}

    @application.post("/auth/totp/backup-codes/regenerate", dependencies=[Depends(require_csrf)])
    def regenerate_backup_codes(
        response: Response,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if not user.totp_enabled:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Enable two-step verification first")
        backup_codes = generate_backup_codes()
        db.execute(delete(BackupCode).where(BackupCode.user_id == user.id))
        db.add_all(BackupCode(user_id=user.id, code_hash=backup_code_digest(code)) for code in backup_codes)
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"backup_codes": backup_codes}

    @application.post("/auth/totp/disable", dependencies=[Depends(require_csrf)])
    def disable_totp(
        payload: DisableTotpRequest,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        if user.role == "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot disable two-step verification")
        if not user.totp_enabled or not user.totp_secret_encrypted:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Two-step verification is not enabled")
        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password or authenticator code is incorrect")
        try:
            secret = decrypt_totp_secret(user.totp_secret_encrypted)
        except (RuntimeError, ValueError):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Two-step verification is not configured") from None
        step = matching_totp_step(
            secret,
            payload.code,
            now=datetime.now(timezone.utc).timestamp(),
            last_used_step=user.last_totp_step,
        )
        if step is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password or authenticator code is incorrect")

        user.totp_enabled = False
        user.totp_secret_encrypted = None
        user.pending_totp_secret_encrypted = None
        user.last_totp_step = None
        db.execute(delete(BackupCode).where(BackupCode.user_id == user.id))
        db.commit()
        return {"status": "disabled"}

    @application.post("/auth/totp/verify")
    def verify_totp(
        payload: TotpCodeRequest,
        request: Request,
        response: Response,
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        origin = request.headers.get("Origin")
        if origin and origin.rstrip("/") != settings.frontend_origin.rstrip("/"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Request origin is not allowed")

        challenge_token = request.cookies.get("ict301_challenge")
        if not challenge_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")
        challenge = db.scalar(
            select(PendingAuthChallenge)
            .where(PendingAuthChallenge.token_hash == token_digest(challenge_token))
            .with_for_update()
        )
        now = datetime.now(timezone.utc)
        if challenge is None or challenge.consumed_at is not None or challenge.expires_at.replace(tzinfo=timezone.utc) <= now:
            if challenge is not None and challenge.consumed_at is None:
                challenge.consumed_at = now
                db.commit()
            response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")

        user = db.get(User, challenge.user_id)
        if user is None or not user.is_active or not user.totp_enabled or not user.totp_secret_encrypted:
            challenge.consumed_at = now
            db.commit()
            response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Verification code is incorrect")

        accepted_step = None
        if payload.method == "authenticator":
            try:
                secret = decrypt_totp_secret(user.totp_secret_encrypted)
            except (RuntimeError, ValueError):
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Two-step verification is not configured") from None
            accepted_step = matching_totp_step(
                secret,
                payload.code,
                now=now.timestamp(),
                last_used_step=user.last_totp_step,
            )
            accepted = accepted_step is not None
        else:
            backup = db.scalar(
                select(BackupCode)
                .where(
                    BackupCode.user_id == user.id,
                    BackupCode.code_hash == backup_code_digest(payload.code),
                    BackupCode.used_at.is_(None),
                )
                .with_for_update()
            )
            accepted = backup is not None
            if backup is not None:
                backup.used_at = now

        if not accepted:
            challenge.failed_attempts += 1
            if challenge.failed_attempts >= 5:
                challenge.consumed_at = now
                response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Verification code is incorrect")

        if accepted_step is not None:
            user.last_totp_step = accepted_step
        challenge.consumed_at = now
<<<<<<< HEAD
        user.last_sign_in_at = now
=======
>>>>>>> 694c9f62445c56fbbb88e5042edc4dc6870c7fe5
        session_token, csrf_token = issue_session(db, user.id)
        set_session_cookies(response, session_token, csrf_token)
        response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
        return {"status": "authenticated", "return_to": challenge.return_to}

<<<<<<< HEAD
    @application.get("/users/me/profile", response_model=ProfileResponse)
    def get_my_profile(user: User = Depends(get_current_user)) -> User:
        return user

    @application.patch("/users/me/profile", response_model=ProfileResponse, dependencies=[Depends(require_csrf)])
    def patch_my_profile(
        payload: ProfileUpdateRequest,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if payload.email is not None:
            email = str(payload.email).strip().lower()
            existing = db.scalar(select(User).where(User.email == email, User.id != user.id))
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email address is already in use")
            user.email = email
        if payload.name is not None:
            user.name = payload.name.strip()
        db.commit()
        db.refresh(user)
        return user

    @application.get("/users/{user_id}/profile", response_model=ProfileResponse)
    def get_profile_by_id(user_id: int, user: User = Depends(get_current_user)) -> User:
        if user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only access your own profile")
        return user

    @application.patch("/users/{user_id}/profile", response_model=ProfileResponse, dependencies=[Depends(require_csrf)])
    def patch_profile_by_id(
        user_id: int,
        payload: ProfileUpdateRequest,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only change your own profile")
        if payload.email is not None:
            email = str(payload.email).strip().lower()
            existing = db.scalar(select(User).where(User.email == email, User.id != user.id))
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email address is already in use")
            user.email = email
        if payload.name is not None:
            user.name = payload.name.strip()
        db.commit()
        db.refresh(user)
        return user

    @application.post("/users/me/password", dependencies=[Depends(require_csrf)])
    def change_password(
        payload: PasswordChangeRequest,
        current_session: AuthSession = Depends(get_current_session),
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        if not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")

        if payload.new_password.strip().lower() == str(user.email).strip().lower():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must not match your email address")
        if payload.new_password.strip().lower() in COMMON_PASSWORDS:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password is too commonly used")

        user.password_hash = hash_password(payload.new_password)
        now = datetime.now(timezone.utc)
        db.execute(
            update(AuthSession)
            .where(
                AuthSession.user_id == user.id,
                AuthSession.id != current_session.id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        db.commit()
        return {"status": "Password changed. Other sessions were signed out."}

    @application.post("/auth/reset-password")
    def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> dict[str, str]:
        email = str(payload.email).strip().lower()
        user = db.scalar(select(User).where(User.email == email))

        if user is None or not user.is_active or not user.totp_enabled or not user.totp_secret_encrypted:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password reset is unavailable for this account")

        try:
            secret = decrypt_totp_secret(user.totp_secret_encrypted)
        except (RuntimeError, ValueError):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Password reset is temporarily unavailable") from None

        accepted_step = matching_totp_step(
            secret,
            payload.code,
            now=datetime.now(timezone.utc).timestamp(),
            last_used_step=user.last_totp_step,
        )
        if accepted_step is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authenticator code is incorrect")

        if payload.new_password.strip().lower() == email:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must not match your email address")
        if verify_password(payload.new_password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must differ from the current password")

        user.password_hash = hash_password(payload.new_password)
        user.last_totp_step = accepted_step
        now = datetime.now(timezone.utc)
        db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        db.commit()
        return {"status": "Password reset. Sign in with your new password."}

    return application


app = create_app()