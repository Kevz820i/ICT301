from sqlalchemy import select

from app.models import Lesson, LessonCategory
from scripts.seed_lessons import CATEGORIES, LESSONS, seed_learning_centre


def test_seed_creates_categories_and_five_published_lessons(client):
    session_factory = client.app.state.testing_session
    with session_factory() as db:
        result = seed_learning_centre(db)
        assert result == {"categories_created": 5, "lessons_created": 5}

        categories = db.scalars(select(LessonCategory).order_by(LessonCategory.name)).all()
        assert {category.name for category in categories} == {name for name, _ in CATEGORIES}

        lessons = db.scalars(select(Lesson).order_by(Lesson.slug)).all()
        assert len(lessons) == 5
        assert {lesson.slug for lesson in lessons} == {item["slug"] for item in LESSONS}
        assert all(lesson.status == "PUBLISHED" for lesson in lessons)
        assert all(3 <= lesson.reading_time_mins <= 5 for lesson in lessons)

        rerun = seed_learning_centre(db)
        assert rerun == {"categories_created": 0, "lessons_created": 0}
        assert db.query(Lesson).count() == 5
