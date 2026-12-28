from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import (
    EmailDetectionResult,
    Lesson,
    LessonCategory,
    LessonRead,
    Quiz,
    QuizAttempt,
    User,
)
from app.dashboard.suggestions import lesson_tags_for_warning_signs


router = APIRouter(prefix="/dashboard", tags=["dashboard"])
SYDNEY = ZoneInfo("Australia/Sydney")
RISK_LEVELS = ("Low risk", "Medium risk", "High risk")


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _sydney_month_starts(now: datetime) -> list[datetime]:
    now_sydney = now.astimezone(SYDNEY)
    year = now_sydney.year
    month = now_sydney.month
    starts = []
    for offset in (-2, -1, 0):
        total = month - 1 + offset
        start_year = year + total // 12
        start_month = total % 12 + 1
        local = datetime(start_year, start_month, 1, tzinfo=SYDNEY)
        starts.append(local.astimezone(timezone.utc).replace(tzinfo=None))
    return starts


def _preview(record: EmailDetectionResult) -> str:
    if record.input_type in {"email"} and record.subject_preview:
        return record.subject_preview
    if record.input_type in {"url", "domain", "sender"} and record.address_preview:
        return record.address_preview
    return "(no preview)"


@router.get("")
def get_personal_dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    now_utc = datetime.now(timezone.utc)
    month_starts = _sydney_month_starts(now_utc)
    now_sydney = now_utc.astimezone(SYDNEY)
    if now_sydney.month == 12:
        next_month_local = datetime(now_sydney.year + 1, 1, 1, tzinfo=SYDNEY)
    else:
        next_month_local = datetime(now_sydney.year, now_sydney.month + 1, 1, tzinfo=SYDNEY)
    month_end = next_month_local.astimezone(timezone.utc).replace(tzinfo=None)

    owner_filter = EmailDetectionResult.user_id == user.id
    total_checks = db.scalar(
        select(func.count(EmailDetectionResult.id)).where(owner_filter)
    ) or 0
    high_risk_checks = db.scalar(
        select(func.count(EmailDetectionResult.id)).where(
            owner_filter,
            EmailDetectionResult.risk_level == "High risk",
        )
    ) or 0
    checks_this_month = db.scalar(
        select(func.count(EmailDetectionResult.id)).where(
            owner_filter,
            EmailDetectionResult.created_at >= month_starts[-1],
            EmailDetectionResult.created_at < month_end,
        )
    ) or 0

    grouped = db.execute(
        select(
            EmailDetectionResult.risk_level,
            func.count(EmailDetectionResult.id),
        )
        .where(
            owner_filter,
            EmailDetectionResult.created_at >= month_starts[0],
            EmailDetectionResult.created_at < month_starts[-1],
        )
        .group_by(EmailDetectionResult.risk_level)
    ).all()
    # Aggregate each of the three months below with bounded owner queries.
    risk_by_month = []
    for index, start in enumerate(month_starts):
        end = (
            month_starts[index + 1]
            if index + 1 < len(month_starts)
            else datetime(
                month_starts[-1].year,
                month_starts[-1].month + 1 if month_starts[-1].month < 12 else 1,
                1,
                tzinfo=timezone.utc,
            ).replace(tzinfo=None)
        )
        counts = db.execute(
            select(
                EmailDetectionResult.risk_level,
                func.count(EmailDetectionResult.id),
            )
            .where(
                owner_filter,
                EmailDetectionResult.created_at >= start,
                EmailDetectionResult.created_at < end,
            )
            .group_by(EmailDetectionResult.risk_level)
        ).all()
        count_by_risk = {risk: count for risk, count in counts}
        local_month = start.replace(tzinfo=timezone.utc).astimezone(SYDNEY)
        risk_by_month.append(
            {
                "month": local_month.strftime("%Y-%m"),
                "Low risk": count_by_risk.get("Low risk", 0),
                "Medium risk": count_by_risk.get("Medium risk", 0),
                "High risk": count_by_risk.get("High risk", 0),
            }
        )

    recent_records = db.scalars(
        select(EmailDetectionResult)
        .where(owner_filter)
        .order_by(
            EmailDetectionResult.created_at.desc(),
            EmailDetectionResult.id.desc(),
        )
        .limit(5)
    ).all()
    recent_checks = [
        {
            "id": record.id,
            "created_at": record.created_at,
            "input_type": record.input_type,
            "preview": _preview(record),
            "risk_level": record.risk_level,
        }
        for record in recent_records
    ]

    lessons_read = db.scalar(
        select(func.count(func.distinct(LessonRead.lesson_id))).where(
            LessonRead.user_id == user.id
        )
    ) or 0

    attempt_rows = db.execute(
        select(
            QuizAttempt.quiz_id,
            QuizAttempt.score,
            QuizAttempt.total,
        ).where(QuizAttempt.user_id == user.id)
    ).all()
    best_by_quiz: dict[int, float] = {}
    for quiz_id, score, total in attempt_rows:
        if total <= 0:
            continue
        percentage = (score / total) * 100
        best_by_quiz[quiz_id] = max(best_by_quiz.get(quiz_id, 0), percentage)
    average_quiz_score = (
        round(sum(best_by_quiz.values()) / len(best_by_quiz))
        if best_by_quiz
        else None
    )

    quiz_attempt_count = db.scalar(
        select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id)
    ) or 0
    quiz_attempt_count = quiz_attempt_count

    is_new_user = (
        total_checks == 0
        and lessons_read == 0
        and quiz_attempt_count == 0
    )

    suggested_next_step: dict[str, str] = {
        "type": "email_check",
        "title": "Check an email",
        "reason": "Start with a private rule-based email check.",
        "link": "/email-check",
    }

    if not user.totp_enabled:
        suggested_next_step = {
            "type": "two_factor",
            "title": "Turn on two-step verification",
            "reason": "Protect account sign-in with a second verification step.",
            "link": "/settings/security",
        }
    else:
        recent_cutoff = now_utc - timedelta(days=30)
        recent_high = db.scalar(
            select(EmailDetectionResult)
            .where(
                owner_filter,
                EmailDetectionResult.risk_level == "High risk",
                EmailDetectionResult.created_at >= recent_cutoff,
            )
            .order_by(
                EmailDetectionResult.created_at.desc(),
                EmailDetectionResult.id.desc(),
            )
        )
        if recent_high is not None:
            wanted_tags = set(
                lesson_tags_for_warning_signs(recent_high.warning_signs or [])
            )
            read_lesson_ids = set(
                db.scalars(
                    select(LessonRead.lesson_id).where(
                        LessonRead.user_id == user.id
                    )
                ).all()
            )
            published_lessons = db.scalars(
                select(Lesson)
                .where(Lesson.status == "PUBLISHED")
                .order_by(Lesson.id)
            ).all()
            matching_lesson = next(
                (
                    lesson
                    for lesson in published_lessons
                    if lesson.id not in read_lesson_ids
                    and wanted_tags.intersection(set(lesson.tags or []))
                ),
                None,
            )
            if matching_lesson is not None:
                suggested_next_step = {
                    "type": "lesson",
                    "title": matching_lesson.title,
                    "reason": "This lesson matches a recent High-risk warning.",
                    "link": f"/learning-centre/lessons/{matching_lesson.id}",
                }

        if suggested_next_step["type"] == "email_check":
            attempted_quiz_ids = set(
                db.scalars(
                    select(QuizAttempt.quiz_id).where(
                        QuizAttempt.user_id == user.id
                    )
                ).all()
            )
            categories = db.scalars(
                select(LessonCategory).order_by(LessonCategory.name, LessonCategory.id)
            ).all()
            selected_quiz = None
            for category in categories:
                published_quizzes = db.scalars(
                    select(Quiz)
                    .where(
                        Quiz.category_id == category.id,
                        Quiz.status == "PUBLISHED",
                    )
                    .order_by(Quiz.id)
                ).all()
                if not published_quizzes:
                    continue
                if any(quiz.id in attempted_quiz_ids for quiz in published_quizzes):
                    continue
                selected_quiz = published_quizzes[0]
                break
            if selected_quiz is not None:
                suggested_next_step = {
                    "type": "quiz",
                    "title": "Take a cybersecurity quiz",
                    "reason": "Try a quiz in a category you have not attempted.",
                    "link": f"/quizzes/{selected_quiz.id}",
                }

    return {
        "totals": {
            "total_checks": total_checks,
            "high_risk_checks": high_risk_checks,
            "checks_this_month": checks_this_month,
        },
        "risk_by_month": risk_by_month,
        "recent_checks": recent_checks,
        "training": {
            "lessons_read": lessons_read if lessons_read else None,
            "average_quiz_score": average_quiz_score,
        },
        "suggested_next_step": suggested_next_step,
        "is_new_user": is_new_user,
    }
