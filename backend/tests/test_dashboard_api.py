from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.config import settings
from app.models import (
    EmailDetectionResult,
    LessonCategory,
    LessonRead,
    QuizAttempt,
    Quiz,
    User,
)


PASSWORD = "Correct horse battery1!"
SYDNEY = ZoneInfo("Australia/Sydney")


def register_and_login(client, email):
    assert client.post(
        "/auth/register",
        json={"name": "Dashboard User", "email": email, "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": email, "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def test_dashboard_is_owner_only_and_matches_history_totals(client):
    register_and_login(client, "dashboard-owner@example.com")
    with client.app.state.testing_session() as db:
        owner = db.query(User).filter_by(email="dashboard-owner@example.com").one()
        other = User(
            email="dashboard-other@example.com",
            password_hash="unused",
            role="user",
            totp_enabled=True,
        )
        db.add(other)
        db.flush()
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now,
                    input_type="email",
                    score=70,
                    risk_level="High risk",
                    warning_signs=["CREDENTIAL_REQUEST"],
                    result_source="rules",
                    subject_preview="Password request",
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=owner.id,
                    created_at=now - timedelta(days=40),
                    input_type="url",
                    score=20,
                    risk_level="Low risk",
                    warning_signs=[],
                    result_source="rules",
                    address_preview="evil.example/login",
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=other.id,
                    created_at=now,
                    input_type="email",
                    score=90,
                    risk_level="High risk",
                    warning_signs=["CREDENTIAL_REQUEST"],
                    result_source="rules",
                    subject_preview="OTHER PRIVATE SUBJECT",
                    ai_completed=False,
                ),
            ]
        )
        db.commit()

    response = client.get("/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["totals"] == {
        "total_checks": 2,
        "high_risk_checks": 1,
        "checks_this_month": 1,
    }
    assert payload["recent_checks"][0]["preview"] == "Password request"
    assert "OTHER PRIVATE SUBJECT" not in response.text

    for month in payload["risk_by_month"]:
        assert set(month) == {"month", "Low risk", "Medium risk", "High risk"}


def test_dashboard_sydney_months_zeroes_and_new_user(client):
    register_and_login(client, "dashboard-zero@example.com")
    response = client.get("/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["is_new_user"] is True
    assert payload["training"] == {
        "lessons_read": None,
        "average_quiz_score": None,
    }
    assert len(payload["risk_by_month"]) == 3
    assert all(
        month["Low risk"] == 0
        and month["Medium risk"] == 0
        and month["High risk"] == 0
        for month in payload["risk_by_month"]
    )


def test_dashboard_month_boundary_and_training_nulls(client):
    register_and_login(client, "dashboard-training@example.com")
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="dashboard-training@example.com").one()
        now_sydney = datetime.now(timezone.utc).astimezone(SYDNEY)
        current_month_start = now_sydney.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        utc_start = current_month_start.astimezone(timezone.utc).replace(tzinfo=None)
        before_boundary = utc_start - timedelta(microseconds=1)
        db.add_all(
            [
                EmailDetectionResult(
                    user_id=user.id,
                    created_at=utc_start,
                    input_type="email",
                    score=50,
                    risk_level="Medium risk",
                    warning_signs=[],
                    result_source="rules",
                    ai_completed=False,
                ),
                EmailDetectionResult(
                    user_id=user.id,
                    created_at=before_boundary,
                    input_type="email",
                    score=90,
                    risk_level="High risk",
                    warning_signs=[],
                    result_source="rules",
                    ai_completed=False,
                ),
            ]
        )
        lesson_id = 1
        db.add(
            LessonRead(
                user_id=user.id,
                lesson_id=lesson_id,
            )
        )
        db.commit()

    payload = client.get("/dashboard").json()
    assert payload["totals"]["checks_this_month"] == 1
    assert payload["training"]["lessons_read"] == 1
    assert payload["training"]["average_quiz_score"] is None
    assert payload["is_new_user"] is False


def test_dashboard_suggestion_precedence_2fa_lesson_quiz_fallback(client):
    register_and_login(client, "suggestions@example.com")
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="suggestions@example.com").one()

        payload = client.get("/dashboard").json()
        assert payload["suggested_next_step"]["type"] == "two_factor"
        assert payload["suggested_next_step"]["link"] == "/settings/security"

        user.totp_enabled = True
        db.commit()

        # Create one published lesson and a recent real High-risk result.
        category = LessonCategory(name="Email scams", slug="email-scams")
        db.add(category)
        db.flush()
        from app.models import Lesson
        lesson = Lesson(
            slug="credential-safety",
            title="Protect your password",
            category_id=category.id,
            summary="Verify password requests.",
            body_sanitised="<p>Do not share passwords.</p>",
            status="PUBLISHED",
            tags=["credential-request"],
            reading_time_mins=3,
        )
        db.add(lesson)
        db.flush()
        db.add(
            EmailDetectionResult(
                user_id=user.id,
                created_at=datetime.now(timezone.utc),
                input_type="email",
                score=70,
                risk_level="High risk",
                warning_signs=["CREDENTIAL_REQUEST"],
                result_source="rules",
                ai_completed=False,
            )
        )
        db.commit()

        payload = client.get("/dashboard").json()
        assert payload["suggested_next_step"]["type"] == "lesson"
        assert payload["suggested_next_step"]["link"] == f"/learning-centre/lessons/{lesson.id}"

        # Add a fixed category/quiz fallback and mark the lesson read.
        db.add(LessonRead(user_id=user.id, lesson_id=lesson.id))
        db.flush()
        z_category = LessonCategory(name="Zulu category", slug="zulu-category")
        a_category = LessonCategory(name="Alpha category", slug="alpha-category")
        db.add_all([z_category, a_category])
        db.flush()
        z_quiz = Quiz(
            slug="z-quiz",
            title="Zulu quiz",
            category_id=z_category.id,
            status="PUBLISHED",
        )
        a_quiz_first = Quiz(
            slug="a-quiz-first",
            title="Alpha quiz first",
            category_id=a_category.id,
            status="PUBLISHED",
        )
        a_quiz_second = Quiz(
            slug="a-quiz-second",
            title="Alpha quiz second",
            category_id=a_category.id,
            status="PUBLISHED",
        )
        db.add_all([z_quiz, a_quiz_first, a_quiz_second])
        db.commit()

        payload = client.get("/dashboard").json()
        # The lesson is read, so category fallback is next; Alpha sorts first.
        assert payload["suggested_next_step"]["type"] == "quiz"
        assert payload["suggested_next_step"]["link"] == f"/quizzes/{min(a_quiz_first.id, a_quiz_second.id)}"


def test_old_high_risk_does_not_trigger_lesson_suggestion(client):
    register_and_login(client, "old-high-suggestion@example.com")
    with client.app.state.testing_session() as db:
        user = db.query(User).filter_by(email="old-high-suggestion@example.com").one()
        user.totp_enabled = True
        db.add(
            EmailDetectionResult(
                user_id=user.id,
                created_at=datetime.now(timezone.utc) - timedelta(days=31),
                input_type="email",
                score=90,
                risk_level="High risk",
                warning_signs=["CREDENTIAL_REQUEST"],
                result_source="rules",
                ai_completed=False,
            )
        )
        db.commit()

    payload = client.get("/dashboard").json()
    assert payload["suggested_next_step"]["link"] == "/email-check"
