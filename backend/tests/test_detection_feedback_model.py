from pathlib import Path

from alembic import command
from alembic import config as alembic_config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app import models
from app.config import settings
from app.database import Base


def test_feedback_migration_matches_model_and_has_one_head(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'detection-feedback.db'}"
    monkeypatch.setattr(settings, "database_url", database_url)

    config = alembic_config.Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            relevant_diffs = [
                diff
                for diff in compare_metadata(context, Base.metadata)
                if any(
                    table in repr(diff)
                    for table in ("detection_feedback", "detection_feedback_comments")
                )
            ]
            assert relevant_diffs == []

        inspector = inspect(engine)
        assert "detection_feedback" in inspector.get_table_names()
        assert "detection_feedback_comments" in inspector.get_table_names()
        feedback_columns = {
            column["name"]: column
            for column in inspector.get_columns("detection_feedback")
        }
        assert "reason" in feedback_columns
        assert "status" in feedback_columns
        assert "outcome" in feedback_columns
        assert "admin_note" in feedback_columns
        assert "resolved_at" in feedback_columns

        comment_columns = {
            column["name"]: column
            for column in inspector.get_columns("detection_feedback_comments")
        }
        assert comment_columns["text"]["type"].length == 500

        feedback_indexes = {
            index["name"]
            for index in inspector.get_indexes("detection_feedback")
        }
        assert "uq_detection_feedback_one_open_per_result" in feedback_indexes
    finally:
        engine.dispose()
