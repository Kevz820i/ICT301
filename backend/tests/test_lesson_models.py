from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError

from app import models
from app.config import settings
from app.database import Base


def test_lesson_migration_matches_metadata(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'learning-centre.db'}"
    monkeypatch.setattr(settings, "database_url", database_url)

    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            relevant_diffs = [
                diff for diff in compare_metadata(context, Base.metadata)
                if any(
                    table in repr(diff)
                    for table in ("lesson_categories", "lessons", "lesson_reads")
                )
            ]
            assert relevant_diffs == []

        inspector = inspect(engine)
        assert "lesson_categories" in inspector.get_table_names()
        assert "lessons" in inspector.get_table_names()
        assert "lesson_reads" in inspector.get_table_names()
    finally:
        engine.dispose()


def test_lesson_defaults_and_read_uniqueness(client):
    session_factory = client.app.state.testing_session
    with session_factory() as db:
        category = models.LessonCategory(name="Email scams", slug="email-scams")
        db.add(category)
        db.flush()
        lesson = models.Lesson(
            slug="fake-invoices",
            title="Spot fake invoices",
            category_id=category.id,
            summary="How to recognise invoice fraud.",
            body_sanitised="<p>Check the sender and payment details.</p>",
            tags=["fake-invoice"],
        )
        db.add(lesson)
        db.flush()

        user = models.User(
            email="lesson-reader@example.com",
            password_hash="unused",
            role="user",
        )
        db.add(user)
        db.flush()

        assert lesson.status == "DRAFT"
        assert lesson.reading_time_mins == 1
        db.add(models.LessonRead(user_id=user.id, lesson_id=lesson.id))
        db.commit()
        db.add(models.LessonRead(user_id=user.id, lesson_id=lesson.id))
        with pytest.raises(IntegrityError):
            db.commit()
