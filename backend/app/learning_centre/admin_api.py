import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_csrf
from app.database import get_db
from app.learning_centre_content import (
    LessonValidationError,
    estimate_reading_time,
    sanitize_lesson_body,
)
from app.models import Lesson, LessonCategory, User


router = APIRouter(prefix="/admin/lessons", tags=["learning-centre-admin"])


class CategoryPayload(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class LessonPayload(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    category_id: int = Field(gt=0)
    summary: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)


def require_lesson_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )
    return user


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    if not slug:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="A valid name is required.")
    return slug[:100]


def _category_response(category: LessonCategory) -> dict[str, object]:
    return {"id": category.id, "name": category.name, "slug": category.slug}


def _lesson_response(lesson: Lesson, category: LessonCategory, *, include_body: bool = True) -> dict[str, object]:
    result: dict[str, object] = {
        "id": lesson.id,
        "slug": lesson.slug,
        "title": lesson.title,
        "category": _category_response(category),
        "summary": lesson.summary,
        "status": lesson.status,
        "reading_time_mins": lesson.reading_time_mins,
        "updated_at": lesson.updated_at,
        "tags": list(lesson.tags or []),
    }
    if include_body:
        result["body"] = lesson.body_sanitised
    return result


@router.get("/categories")
def list_categories(
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    categories = db.scalars(select(LessonCategory).order_by(LessonCategory.name)).all()
    return {"items": [_category_response(category) for category in categories]}


@router.post("/categories", dependencies=[Depends(require_csrf)])
def create_category(
    payload: CategoryPayload,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    name = payload.name.strip()
    slug = _slug(name)
    category = LessonCategory(name=name, slug=slug)
    db.add(category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category already exists.") from error
    db.refresh(category)
    return _category_response(category)


@router.patch("/categories/{category_id}", dependencies=[Depends(require_csrf)])
def edit_category(
    category_id: int,
    payload: CategoryPayload,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    category = db.get(LessonCategory, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    category.name = payload.name.strip()
    category.slug = _slug(category.name)
    category.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category already exists.") from error
    db.refresh(category)
    return _category_response(category)


@router.delete("/categories/{category_id}", dependencies=[Depends(require_csrf)])
def remove_category(
    category_id: int,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    category = db.get(LessonCategory, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    used = db.scalar(select(Lesson.id).where(Lesson.category_id == category_id).limit(1))
    if used is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reassign or remove lessons before deleting this category.",
        )
    db.delete(category)
    db.commit()
    return {"status": "removed"}


@router.get("")
def list_lessons(
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .order_by(Lesson.updated_at.desc(), Lesson.id)
    ).all()
    return {"items": [_lesson_response(lesson, category) for lesson, category in rows]}


def _unique_lesson_slug(db: Session, title: str, *, lesson_id: int | None = None) -> str:
    base = _slug(title)
    candidate = base
    suffix = 2
    while True:
        statement = select(Lesson.id).where(Lesson.slug == candidate)
        if lesson_id is not None:
            statement = statement.where(Lesson.id != lesson_id)
        if db.scalar(statement.limit(1)) is None:
            return candidate
        candidate = f"{base[:96]}-{suffix}"
        suffix += 1


def _sanitize_payload(payload: LessonPayload) -> tuple[str, int]:
    try:
        body = sanitize_lesson_body(payload.body)
    except LessonValidationError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)) from error
    return body, estimate_reading_time(body)


@router.post("", dependencies=[Depends(require_csrf)])
def create_lesson(
    payload: LessonPayload,
    admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    category = db.get(LessonCategory, payload.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    body, reading_time = _sanitize_payload(payload)
    lesson = Lesson(
        slug=_unique_lesson_slug(db, payload.title),
        title=payload.title.strip(),
        category_id=category.id,
        summary=payload.summary.strip(),
        body_sanitised=body,
        status="DRAFT",
        author_id=admin.id,
        tags=[tag.strip() for tag in payload.tags if tag.strip()],
        reading_time_mins=reading_time,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return _lesson_response(lesson, category)


@router.get("/{lesson_id}")
def preview_lesson(
    lesson_id: int,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.id == lesson_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    lesson, category = row
    return _lesson_response(lesson, category)


@router.patch("/{lesson_id}", dependencies=[Depends(require_csrf)])
def edit_lesson(
    lesson_id: int,
    payload: LessonPayload,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    category = db.get(LessonCategory, payload.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    body, reading_time = _sanitize_payload(payload)
    lesson.title = payload.title.strip()
    lesson.category_id = category.id
    lesson.summary = payload.summary.strip()
    lesson.body_sanitised = body
    lesson.tags = [tag.strip() for tag in payload.tags if tag.strip()]
    lesson.reading_time_mins = reading_time
    lesson.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lesson)
    return _lesson_response(lesson, category)


@router.post("/{lesson_id}/publish", dependencies=[Depends(require_csrf)])
def publish_lesson(
    lesson_id: int,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.id == lesson_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    lesson, category = row
    lesson.status = "PUBLISHED"
    lesson.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lesson)
    return _lesson_response(lesson, category)


@router.post("/{lesson_id}/unpublish", dependencies=[Depends(require_csrf)])
def unpublish_lesson(
    lesson_id: int,
    _admin: User = Depends(require_lesson_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.id == lesson_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    lesson, category = row
    lesson.status = "DRAFT"
    lesson.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lesson)
    return _lesson_response(lesson, category)
