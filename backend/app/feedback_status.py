from datetime import datetime, timezone

from app.models import DetectionFeedback


VALID_OUTCOMES = frozenset({"CORRECTED", "NO_CHANGE"})


class FeedbackStatusError(ValueError):
    pass


def transition_feedback_status(
    feedback: DetectionFeedback,
    new_status: str,
    *,
    outcome: str | None = None,
    admin_note: str | None = None,
    now: datetime | None = None,
) -> DetectionFeedback:
    current = feedback.status
    if new_status not in {"SUBMITTED", "IN_REVIEW", "RESOLVED"}:
        raise FeedbackStatusError("Invalid feedback status.")
    allowed = {
        "SUBMITTED": {"IN_REVIEW"},
        "IN_REVIEW": {"RESOLVED"},
        "RESOLVED": set(),
    }
    if new_status not in allowed[current]:
        raise FeedbackStatusError(
            f"Cannot change feedback status from {current} to {new_status}."
        )

    timestamp = now or datetime.now(timezone.utc)
    if new_status == "RESOLVED":
        if outcome not in VALID_OUTCOMES:
            raise FeedbackStatusError("Resolved feedback requires a valid outcome.")

    feedback.status = new_status
    feedback.updated_at = timestamp

    if new_status == "RESOLVED":
        feedback.outcome = outcome
        feedback.admin_note = admin_note.strip() if isinstance(admin_note, str) else None
        feedback.resolved_at = timestamp
    return feedback
