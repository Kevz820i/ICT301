from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_csrf
from app.database import get_db
from app.models import (
    DetectionFeedback,
    DetectionFeedbackComment,
    EmailDetectionResult,
    User,
)


router = APIRouter(tags=["detection-feedback"])

REASONS = {
    "SHOULD_BE_HIGHER",
    "SHOULD_BE_LOWER",
    "EXPLANATION_WRONG",
    "OTHER",
}


class FeedbackCreate(BaseModel):
    reason: str
    comment: str | None = Field(default=None, max_length=500)


class FeedbackCommentCreate(BaseModel):
    text: str = Field(min_length=1, max_length=500)


def _same_404() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not found")


@router.post("/history/{result_id}/feedback", dependencies=[Depends(require_csrf)])
def submit_feedback(
    result_id: int,
    payload: FeedbackCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if payload.reason not in REASONS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid feedback reason.")

    result = db.scalar(
        select(EmailDetectionResult).where(
            EmailDetectionResult.id == result_id,
            EmailDetectionResult.user_id == user.id,
        )
    )
    if result is None:
        raise _same_404()

    open_feedback = db.scalar(
        select(DetectionFeedback).where(
            DetectionFeedback.result_id == result_id,
            DetectionFeedback.status.in_(["SUBMITTED", "IN_REVIEW"]),
        )
    )
    if open_feedback is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "open_report_exists",
                "feedback_id": open_feedback.id,
            },
        )

    now = datetime.now(timezone.utc)
    feedback = DetectionFeedback(
        user_id=user.id,
        result_id=result_id,
        reason=payload.reason,
        status="SUBMITTED",
        created_at=now,
        updated_at=now,
    )
    db.add(feedback)
    db.flush()

    if payload.comment is not None and payload.comment.strip():
        db.add(
            DetectionFeedbackComment(
                feedback_id=feedback.id,
                author_id=user.id,
                text=payload.comment.strip(),
                created_at=now,
            )
        )
    db.commit()
    db.refresh(feedback)
    return {
        "id": feedback.id,
        "result_id": feedback.result_id,
        "reason": feedback.reason,
        "status": feedback.status,
        "outcome": feedback.outcome,
        "admin_note": feedback.admin_note,
        "created_at": feedback.created_at,
        "updated_at": feedback.updated_at,
        "resolved_at": feedback.resolved_at,
    }


@router.post("/feedback/{feedback_id}/comments", dependencies=[Depends(require_csrf)])
def add_feedback_comment(
    feedback_id: int,
    payload: FeedbackCommentCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    feedback = db.scalar(
        select(DetectionFeedback).where(
            DetectionFeedback.id == feedback_id,
            DetectionFeedback.user_id == user.id,
        )
    )
    if feedback is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found")
    if feedback.status == "RESOLVED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Resolved feedback cannot accept new comments.",
        )

    now = datetime.now(timezone.utc)
    comment = DetectionFeedbackComment(
        feedback_id=feedback.id,
        author_id=user.id,
        text=payload.text.strip(),
        created_at=now,
    )
    db.add(comment)
    feedback.updated_at = now
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "feedback_id": comment.feedback_id,
        "text": comment.text,
        "created_at": comment.created_at,
    }


def _result_preview(result: EmailDetectionResult) -> str:
    if result.input_type in {"url", "domain", "sender"} and result.address_preview:
        return result.address_preview
    if result.input_type == "email" and result.subject_preview:
        return result.subject_preview
    return "(no preview)"


@router.get("/feedback")
def list_feedback(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(DetectionFeedback, EmailDetectionResult)
        .join(
            EmailDetectionResult,
            DetectionFeedback.result_id == EmailDetectionResult.id,
        )
        .where(DetectionFeedback.user_id == user.id)
        .order_by(
            DetectionFeedback.created_at.desc(),
            DetectionFeedback.id.desc(),
        )
    ).all()
    return {
        "items": [
            {
                "id": feedback.id,
                "result_id": feedback.result_id,
                "reason": feedback.reason,
                "status": feedback.status,
                "outcome": feedback.outcome,
                "admin_note": feedback.admin_note,
                "preview": _result_preview(result),
                "created_at": feedback.created_at,
                "updated_at": feedback.updated_at,
                "resolved_at": feedback.resolved_at,
            }
            for feedback, result in rows
        ]
    }


@router.get("/feedback/{feedback_id}")
def get_feedback(
    feedback_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(DetectionFeedback, EmailDetectionResult)
        .join(
            EmailDetectionResult,
            DetectionFeedback.result_id == EmailDetectionResult.id,
        )
        .where(
            DetectionFeedback.id == feedback_id,
            DetectionFeedback.user_id == user.id,
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found")

    feedback, result = row
    comments = db.scalars(
        select(DetectionFeedbackComment)
        .where(DetectionFeedbackComment.feedback_id == feedback.id)
        .order_by(
            DetectionFeedbackComment.created_at,
            DetectionFeedbackComment.id,
        )
    ).all()
    return {
        "id": feedback.id,
        "result_id": feedback.result_id,
        "reason": feedback.reason,
        "status": feedback.status,
        "outcome": feedback.outcome,
        "admin_note": feedback.admin_note,
        "preview": _result_preview(result),
        "created_at": feedback.created_at,
        "updated_at": feedback.updated_at,
        "resolved_at": feedback.resolved_at,
        "comments": [
            {
                "id": comment.id,
                "text": comment.text,
                "created_at": comment.created_at,
            }
            for comment in comments
        ],
    }
