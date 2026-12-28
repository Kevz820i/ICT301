import pytest

from app.feedback_status import FeedbackStatusError, transition_feedback_status
from app.models import DetectionFeedback


def test_status_service_resolves_with_outcome_and_note():
    feedback = DetectionFeedback(
        user_id=1,
        result_id=1,
        reason="SHOULD_BE_LOWER",
        status="SUBMITTED",
    )

    transition_feedback_status(feedback, "IN_REVIEW")
    transition_feedback_status(
        feedback,
        "RESOLVED",
        outcome="CORRECTED",
        admin_note="The rule was updated.",
    )

    assert feedback.status == "RESOLVED"
    assert feedback.outcome == "CORRECTED"
    assert feedback.admin_note == "The rule was updated."
    assert feedback.resolved_at is not None


def test_status_service_rejects_invalid_transitions_and_outcomes():
    feedback = DetectionFeedback(
        user_id=1,
        result_id=1,
        reason="OTHER",
        status="SUBMITTED",
    )

    with pytest.raises(FeedbackStatusError, match="Cannot change feedback status"):
        transition_feedback_status(feedback, "RESOLVED")

    transition_feedback_status(feedback, "IN_REVIEW")
    with pytest.raises(FeedbackStatusError, match="valid outcome"):
        transition_feedback_status(feedback, "RESOLVED", outcome="UNKNOWN")

    transition_feedback_status(feedback, "RESOLVED", outcome="NO_CHANGE")
    with pytest.raises(FeedbackStatusError, match="Cannot change feedback status"):
        transition_feedback_status(feedback, "IN_REVIEW")
