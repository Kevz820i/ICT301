from datetime import datetime, timezone
from hashlib import sha256
from typing import Literal
from uuid import uuid4

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.audit import record_security_event
from app.auth import get_current_session, get_current_user, require_csrf
from app.database import get_db
from app.knowledge_base.documents import (
    MAX_DOCUMENT_SIZE_BYTES,
    DocumentValidationError,
    validate_document,
)
from app.knowledge_base.providers import KnowledgeBaseProvider, KnowledgeBaseProviderError
from app.models import KnowledgeDocument, SecurityAuditLog, User


router = APIRouter(prefix="/admin/knowledge-base", tags=["knowledge-base"])


class KnowledgeDocumentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    doc_id: str
    title: str
    publisher: str
    uploaded_by: str | None
    file_size_bytes: int
    sync_status: Literal["WAITING", "PROCESSING", "READY", "FAILED"]
    uploaded_at: datetime
    failure_detail: str | None


class KnowledgeDocumentListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[KnowledgeDocumentResponse]


class RemoveKnowledgeDocumentRequest(BaseModel):
    confirmed: bool = False


class KnowledgeBaseRetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2_000)
    limit: int = Field(default=4, ge=1, le=100)


class KnowledgeBaseRetrievalResponse(BaseModel):
    passages: list[str]


class KnowledgeDocumentRemovalResponse(BaseModel):
    status: Literal["removed", "cancelled"]


_ACTION_EVENT_TYPES = {
    "upload": "knowledge_document_upload",
    "list": "knowledge_library_list",
    "sync": "knowledge_document_sync",
    "retry": "knowledge_document_retry",
    "status_refresh": "knowledge_document_status_refresh",
    "remove": "knowledge_document_remove",
    "retrieve": "knowledge_guidance_retrieval",
}


def _request_action(request: Request) -> str:
    path = request.url.path.rstrip("/")
    if path.endswith("/documents") and request.method == "POST":
        return "upload"
    if path.endswith("/sync"):
        return "sync"
    if path.endswith("/retry"):
        return "retry"
    if path.endswith("/refresh"):
        return "status_refresh"
    if path.endswith("/remove"):
        return "remove"
    if path.endswith("/retrieve"):
        return "retrieve"
    return "list"


def _record_access_refusal(
    db: Session,
    request: Request,
    *,
    action: str,
    user_id: int | None,
    reason: str,
) -> None:
    record_security_event(
        db,
        _ACTION_EVENT_TYPES[action],
        "blocked",
        request=request,
        user_id=user_id,
        reason=reason,
        details={"action": action, "outcome": "blocked", "reason": reason},
    )
    db.commit()


def require_knowledge_base_admin(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> User:
    action = _request_action(request)
    try:
        auth_session = get_current_session(request, response, db)
    except HTTPException:
        _record_access_refusal(
            db, request, action=action, user_id=None, reason="authentication_required"
        )
        raise

    if request.method != "GET":
        try:
            require_csrf(request, auth_session)
        except HTTPException:
            _record_access_refusal(
                db,
                request,
                action=action,
                user_id=auth_session.user_id,
                reason="csrf_invalid",
            )
            raise

    try:
        user = get_current_user(request, auth_session, db)
    except HTTPException:
        _record_access_refusal(
            db,
            request,
            action=action,
            user_id=auth_session.user_id,
            reason="authorization_required",
        )
        raise

    if user.role != "admin":
        _record_access_refusal(
            db, request, action=action, user_id=user.id, reason="administrator_required"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An administrator is required to use the knowledge library.",
        )
    return user


def get_knowledge_base_provider(request: Request) -> KnowledgeBaseProvider:
    provider = getattr(request.app.state, "knowledge_base_provider", None)
    if provider is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The knowledge-base provider is unavailable.",
        )
    return provider


def _document_response(document: KnowledgeDocument, uploader: User | None) -> dict[str, object]:
    uploaded_at = document.uploaded_at
    if uploaded_at.tzinfo is None:
        uploaded_at = uploaded_at.replace(tzinfo=timezone.utc)
    return {
        "doc_id": document.doc_id,
        "title": document.title,
        "publisher": document.publisher,
        "uploaded_by": (uploader.name or uploader.email) if uploader is not None else None,
        "file_size_bytes": document.file_size_bytes,
        "sync_status": document.sync_status,
        "uploaded_at": uploaded_at,
        "failure_detail": document.failure_detail,
    }


def _record_rejected_upload(
    db: Session,
    request: Request,
    user: User,
    *,
    reason: str,
) -> None:
    record_security_event(
        db,
        "knowledge_document_upload",
        "failure",
        request=request,
        user_id=user.id,
        reason=reason,
        details={"action": "upload", "outcome": "rejected", "reason": reason},
    )
    db.commit()


def _finish_upload_audit(
    db: Session,
    audit_event_id: int,
    *,
    outcome: str,
    reason: str | None = None,
) -> None:
    audit_event = db.get(SecurityAuditLog, audit_event_id)
    if audit_event is None:
        raise RuntimeError("Knowledge-base audit event is unavailable.")
    details = dict(audit_event.details or {})
    details["outcome"] = outcome
    if reason is not None:
        details["reason"] = reason
    audit_event.outcome = outcome
    audit_event.reason = reason
    audit_event.details = details
    db.commit()


def _remove_after_failed_upload(
    provider: KnowledgeBaseProvider,
    document_id: str,
    object_key: str,
) -> bool:
    try:
        provider.remove_document(document_id, object_key)
    except (KnowledgeBaseProviderError, OSError):
        return False
    return True


def _audit_document_action(
    db: Session,
    request: Request,
    user: User,
    *,
    action: str,
    outcome: str,
    reason: str | None = None,
    document: KnowledgeDocument | None = None,
    document_id: str | None = None,
) -> SecurityAuditLog:
    details: dict[str, str | int | None] = {
        "action": action,
        "outcome": outcome,
    }
    if document is not None:
        details.update(
            {
                "document_id": document.doc_id,
                "title": document.title,
                "publisher": document.publisher,
                "file_size_bytes": document.file_size_bytes,
                "status": document.sync_status,
            }
        )
    elif document_id is not None:
        details["document_id"] = document_id
    if reason is not None:
        details["reason"] = reason
    event = record_security_event(
        db,
        _ACTION_EVENT_TYPES[action],
        outcome,
        request=request,
        user_id=user.id,
        reason=reason,
        details=details,
    )
    db.commit()
    db.refresh(event)
    return event


def _finish_document_action_audit(
    db: Session,
    audit_event_id: int,
    *,
    outcome: str,
    status_value: str | None = None,
    reason: str | None = None,
) -> None:
    audit_event = db.get(SecurityAuditLog, audit_event_id)
    if audit_event is None:
        raise RuntimeError("Knowledge-base audit event is unavailable.")
    details = dict(audit_event.details or {})
    details["outcome"] = outcome
    if status_value is not None:
        details["status"] = status_value
    if reason is not None:
        details["reason"] = reason
    audit_event.outcome = outcome
    audit_event.reason = reason
    audit_event.details = details
    db.commit()


def _record_missing_document(
    db: Session,
    request: Request,
    user: User,
    *,
    action: str,
    document_id: str,
) -> None:
    _audit_document_action(
        db,
        request,
        user,
        action=action,
        outcome="failure",
        reason="document_not_found",
        document_id=document_id,
    )


def _safe_failure_detail(detail: str | None, fallback: str) -> str:
    normalized = " ".join(detail.split()) if isinstance(detail, str) else ""
    return (normalized or fallback)[:512]


@router.get("/documents", response_model=KnowledgeDocumentListResponse)
def list_knowledge_documents(
    _admin: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(KnowledgeDocument, User)
        .outerjoin(User, KnowledgeDocument.uploaded_by == User.id)
        .order_by(KnowledgeDocument.uploaded_at.desc(), KnowledgeDocument.doc_id)
    ).all()
    return {
        "items": [
            _document_response(document, uploader)
            for document, uploader in rows
        ]
    }


@router.post(
    "/documents",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_knowledge_document(
    request: Request,
    file: UploadFile | None = File(default=None),
    title: str = Form(default=""),
    publisher: str = Form(default=""),
    public_cybersecurity: str = Form(default=""),
    user: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, object]:
    content = file.file.read(MAX_DOCUMENT_SIZE_BYTES + 1) if file is not None else b""
    content_hash = sha256(content).hexdigest()
    existing_document_id = db.scalar(
        select(KnowledgeDocument.doc_id).where(KnowledgeDocument.content_sha256 == content_hash)
    )
    try:
        validated = validate_document(
            filename=(file.filename or "") if file is not None else "",
            content=content,
            title=title,
            publisher=publisher,
            public_cybersecurity=public_cybersecurity.strip().casefold() in {"true", "1", "yes", "on"},
            existing_hashes={content_hash} if existing_document_id is not None else (),
        )
    except DocumentValidationError as error:
        _record_rejected_upload(db, request, user, reason=error.code)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error

    document_id = str(uuid4())
    object_key = f"documents/{document_id}.{validated.document_format}"
    audit_event = record_security_event(
        db,
        "knowledge_document_upload",
        "pending",
        request=request,
        user_id=user.id,
        details={
            "action": "upload",
            "outcome": "pending",
            "document_id": document_id,
            "title": validated.title,
            "publisher": validated.publisher,
            "file_size_bytes": validated.file_size_bytes,
            "status": "WAITING",
        },
    )
    db.commit()
    db.refresh(audit_event)

    try:
        provider.store_document(object_key, validated.content)
    except (KnowledgeBaseProviderError, OSError) as error:
        _finish_upload_audit(db, audit_event.id, outcome="failure", reason="provider_error")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to store the public document.",
        ) from error

    document = KnowledgeDocument(
        doc_id=document_id,
        uploaded_by=user.id,
        title=validated.title,
        publisher=validated.publisher,
        s3_object_key=object_key,
        file_size_bytes=validated.file_size_bytes,
        content_sha256=validated.content_sha256,
        sync_status="WAITING",
    )
    db.add(document)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        cleanup_succeeded = _remove_after_failed_upload(provider, document_id, object_key)
        duplicate_exists = db.scalar(
            select(KnowledgeDocument.doc_id).where(
                KnowledgeDocument.content_sha256 == validated.content_sha256
            )
        )
        reason = (
            "storage_cleanup_failed"
            if not cleanup_succeeded
            else "duplicate_document"
            if duplicate_exists is not None
            else "metadata_save_failed"
        )
        _finish_upload_audit(db, audit_event.id, outcome="failure", reason=reason)
        if not cleanup_succeeded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Upload failed and stored content cleanup could not be confirmed.",
            ) from error
        if duplicate_exists is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This document has already been uploaded.",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to save the document metadata.",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        cleanup_succeeded = _remove_after_failed_upload(provider, document_id, object_key)
        reason = "metadata_save_failed" if cleanup_succeeded else "storage_cleanup_failed"
        _finish_upload_audit(db, audit_event.id, outcome="failure", reason=reason)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Unable to save the document metadata."
                if cleanup_succeeded
                else "Upload failed and stored content cleanup could not be confirmed."
            ),
        ) from error

    _finish_upload_audit(db, audit_event.id, outcome="success")
    return _document_response(document, user)


def _start_document_sync(
    request: Request,
    document_id: str,
    *,
    action: Literal["sync", "retry"],
    expected_status: Literal["WAITING", "FAILED"],
    user: User,
    db: Session,
    provider: KnowledgeBaseProvider,
) -> dict[str, object]:
    document = db.get(KnowledgeDocument, document_id)
    if document is None:
        _record_missing_document(db, request, user, action=action, document_id=document_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    if document.sync_status != expected_status:
        _audit_document_action(
            db,
            request,
            user,
            action=action,
            outcome="blocked",
            reason="invalid_document_status",
            document=document,
        )
        action_verb = {"sync": "synced", "retry": "retried"}[action]
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {expected_status.lower()} documents can be {action_verb}.",
        )

    audit_event = _audit_document_action(
        db,
        request,
        user,
        action=action,
        outcome="pending",
        document=document,
    )
    document.sync_status = "PROCESSING"
    document.failure_detail = None
    document.provider_job_id = None
    db.commit()

    try:
        job_id = provider.start_sync(document.doc_id, document.s3_object_key)
        if not isinstance(job_id, str) or not job_id:
            raise KnowledgeBaseProviderError("Knowledge-base provider returned no job identifier.")
    except (KnowledgeBaseProviderError, OSError, ValueError) as error:
        document.sync_status = "FAILED"
        document.failure_detail = "Unable to start knowledge-base synchronization."
        db.commit()
        _finish_document_action_audit(
            db,
            audit_event.id,
            outcome="failure",
            status_value=document.sync_status,
            reason="provider_error",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=document.failure_detail,
        ) from error

    document.provider_job_id = job_id
    db.commit()
    _finish_document_action_audit(
        db,
        audit_event.id,
        outcome="success",
        status_value=document.sync_status,
    )
    return _document_response(document, user)


@router.post("/documents/{document_id}/sync", response_model=KnowledgeDocumentResponse)
def sync_knowledge_document(
    document_id: str,
    request: Request,
    user: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, object]:
    return _start_document_sync(
        request,
        document_id,
        action="sync",
        expected_status="WAITING",
        user=user,
        db=db,
        provider=provider,
    )


@router.post("/documents/{document_id}/retry", response_model=KnowledgeDocumentResponse)
def retry_knowledge_document(
    document_id: str,
    request: Request,
    user: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, object]:
    return _start_document_sync(
        request,
        document_id,
        action="retry",
        expected_status="FAILED",
        user=user,
        db=db,
        provider=provider,
    )


@router.post("/documents/{document_id}/refresh", response_model=KnowledgeDocumentResponse)
def refresh_knowledge_document_status(
    document_id: str,
    request: Request,
    user: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, object]:
    document = db.get(KnowledgeDocument, document_id)
    if document is None:
        _record_missing_document(
            db, request, user, action="status_refresh", document_id=document_id
        )
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    if document.sync_status != "PROCESSING" or not document.provider_job_id:
        _audit_document_action(
            db,
            request,
            user,
            action="status_refresh",
            outcome="blocked",
            reason="document_not_processing",
            document=document,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only processing documents have a status to refresh.",
        )

    audit_event = _audit_document_action(
        db,
        request,
        user,
        action="status_refresh",
        outcome="pending",
        document=document,
    )
    try:
        provider_status = provider.get_sync_status(
            document.provider_job_id, document.s3_object_key
        )
    except (KnowledgeBaseProviderError, OSError, KeyError, ValueError) as error:
        _finish_document_action_audit(
            db,
            audit_event.id,
            outcome="failure",
            reason="provider_error",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to refresh knowledge-document status.",
        ) from error

    document.sync_status = provider_status.status
    document.failure_detail = (
        _safe_failure_detail(
            provider_status.failure_detail,
            "Knowledge-base synchronization failed.",
        )
        if provider_status.status == "FAILED"
        else None
    )
    db.commit()
    _finish_document_action_audit(
        db,
        audit_event.id,
        outcome="success",
        status_value=document.sync_status,
    )
    return _document_response(document, user)


@router.post(
    "/documents/{document_id}/remove",
    response_model=KnowledgeDocumentRemovalResponse,
)
def remove_knowledge_document(
    document_id: str,
    request: Request,
    payload: RemoveKnowledgeDocumentRequest = Body(default=RemoveKnowledgeDocumentRequest()),
    user: User = Depends(require_knowledge_base_admin),
    db: Session = Depends(get_db),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, str]:
    document = db.get(KnowledgeDocument, document_id)
    if document is None:
        _record_missing_document(db, request, user, action="remove", document_id=document_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    if not payload.confirmed:
        _audit_document_action(
            db,
            request,
            user,
            action="remove",
            outcome="cancelled",
            reason="confirmation_required",
            document=document,
        )
        return {"status": "cancelled"}

    audit_event = _audit_document_action(
        db,
        request,
        user,
        action="remove",
        outcome="pending",
        document=document,
    )
    try:
        provider.remove_document(document.doc_id, document.s3_object_key)
    except (KnowledgeBaseProviderError, OSError, ValueError) as error:
        _finish_document_action_audit(
            db,
            audit_event.id,
            outcome="failure",
            reason="provider_error",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to remove the document from the knowledge base.",
        ) from error

    db.delete(document)
    try:
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        _finish_document_action_audit(
            db,
            audit_event.id,
            outcome="failure",
            reason="metadata_delete_failed",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The document content was removed, but its metadata could not be finalized.",
        ) from error
    _finish_document_action_audit(
        db,
        audit_event.id,
        outcome="success",
        status_value="REMOVED",
    )
    return {"status": "removed"}


@router.post(
    "/retrieve",
    response_model=KnowledgeBaseRetrievalResponse,
)
def retrieve_knowledge_passages(
    payload: KnowledgeBaseRetrievalRequest,
    _admin: User = Depends(require_knowledge_base_admin),
    provider: KnowledgeBaseProvider = Depends(get_knowledge_base_provider),
) -> dict[str, list[str]]:
    if not payload.query.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Enter a search query.",
        )
    try:
        passages = provider.retrieve_passages(payload.query.strip(), limit=payload.limit)
    except (KnowledgeBaseProviderError, OSError, KeyError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Trusted guidance retrieval is unavailable.",
        ) from error
    return {"passages": passages}
