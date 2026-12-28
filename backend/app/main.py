from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pyotp
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_security_event
from app.config import settings
from app.auth import get_current_session, get_current_user, issue_session, require_csrf, set_session_cookies
from app.database import get_db
from app.email_detection import analyze_email, analyze_sender_details, analyze_url_or_domain
from app.knowledge_base.api import router as knowledge_base_router
from app.knowledge_base.factory import create_knowledge_base_provider
from app.learning_centre.api import router as learning_centre_router
from app.learning_centre.admin_api import router as learning_centre_admin_router
from app.quizzes.api import router as quizzes_router
from app.quizzes.admin_api import router as quizzes_admin_router
from app.detection_history import (
    bounded_address_preview,
    bounded_sender_preview,
    bounded_subject_preview,
    rule_result_metadata,
)
from app.history.api import router as history_router
from app.dashboard.api import router as dashboard_router
from app.feedback.api import router as feedback_router
from app.dashboard.suggestions import lesson_links_for_result
from app.models import AuthSession, BackupCode, EmailDetectionResult, LoginAttempt, LoginThrottle, PendingAuthChallenge, User
from app.rate_limit import allow_auth_request
from app.schemas import (
    AdminTotpResetRequest,
    AuthStateResponse,
    COMMON_PASSWORDS,
    DisableTotpRequest,
    EmailCheckRequest,
    EmailCheckResponse,
    EmailDetectionHistoryResponse,
    LoginRequest,
    PasswordChangeRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegistrationRequest,
    ResetPasswordRequest,
    SenderCheckRequest,
    TotpCodeRequest,
    URLDomainSenderCheckRequest,
    UserResponse,
)
from app.security import (
    decrypt_totp_secret,
    backup_code_digest,
    encrypt_totp_secret,
    generate_backup_codes,
    hash_password,
    login_throttle_digest,
    make_totp_qr_data_url,
    matching_totp_step,
    new_opaque_token,
    safe_return_path,
    token_digest,
    verify_password,
)


def create_app() -> FastAPI:
    application = FastAPI(title="ICT301 Authentication API")
    application.state.knowledge_base_provider = create_knowledge_base_provider(settings)
    application.include_router(knowledge_base_router)
    application.include_router(learning_centre_router)
    application.include_router(learning_centre_admin_router)
    application.include_router(quizzes_router)
    application.include_router(quizzes_admin_router)
    application.include_router(history_router)
    application.include_router(dashboard_router)
    application.include_router(feedback_router)

    @application.exception_handler(RequestValidationError)
    def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        if request.url.path == "/auth/register":
            db_generator = request.app.dependency_overrides.get(get_db, get_db)()
            try:
                db = next(db_generator)
                record_security_event(db, "registration_failed", "failure", request=request, reason="invalid_input")
                db.commit()
            finally:
                db_generator.close()
        errors = [{key: error[key] for key in ("type", "loc", "msg") if key in error} for error in exc.errors()]
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": errors})

    @application.middleware("http")
    async def limit_authentication_requests(request: Request, call_next):
        if request.url.path.startswith("/auth/") and request.method != "OPTIONS":
            if not await run_in_threadpool(allow_auth_request, request):
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Try again later."},
                    headers={"Retry-After": "60"},
                )
        return await call_next(request)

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

    @application.post(
        "/detection/email-check",
        response_model=EmailCheckResponse,
        dependencies=[Depends(require_csrf)],
    )
    def check_email(
        payload: EmailCheckRequest,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        analysis = analyze_email(payload.email_text)
        metadata = rule_result_metadata(analysis)
        result = EmailDetectionResult(
            user_id=user.id,
            created_at=datetime.now(timezone.utc),
            input_type="email",
            score=analysis.score,
            risk_level=analysis.risk_level,
            warning_signs=[finding.warning_sign for finding in analysis.findings],
            result_source="rules",
            subject_preview=bounded_subject_preview(payload.email_text),
            sender_preview=bounded_sender_preview(payload.email_text),
            address_preview=None,
            findings=metadata["findings"],
            advice=metadata["advice"],
            sources=metadata["sources"],
            ai_completed=False,
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return {
            "id": result.id,
            "created_at": result.created_at,
            "score": result.score,
            "risk_level": result.risk_level,
            "findings": [
                {"warning_sign": finding.warning_sign, "explanation": finding.explanation}
                for finding in analysis.findings
            ],
            "result_source": result.result_source,
            "lesson_links": lesson_links_for_result(
                db,
                user.id,
                [finding.warning_sign for finding in analysis.findings],
            ),
        }

    @application.post(
        "/detection/url-domain-sender-check",
        response_model=EmailCheckResponse,
        dependencies=[Depends(require_csrf)],
    )
    def check_url_domain_sender(
        payload: URLDomainSenderCheckRequest,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if isinstance(payload, SenderCheckRequest):
            analysis = analyze_sender_details(
                payload.sender_address,
                payload.display_name,
                payload.reply_to,
            )
        else:
            analysis = analyze_url_or_domain(payload.value, payload.input_type)

        metadata = rule_result_metadata(analysis)
        result = EmailDetectionResult(
            user_id=user.id,
            created_at=datetime.now(timezone.utc),
            input_type=payload.input_type,
            score=analysis.score,
            risk_level=analysis.risk_level,
            warning_signs=[finding.warning_sign for finding in analysis.findings],
            result_source="rules",
            subject_preview=None,
            sender_preview=payload.sender_address if isinstance(payload, SenderCheckRequest) else None,
            address_preview=bounded_address_preview(
                payload.sender_address if isinstance(payload, SenderCheckRequest) else payload.value,
                payload.input_type,
            ),
            findings=metadata["findings"],
            advice=metadata["advice"],
            sources=metadata["sources"],
            ai_completed=False,
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return {
            "id": result.id,
            "created_at": result.created_at,
            "score": result.score,
            "risk_level": result.risk_level,
            "findings": [
                {"warning_sign": finding.warning_sign, "explanation": finding.explanation}
                for finding in analysis.findings
            ],
            "result_source": result.result_source,
            "lesson_links": lesson_links_for_result(
                db,
                user.id,
                [finding.warning_sign for finding in analysis.findings],
            ),
        }

    @application.get("/detection/email-checks", response_model=EmailDetectionHistoryResponse)
    def get_email_check_history(
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, list[dict[str, object]]]:
        records = db.execute(
            select(
                EmailDetectionResult.id,
                EmailDetectionResult.created_at,
                EmailDetectionResult.score,
                EmailDetectionResult.risk_level,
                EmailDetectionResult.warning_signs,
                EmailDetectionResult.result_source,
            )
            .where(EmailDetectionResult.user_id == user.id)
            .order_by(EmailDetectionResult.created_at.desc(), EmailDetectionResult.id.desc())
        ).all()
        return {
            "items": [
                {
                    "id": record.id,
                    "created_at": record.created_at,
                    "score": record.score,
                    "risk_level": record.risk_level,
                    "warning_signs": record.warning_signs,
                    "result_source": record.result_source,
                }
                for record in records
            ]
        }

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
            "totp_reenrollment_required": user.totp_reenrollment_required,
            "backup_codes_remaining": remaining,
        }

    @application.post("/auth/logout", dependencies=[Depends(require_csrf)])
    def logout(
        request: Request,
        response: Response,
        auth_session=Depends(get_current_session),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        auth_session.revoked_at = datetime.now(timezone.utc)
        record_security_event(db, "sign_out", "success", request=request, user_id=auth_session.user_id)
        db.commit()
        response.delete_cookie(settings.session_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        response.delete_cookie(settings.csrf_cookie_name, path="/", samesite="strict", secure=settings.cookie_secure)
        return {"status": "signed_out"}

    @application.post(
        "/auth/register",
        response_model=UserResponse,
        status_code=status.HTTP_201_CREATED,
    )
    def register(payload: RegistrationRequest, request: Request, db: Session = Depends(get_db)) -> User:
        email = str(payload.email).strip().lower()
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            record_security_event(db, "registration_failed", "failure", request=request, user_id=existing.id, reason="duplicate_account")
            db.commit()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

        user = User(name=payload.name, email=email, password_hash=hash_password(payload.password))
        db.add(user)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            record_security_event(db, "registration_failed", "failure", request=request, reason="duplicate_account")
            db.commit()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists") from None
        record_security_event(db, "registration_succeeded", "success", request=request, user_id=user.id)
        db.commit()
        db.refresh(user)
        return user

    @application.post("/auth/login")
    def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)) -> dict[str, object]:
        email = str(payload.email).strip().lower()
        if not settings.totp_encryption_key:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Sign-in is temporarily unavailable.")
        key = login_throttle_digest(email)
        legacy_key = token_digest(email)
        dialect = db.get_bind().dialect.name
        if dialect == "postgresql":
            insert_throttle = postgres_insert(LoginThrottle)
        elif dialect == "sqlite":
            insert_throttle = sqlite_insert(LoginThrottle)
        else:
            raise RuntimeError(f"Unsupported database for login throttling: {dialect}")
        db.execute(
            insert_throttle.values(account_key=key)
            .on_conflict_do_nothing(index_elements=["account_key"])
        )
        throttle = db.scalar(select(LoginThrottle).where(LoginThrottle.account_key == key).with_for_update())
        if throttle is None:
            raise RuntimeError("Could not establish login throttle")
        legacy = db.scalar(select(LoginThrottle).where(LoginThrottle.account_key == legacy_key).with_for_update())
        db.execute(update(LoginAttempt).where(LoginAttempt.account_key == legacy_key).values(account_key=key))
        if legacy is not None:
            if legacy.locked_until is not None and (
                throttle.locked_until is None
                or legacy.locked_until.replace(tzinfo=timezone.utc) > throttle.locked_until.replace(tzinfo=timezone.utc)
            ):
                throttle.locked_until = legacy.locked_until
            db.delete(legacy)
        now = datetime.now(timezone.utc)
        locked_until = throttle.locked_until
        if locked_until is not None and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        user = db.scalar(select(User).where(User.email == email).with_for_update())
        if locked_until is not None and now < locked_until:
            record_security_event(db, "sign_in_locked", "blocked", request=request, user_id=user.id if user else None, reason="account_paused")
            db.commit()
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts. Try again later.")
        if locked_until is not None:
            db.execute(delete(LoginAttempt).where(LoginAttempt.account_key == key))
            throttle.locked_until = None
        if user is None or not verify_password(payload.password, user.password_hash):
            now = datetime.now(timezone.utc)
            db.add(LoginAttempt(account_key=key, is_second_factor=False, created_at=now))
            db.flush()
            failures = db.scalar(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.account_key == key,
                    LoginAttempt.is_second_factor.is_(False),
                    LoginAttempt.created_at >= now - timedelta(minutes=15),
                )
            )
            record_security_event(db, "sign_in_failed", "failure", request=request, user_id=user.id if user else None, reason="invalid_credentials")
            if failures >= 5:
                throttle.locked_until = now + timedelta(minutes=15)
                record_security_event(db, "sign_in_lockout", "blocked", request=request, user_id=user.id if user else None, reason="failure_limit")
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email or password is incorrect",
            )
        if not user.is_active:
            record_security_event(db, "sign_in_failed", "failure", request=request, user_id=user.id, reason="inactive_account")
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email or password is incorrect",
            )

        db.execute(delete(LoginAttempt).where(LoginAttempt.account_key == key, LoginAttempt.is_second_factor.is_(False)))
        throttle.locked_until = None
        record_security_event(db, "sign_in_challenge" if user.totp_enabled else "sign_in_succeeded",
                              "pending" if user.totp_enabled else "success", request=request, user_id=user.id)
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
        user.last_sign_in_at = datetime.now(timezone.utc)
        db.commit()
        if user.role == "admin" or user.totp_reenrollment_required:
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
        request: Request,
        response: Response,
        auth_session: AuthSession = Depends(get_current_session),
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
            record_security_event(db, "totp_enrollment_failed", "failure", request=request, user_id=user.id, reason="invalid_code")
            db.commit()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The authenticator code is incorrect")

        user.totp_secret_encrypted = user.pending_totp_secret_encrypted
        user.pending_totp_secret_encrypted = None
        user.totp_enabled = True
        user.totp_reenrollment_required = False
        user.last_totp_step = step
        auth_session.second_factor_verified = True
        backup_codes = generate_backup_codes()
        db.add_all(BackupCode(user_id=user.id, code_hash=backup_code_digest(code)) for code in backup_codes)
        record_security_event(db, "totp_enabled", "success", request=request, user_id=user.id)
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"status": "enabled", "backup_codes": backup_codes}

    @application.post("/auth/totp/admin-reset", dependencies=[Depends(require_csrf)])
    def admin_reset_totp(
        payload: AdminTotpResetRequest,
        request: Request,
        actor: User = Depends(get_current_user),
        auth_session: AuthSession = Depends(get_current_session),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        if actor.role != "admin" or not actor.totp_enabled or not auth_session.second_factor_verified:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="An enrolled administrator is required")
        target = db.scalar(select(User).where(User.email == str(payload.email).strip().lower()).with_for_update())
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
        if target.id == actor.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot reset their own verification")

        now = datetime.now(timezone.utc)
        target.totp_enabled = False
        target.totp_reenrollment_required = True
        target.totp_secret_encrypted = None
        target.pending_totp_secret_encrypted = None
        target.last_totp_step = None
        target.failed_totp_attempts = 0
        db.execute(delete(BackupCode).where(BackupCode.user_id == target.id))
        db.execute(
            update(PendingAuthChallenge)
            .where(PendingAuthChallenge.user_id == target.id, PendingAuthChallenge.consumed_at.is_(None))
            .values(consumed_at=now)
        )
        db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == target.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        record_security_event(db, "totp_admin_reset", "success", request=request, user_id=actor.id, target_user_id=target.id)
        db.commit()
        return {"status": "reset"}

    @application.post("/auth/totp/backup-codes/regenerate", dependencies=[Depends(require_csrf)])
    def regenerate_backup_codes(
        request: Request,
        response: Response,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if not user.totp_enabled:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Enable two-step verification first")
        backup_codes = generate_backup_codes()
        db.execute(delete(BackupCode).where(BackupCode.user_id == user.id))
        db.add_all(BackupCode(user_id=user.id, code_hash=backup_code_digest(code)) for code in backup_codes)
        record_security_event(db, "backup_codes_regenerated", "success", request=request, user_id=user.id)
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"backup_codes": backup_codes}

    @application.post("/auth/totp/disable", dependencies=[Depends(require_csrf)])
    def disable_totp(
        payload: DisableTotpRequest,
        request: Request,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, str]:
        if user.role == "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrators cannot disable two-step verification")
        if not user.totp_enabled or not user.totp_secret_encrypted:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Two-step verification is not enabled")
        if not verify_password(payload.password, user.password_hash):
            record_security_event(db, "totp_disable_failed", "failure", request=request, user_id=user.id, reason="invalid_credentials")
            db.commit()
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
            record_security_event(db, "totp_disable_failed", "failure", request=request, user_id=user.id, reason="invalid_credentials")
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password or authenticator code is incorrect")

        user.totp_enabled = False
        user.totp_secret_encrypted = None
        user.pending_totp_secret_encrypted = None
        user.last_totp_step = None
        db.execute(delete(BackupCode).where(BackupCode.user_id == user.id))
        record_security_event(db, "totp_disabled", "success", request=request, user_id=user.id)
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
        challenge = db.scalar(select(PendingAuthChallenge).where(PendingAuthChallenge.token_hash == token_digest(challenge_token)))
        if challenge is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")
        email = db.scalar(select(User.email).where(User.id == challenge.user_id))
        if email is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")
        if not settings.totp_encryption_key:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Two-step verification is not configured")
        account_key = login_throttle_digest(email.strip().lower())
        throttle = db.scalar(select(LoginThrottle).where(LoginThrottle.account_key == account_key).with_for_update())
        if throttle is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")
        user = db.scalar(select(User).where(User.id == challenge.user_id).with_for_update())
        challenge = db.scalar(
            select(PendingAuthChallenge)
            .where(PendingAuthChallenge.id == challenge.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        now = datetime.now(timezone.utc)
        if user is None or user.email != email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")
        locked_until = throttle.locked_until
        if locked_until is not None and locked_until.replace(tzinfo=timezone.utc) > now:
            record_security_event(db, "sign_in_locked", "blocked", request=request, user_id=user.id, reason="account_paused")
            db.commit()
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts. Try again later.")
        if locked_until is not None:
            db.execute(delete(LoginAttempt).where(LoginAttempt.account_key == account_key))
            throttle.locked_until = None
        if challenge is None or challenge.consumed_at is not None or challenge.expires_at.replace(tzinfo=timezone.utc) <= now:
            if challenge is not None and challenge.consumed_at is None:
                challenge.consumed_at = now
                record_security_event(db, "totp_challenge_expired", "failure", request=request, user_id=challenge.user_id, reason="expired")
                db.commit()
            response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign-in challenge is missing or expired")

        if not user.is_active or not user.totp_enabled or not user.totp_secret_encrypted:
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
            db.add(LoginAttempt(account_key=account_key, is_second_factor=True, created_at=now))
            db.flush()
            failures = db.scalar(
                select(func.count(LoginAttempt.id)).where(
                    LoginAttempt.account_key == account_key,
                    LoginAttempt.is_second_factor.is_(True),
                    LoginAttempt.created_at >= now - timedelta(minutes=15),
                )
            )
            record_security_event(db, "totp_verification_failed", "failure", request=request, user_id=user.id, reason="invalid_code")
            if failures >= 5:
                throttle.locked_until = now + timedelta(minutes=15)
                record_security_event(db, "sign_in_lockout", "blocked", request=request, user_id=user.id, reason="second_factor_failure_limit")
            if challenge.failed_attempts >= 5:
                challenge.consumed_at = now
                response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
            db.commit()
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Verification code is incorrect")

        db.execute(delete(LoginAttempt).where(LoginAttempt.account_key == account_key, LoginAttempt.is_second_factor.is_(True)))
        if accepted_step is not None:
            user.last_totp_step = accepted_step
        if payload.method == "backup":
            record_security_event(db, "backup_code_used", "success", request=request, user_id=user.id)
        challenge.consumed_at = now
        user.last_sign_in_at = now
        record_security_event(db, "sign_in_succeeded", "success", request=request, user_id=user.id)
        session_token, csrf_token = issue_session(db, user.id, second_factor_verified=True)
        set_session_cookies(response, session_token, csrf_token)
        response.delete_cookie("ict301_challenge", path="/auth", samesite="strict", secure=settings.cookie_secure)
        return {"status": "authenticated", "return_to": challenge.return_to}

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