from pathlib import Path

from alembic import command
from alembic import config as alembic_config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app import models
from app.config import settings
from app.database import Base


def test_detection_history_migration_matches_model_and_has_one_head(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'detection-history.db'}"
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
                if "email_detection_results" in repr(diff)
            ]
            assert relevant_diffs == []

        inspector = inspect(engine)
        columns = {
            column["name"]: column
            for column in inspector.get_columns("email_detection_results")
        }
        assert "subject_preview" in columns
        assert "sender_preview" in columns
        assert "address_preview" in columns
        assert "findings" in columns
        assert "advice" in columns
        assert "sources" in columns
        assert "ai_completed" in columns
        assert columns["subject_preview"]["type"].length == 80
        assert columns["address_preview"]["type"].length == 200

        index_names = {
            index["name"]
            for index in inspector.get_indexes("email_detection_results")
        }
        assert {
            "ix_email_detection_results_user_created_at",
            "ix_email_detection_results_user_risk_created",
            "ix_email_detection_results_user_type_created",
        } <= index_names
        assert not any(
            "combined" in name
            for name in index_names
        )
    finally:
        engine.dispose()
