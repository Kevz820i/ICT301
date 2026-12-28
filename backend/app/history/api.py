from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import EmailDetectionResult, User
from app.models import DetectionFeedback


router = APIRouter(prefix="/history", tags=["history"])
PAGE_SIZE = 20
SYDNEY = ZoneInfo("Australia/Sydney")
TYPE_VALUES = {"email", "url", "domain", "sender"}
RISK_VALUES = {"Low risk", "Medium risk", "High risk"}


def _sydney_start(value: str) -> datetime:
    try:
        local_date = date.fromisoformat(value)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid date value.") from error
    return datetime.combine(local_date, time.min, tzinfo=SYDNEY).astimezone(timezone.utc)


def _sydney_end(value: str) -> datetime:
    try:
        local_date = date.fromisoformat(value)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid date value.") from error
    local = datetime.combine(local_date, time.max, tzinfo=SYDNEY)
    return local.astimezone(timezone.utc)


@router.get("")
def list_history(
    page: int = Query(default=1, ge=1),
    q: str | None = Query(default=None, max_length=200),
    type: str | None = Query(default=None),
    risk: str | None = Query(default=None),
    from_: str | None = Query(default=None, alias="from"),
    to: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if type is not None and type not in TYPE_VALUES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid history type.")
    if risk is not None and risk not in RISK_VALUES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid risk level.")

    start = _sydney_start(from_) if from_ is not None else None
    end = _sydney_end(to) if to is not None else None
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Date range is invalid.")

    statement = select(EmailDetectionResult).where(EmailDetectionResult.user_id == user.id)
    if type:
        statement = statement.where(EmailDetectionResult.input_type == type)
    if risk:
        statement = statement.where(EmailDetectionResult.risk_level == risk)
    if start is not None:
        statement = statement.where(EmailDetectionResult.created_at >= start)
    if end is not None:
        statement = statement.where(EmailDetectionResult.created_at <= end)
    if q and q.strip():
        needle = q.strip().casefold()
        statement = statement.where(
            or_(
                func.lower(EmailDetectionResult.subject_preview).contains(needle),
                func.lower(EmailDetectionResult.sender_preview).contains(needle),
                func.lower(EmailDetectionResult.address_preview).contains(needle),
            )
        )

    count_statement = statement.with_only_columns(func.count()).order_by(None)
    total = db.scalar(count_statement) or 0
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    offset = (page - 1) * PAGE_SIZE
    records = db.scalars(
        statement.order_by(
            EmailDetectionResult.created_at.desc(),
            EmailDetectionResult.id.desc(),
        )
        .offset(offset)
        .limit(PAGE_SIZE)
    ).all()

    items = []
    for record in records:
        preview = (
            record.address_preview
            if record.input_type in {"url", "domain", "sender"}
            and record.address_preview
            else record.subject_preview
            if record.input_type == "email" and record.subject_preview
            else None
        )
        items.append(
            {
                "id": record.id,
                "created_at": record.created_at,
                "input_type": record.input_type,
                "risk_level": record.risk_level,
                "result_source": record.result_source,
                "warning_signs": record.warning_signs,
                "preview": preview or "(no preview)",
                "sender_preview": record.sender_preview,
                "address_preview": record.address_preview,
            }
        )
    return {
        "items": items,
        "page": page,
        "page_size": PAGE_SIZE,
        "total": total,
        "total_pages": total_pages,
    }


@router.get("/{result_id}")
def get_history_detail(
    result_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    record = db.scalar(
        select(EmailDetectionResult).where(
            EmailDetectionResult.id == result_id,
            EmailDetectionResult.user_id == user.id,
        )
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History result not found")

    preview = (
        record.address_preview
        if record.input_type in {"url", "domain", "sender"} and record.address_preview
        else record.subject_preview
        if record.input_type == "email" and record.subject_preview
        else "(no preview)"
    )
    findings = record.findings if isinstance(record.findings, list) and record.findings else None
    open_feedback = db.scalar(
        select(DetectionFeedback).where(
            DetectionFeedback.result_id == record.id,
            DetectionFeedback.user_id == user.id,
            DetectionFeedback.status.in_(["SUBMITTED", "IN_REVIEW"]),
        )
    )
    return {
        "id": record.id,
        "created_at": record.created_at,
        "input_type": record.input_type,
        "score": record.score,
        "risk_level": record.risk_level,
        "result_source": record.result_source,
        "warning_signs": record.warning_signs,
        "preview": preview,
        "subject_preview": record.subject_preview,
        "sender_preview": record.sender_preview,
        "address_preview": record.address_preview,
        "findings": findings,
        "findings_message": "No findings are available" if not findings else None,
        "advice": record.advice,
        "sources": record.sources or [],
        "ai_completed": bool(record.ai_completed),
        "open_feedback": open_feedback is not None,
        "open_feedback_id": open_feedback.id if open_feedback is not None else None,
    }
