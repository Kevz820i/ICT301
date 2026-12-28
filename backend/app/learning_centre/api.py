from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_csrf
from app.database import get_db
from app.models import Lesson, LessonCategory, LessonRead, User


router = APIRouter(prefix="/lessons", tags=["learning-centre"])


def _lesson_response(
    lesson: Lesson,
    category: LessonCategory,
    *,
    read: bool = False,
    include_body: bool = False,
) -> dict[str, object]:
    result: dict[str, object] = {
        "id": lesson.id,
        "slug": lesson.slug,
        "title": lesson.title,
        "category": {"id": category.id, "name": category.name, "slug": category.slug},
        "summary": lesson.summary,
        "reading_time_mins": lesson.reading_time_mins,
        "updated_at": lesson.updated_at,
        "read": read,
        "tags": list(lesson.tags or []),
    }
    if include_body:
        result["body"] = lesson.body_sanitised
    return result


@router.get("/related")
def related_lessons(
    tag: str = Query(default=""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    normalized_tag = tag.strip().casefold()
    rows = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.status == "PUBLISHED")
        .order_by(Lesson.updated_at.desc(), Lesson.id)
    ).all()
    read_lesson_ids = {
        lesson_id
        for lesson_id in db.scalars(
            select(LessonRead.lesson_id).where(LessonRead.user_id == user.id)
        )
    }
    items = [
        _lesson_response(lesson, category, read=lesson.id in read_lesson_ids)
        for lesson, category in rows
        if normalized_tag
        and normalized_tag in {str(item).strip().casefold() for item in (lesson.tags or [])}
    ]
    return {"items": items}


@router.get("")
def list_published_lessons(
    category: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    statement = (
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.status == "PUBLISHED")
        .order_by(Lesson.updated_at.desc(), Lesson.id)
    )
    if category:
        statement = statement.where(LessonCategory.slug == category.strip().casefold())
    rows = db.execute(statement).all()
    read_lesson_ids = {
        lesson_id
        for lesson_id in db.scalars(
            select(LessonRead.lesson_id).where(LessonRead.user_id == user.id)
        )
    }
    return {
        "items": [
            _lesson_response(lesson, lesson_category, read=lesson.id in read_lesson_ids)
            for lesson, lesson_category in rows
        ]
    }


@router.get("/{lesson_id}")
def get_published_lesson(
    lesson_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    row = db.execute(
        select(Lesson, LessonCategory)
        .join(LessonCategory, Lesson.category_id == LessonCategory.id)
        .where(Lesson.id == lesson_id, Lesson.status == "PUBLISHED")
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")
    lesson, category = row
    read = (
        db.scalar(
            select(LessonRead.id).where(
                LessonRead.user_id == user.id,
                LessonRead.lesson_id == lesson.id,
            )
        )
        is not None
    )
    return _lesson_response(lesson, category, read=read, include_body=True)


@router.post("/{lesson_id}/read", dependencies=[Depends(require_csrf)])
def mark_lesson_read(
    lesson_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    lesson = db.scalar(
        select(Lesson).where(Lesson.id == lesson_id, Lesson.status == "PUBLISHED")
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")

    existing = db.scalar(
        select(LessonRead.id).where(
            LessonRead.user_id == user.id,
            LessonRead.lesson_id == lesson.id,
        )
    )
    if existing is None:
        db.add(LessonRead(user_id=user.id, lesson_id=lesson.id))
        db.commit()
    return {"lesson_id": lesson.id, "read": True}
