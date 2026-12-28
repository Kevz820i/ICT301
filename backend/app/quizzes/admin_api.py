from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_csrf
from app.database import get_db
from app.models import LessonCategory, Quiz, QuizOption, QuizQuestion, User


router = APIRouter(prefix="/admin/quizzes", tags=["quizzes-admin"])


class QuizOptionPayload(BaseModel):
    text: str = Field(min_length=1)
    is_correct: bool = False
    display_order: int = Field(default=1, ge=1)


class QuizQuestionPayload(BaseModel):
    question_type: str
    question_text: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    lesson_id: int | None = None
    display_order: int = Field(default=1, ge=1)
    options: list[QuizOptionPayload] = Field(default_factory=list)


class QuizPayload(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    slug: str | None = None
    category_id: int = Field(gt=0)
    questions: list[QuizQuestionPayload] = Field(default_factory=list)


def require_quiz_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access is required.")
    return user


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    if not slug:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="A valid slug is required.")
    return slug[:100]


def validate_for_publish(quiz: Quiz, questions: list[QuizQuestion]) -> None:
    if not 5 <= len(questions) <= 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A quiz must have between 5 and 10 questions.",
        )
    for question in questions:
        if not question.explanation.strip():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Every question needs an explanation.")
        options = [
            option
            for option in question.options
            if isinstance(option, QuizOption)
        ] if hasattr(question, "options") else []
        if not options:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Every question needs options.")
        correct_count = sum(1 for option in options if option.is_correct)
        if question.question_type == "TRUE_FALSE":
            if len(options) != 2 or correct_count != 1:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="True/false questions require two options and exactly one correct option.",
                )
        elif question.question_type == "MULTIPLE_CHOICE":
            if len(options) < 2 or correct_count != 1:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Multiple-choice questions require at least two options and exactly one correct option.",
                )
        else:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid question type.")


@router.get("")
def list_admin_quizzes(
    _admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(Quiz, LessonCategory)
        .join(LessonCategory, Quiz.category_id == LessonCategory.id)
        .order_by(Quiz.updated_at.desc(), Quiz.id)
    ).all()
    items = []
    for quiz, category in rows:
        question_count = len(db.scalars(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz.id)).all())
        items.append(
            {
                "id": quiz.id,
                "slug": quiz.slug,
                "title": quiz.title,
                "status": quiz.status,
                "category": {"id": category.id, "name": category.name, "slug": category.slug},
                "question_count": question_count,
            }
        )
    return {"items": items}


@router.post("", dependencies=[Depends(require_csrf)])
def create_quiz(
    payload: QuizPayload,
    admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    category = db.get(LessonCategory, payload.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    quiz_slug = slugify(payload.slug or payload.title)
    quiz = Quiz(
        slug=quiz_slug,
        title=payload.title.strip(),
        category_id=category.id,
        status="DRAFT",
    )
    db.add(quiz)
    db.flush()
    _replace_questions(db, quiz, payload.questions)
    db.commit()
    db.refresh(quiz)
    return preview_quiz(quiz.id, admin, db)


def _replace_questions(db: Session, quiz: Quiz, payload_questions: list[QuizQuestionPayload]) -> None:
    db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete(synchronize_session=False)
    for index, payload in enumerate(payload_questions, start=1):
        display_order = payload.display_order or index
        question = QuizQuestion(
            quiz_id=quiz.id,
            display_order=display_order,
            question_type=payload.question_type,
            question_text=payload.question_text.strip(),
            explanation=payload.explanation.strip(),
            lesson_id=payload.lesson_id,
        )
        db.add(question)
        db.flush()
        for option_index, option_payload in enumerate(payload.options, start=1):
            db.add(
                QuizOption(
                    question_id=question.id,
                    display_order=option_payload.display_order or option_index,
                    option_text=option_payload.text.strip(),
                    is_correct=option_payload.is_correct,
                )
            )


@router.get("/{quiz_id}")
def preview_quiz(
    quiz_id: int,
    _admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Quiz, LessonCategory)
        .join(LessonCategory, Quiz.category_id == LessonCategory.id)
        .where(Quiz.id == quiz_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    quiz, category = row
    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.display_order, QuizQuestion.id)
    ).all()
    items = []
    for question in questions:
        options = db.scalars(
            select(QuizOption)
            .where(QuizOption.question_id == question.id)
            .order_by(QuizOption.display_order, QuizOption.id)
        ).all()
        items.append(
            {
                "id": question.id,
                "display_order": question.display_order,
                "question_type": question.question_type,
                "question_text": question.question_text,
                "lesson_id": question.lesson_id,
                "options": [
                    {"id": option.id, "display_order": option.display_order, "text": option.option_text}
                    for option in options
                ],
            }
        )
    return {
        "id": quiz.id,
        "slug": quiz.slug,
        "title": quiz.title,
        "status": quiz.status,
        "category": {"id": category.id, "name": category.name, "slug": category.slug},
        "questions": items,
    }


@router.patch("/{quiz_id}", dependencies=[Depends(require_csrf)])
def edit_quiz(
    quiz_id: int,
    payload: QuizPayload,
    _admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    category = db.get(LessonCategory, payload.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    quiz.title = payload.title.strip()
    quiz.slug = slugify(payload.slug or quiz.slug or payload.title)
    quiz.category_id = category.id
    quiz.updated_at = datetime.now(timezone.utc)
    _replace_questions(db, quiz, payload.questions)
    db.commit()
    db.refresh(quiz)
    return preview_quiz(quiz.id, _admin, db)


def _load_publish_validation(db: Session, quiz: Quiz) -> list[QuizQuestion]:
    questions = db.scalars(
        select(QuizQuestion)
        .where(QuizQuestion.quiz_id == quiz.id)
        .order_by(QuizQuestion.display_order)
    ).all()
    for question in questions:
        question.options = db.scalars(
            select(QuizOption).where(QuizOption.question_id == question.id)
        ).all()
    return list(questions)


@router.post("/{quiz_id}/publish", dependencies=[Depends(require_csrf)])
def publish_quiz(
    quiz_id: int,
    _admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    validate_for_publish(quiz, _load_publish_validation(db, quiz))
    quiz.status = "PUBLISHED"
    quiz.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(quiz)
    return preview_quiz(quiz.id, _admin, db)


@router.post("/{quiz_id}/unpublish", dependencies=[Depends(require_csrf)])
def unpublish_quiz(
    quiz_id: int,
    _admin: User = Depends(require_quiz_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    quiz.status = "DRAFT"
    quiz.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(quiz)
    return preview_quiz(quiz.id, _admin, db)
