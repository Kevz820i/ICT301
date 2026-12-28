from sqlalchemy import select

from app.dashboard.suggestions import lesson_tags_for_warning_signs
from app.email_detection import analyze_email
from app.models import Lesson, LessonCategory
from scripts.seed_lessons import seed_learning_centre


def test_real_rule_high_risk_check_maps_to_matching_seeded_lesson(client):
    result = analyze_email(
        "URGENT: enter your password immediately and verify your account "
        "or send the payment now. From: Security <security@micros0ft.com>"
    )
    assert result.risk_level == "High risk"
    warning_signs = [finding.warning_sign for finding in result.findings]
    expected_tags = lesson_tags_for_warning_signs(warning_signs)
    assert "credential-request" in expected_tags

    session_factory = client.app.state.testing_session
    with session_factory() as db:
        seed_learning_centre(db)
        password_category = db.scalar(
            select(LessonCategory).where(
                LessonCategory.slug == "passwords-and-two-step"
            )
        )
        password_lesson = db.scalars(
            select(Lesson).where(
                Lesson.category_id == password_category.id,
                Lesson.status == "PUBLISHED",
            )
            .order_by(Lesson.id)
        ).first()
        assert password_lesson is not None
        assert "credential-request" in (password_lesson.tags or [])
