from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_csrf
from app.database import get_db
from app.models import (
    Quiz,
    QuizAttempt,
    QuizAttemptAnswer,
    LessonCategory,
    QuizOption,
    QuizQuestion,
    User,
)


router = APIRouter(prefix="/quizzes", tags=["quizzes"])


class SubmissionAnswer(BaseModel):
    question_id: int = Field(gt=0)
    option_id: int = Field(gt=0)


class SubmissionPayload(BaseModel):
    answers: list[SubmissionAnswer]


def _score_label(score: int, total: int) -> str:
    percentage = round((score / total) * 100) if total else 0
    return f"{score} / {total} ({percentage}%)"


@router.get("")
def list_published_quizzes(
    category: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    statement = (
        select(Quiz, LessonCategory)
        .join(LessonCategory, Quiz.category_id == LessonCategory.id)
        .where(Quiz.status == "PUBLISHED")
        .order_by(Quiz.updated_at.desc(), Quiz.id)
    )
    if category:
        statement = statement.where(LessonCategory.slug == category.strip().casefold())

    items: list[dict[str, object]] = []
    for quiz, quiz_category in db.execute(statement).all():
        question_count = db.scalar(
            select(func.count(QuizQuestion.id)).where(QuizQuestion.quiz_id == quiz.id)
        ) or 0
        attempts = db.scalars(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_id == quiz.id)
            .order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
        ).all()
        latest = attempts[0] if attempts else None
        best = max(attempts, key=lambda attempt: (attempt.score / attempt.total if attempt.total else 0, attempt.submitted_at)) if attempts else None
        items.append(
            {
                "id": quiz.id,
                "slug": quiz.slug,
                "title": quiz.title,
                "category": {
                    "id": quiz_category.id,
                    "name": quiz_category.name,
                    "slug": quiz_category.slug,
                },
                "question_count": question_count,
                "latest_score": _score_label(latest.score, latest.total) if latest else None,
                "best_score": _score_label(best.score, best.total) if best else None,
            }
        )
    return {"items": items}


@router.get("/{quiz_id}")
def get_published_quiz(
    quiz_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Quiz, LessonCategory)
        .join(LessonCategory, Quiz.category_id == LessonCategory.id)
        .where(Quiz.id == quiz_id, Quiz.status == "PUBLISHED")
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    quiz, quiz_category = row
    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.display_order, QuizQuestion.id)
    ).all()
    question_items: list[dict[str, object]] = []
    for question in questions:
        options = db.scalars(
            select(QuizOption)
            .where(QuizOption.question_id == question.id)
            .order_by(QuizOption.display_order, QuizOption.id)
        ).all()
        question_items.append(
            {
                "id": question.id,
                "display_order": question.display_order,
                "question_type": question.question_type,
                "question_text": question.question_text,
                "options": [
                    {
                        "id": option.id,
                        "display_order": option.display_order,
                        "text": option.option_text,
                    }
                    for option in options
                ],
            }
        )

    return {
        "id": quiz.id,
        "slug": quiz.slug,
        "title": quiz.title,
        "category": {
            "id": quiz_category.id,
            "name": quiz_category.name,
            "slug": quiz_category.slug,
        },
        "questions": question_items,
    }


@router.get("/{quiz_id}/attempts")
def list_my_attempts(
    quiz_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    attempts = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_id == quiz_id)
        .order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
    ).all()
    return {
        "items": [
            {
                "id": attempt.id,
                "quiz_id": attempt.quiz_id,
                "score": attempt.score,
                "total": attempt.total,
                "score_label": _score_label(attempt.score, attempt.total),
                "submitted_at": attempt.submitted_at,
            }
            for attempt in attempts
        ]
    }


@router.get("/attempts/{attempt_id}")
def get_attempt_review(
    attempt_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    attempt = db.scalar(
        select(QuizAttempt).where(
            QuizAttempt.id == attempt_id,
            QuizAttempt.user_id == user.id,
        )
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt not found")

    answers = db.scalars(
        select(QuizAttemptAnswer)
        .where(QuizAttemptAnswer.attempt_id == attempt.id)
        .order_by(QuizAttemptAnswer.id)
    ).all()
    return {
        "id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "score": attempt.score,
        "total": attempt.total,
        "score_label": _score_label(attempt.score, attempt.total),
        "submitted_at": attempt.submitted_at,
        "review": [
            {
                "question_id": answer.question_id,
                "chosen_option_id": answer.chosen_option_id,
                "was_correct": answer.was_correct,
                "question_text": answer.question_text_snapshot,
                "options": list(answer.options_snapshot or []),
                "chosen_option_text": answer.chosen_option_text_snapshot,
                "correct_option_text": answer.correct_option_text_snapshot,
                "explanation": answer.explanation_snapshot,
                "lesson_id": answer.lesson_id_snapshot,
                "lesson_slug": answer.lesson_slug_snapshot,
            }
            for answer in answers
        ],
    }


@router.post("/{quiz_id}/attempts", dependencies=[Depends(require_csrf)])
def submit_quiz_attempt(
    quiz_id: int,
    payload: SubmissionPayload,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    quiz = db.scalar(
        select(Quiz).where(Quiz.id == quiz_id, Quiz.status == "PUBLISHED")
    )
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.display_order, QuizQuestion.id)
    ).all()
    if not questions:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="The quiz has no questions.")

    selected_ids = [answer.question_id for answer in payload.answers]
    if len(selected_ids) != len(set(selected_ids)):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Duplicate question answers are not allowed.")
    question_ids = {question.id for question in questions}
    if set(selected_ids) != question_ids:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Answer every quiz question exactly once.")

    by_question = {answer.question_id: answer.option_id for answer in payload.answers}
    score = 0
    snapshot_rows: list[QuizAttemptAnswer] = []
    for question in questions:
        options = db.scalars(
            select(QuizOption)
            .where(QuizOption.question_id == question.id)
            .order_by(QuizOption.display_order, QuizOption.id)
        ).all()
        option_ids = {option.id for option in options}
        chosen_id = by_question[question.id]
        if chosen_id not in option_ids:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="A selected option is invalid.")
        chosen = next(option for option in options if option.id == chosen_id)
        correct = [option for option in options if option.is_correct]
        if len(correct) != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The quiz has invalid answer configuration.")
        correct_option = correct[0]
        was_correct = chosen.id == correct_option.id
        if was_correct:
            score += 1

        lesson_slug = None
        lesson_id = question.lesson_id
        if lesson_id is not None:
            from app.models import Lesson
            lesson = db.get(Lesson, lesson_id)
            lesson_slug = lesson.slug if lesson is not None else None

        snapshot_rows.append(
            QuizAttemptAnswer(
                question_id=question.id,
                chosen_option_id=chosen.id,
                was_correct=was_correct,
                question_text_snapshot=question.question_text,
                options_snapshot=[
                    {
                        "id": option.id,
                        "text": option.option_text,
                        "display_order": option.display_order,
                        "is_correct": option.is_correct,
                    }
                    for option in options
                ],
                chosen_option_text_snapshot=chosen.option_text,
                correct_option_text_snapshot=correct_option.option_text,
                explanation_snapshot=question.explanation,
                lesson_id_snapshot=lesson_id,
                lesson_slug_snapshot=lesson_slug,
            )
        )

    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        score=score,
        total=len(questions),
    )
    db.add(attempt)
    db.flush()
    for answer in snapshot_rows:
        answer.attempt_id = attempt.id
        db.add(answer)
    db.commit()
    db.refresh(attempt)

    review = db.scalars(
        select(QuizAttemptAnswer)
        .where(QuizAttemptAnswer.attempt_id == attempt.id)
        .order_by(QuizAttemptAnswer.id)
    ).all()
    return {
        "id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "score": attempt.score,
        "total": attempt.total,
        "score_label": _score_label(attempt.score, attempt.total),
        "submitted_at": attempt.submitted_at,
        "review": [
            {
                "question_id": answer.question_id,
                "chosen_option_id": answer.chosen_option_id,
                "was_correct": answer.was_correct,
                "question_text": answer.question_text_snapshot,
                "chosen_option_text": answer.chosen_option_text_snapshot,
                "correct_option_text": answer.correct_option_text_snapshot,
                "explanation": answer.explanation_snapshot,
                "lesson_slug": answer.lesson_slug_snapshot,
            }
            for answer in review
        ],
    }
