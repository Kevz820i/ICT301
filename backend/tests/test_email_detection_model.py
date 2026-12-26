from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError

from app import models
from app.config import settings
from app.database import Base


def test_detection_result_migration_matches_metadata_and_cannot_store_email(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'migration.db'}"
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
                if "email_detection_results" in repr(diff)
            ]
            assert relevant_diffs == []

        columns = {column["name"] for column in inspect(engine).get_columns("email_detection_results")}
        assert columns == set(models.EmailDetectionResult.__table__.columns.keys())
        assert not columns.intersection(
            {"email_text", "email_preview", "sender", "reply_to", "subject", "links"}
        )

        with engine.begin() as connection:
            with pytest.raises(OperationalError):
                connection.execute(
                    text("INSERT INTO email_detection_results (email_text) VALUES (:payload)"),
                    {"payload": "x" * 20_001},
                )
    finally:
        engine.dispose()
