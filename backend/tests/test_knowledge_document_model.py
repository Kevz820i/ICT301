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


def test_knowledge_document_migration_matches_model(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'knowledge-documents.db'}"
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
                if any(table in repr(diff) for table in ("knowledge_documents", "security_audit_logs"))
            ]
            assert relevant_diffs == []

        inspector = inspect(engine)
        assert {column["name"] for column in inspector.get_columns("knowledge_documents")} == set(
            models.KnowledgeDocument.__table__.columns.keys()
        )
        assert "details" in {column["name"] for column in inspector.get_columns("security_audit_logs")}
    finally:
        engine.dispose()


def test_knowledge_document_defaults_and_database_constraints(client):
    session_factory = client.app.state.testing_session
    with session_factory() as db:
        document = models.KnowledgeDocument(
            doc_id="document-1",
            title="Public guidance",
            publisher="Example publisher",
            s3_object_key="documents/document-1",
            file_size_bytes=1,
            content_sha256="a" * 64,
        )
        db.add(document)
        db.commit()
        assert document.sync_status == "WAITING"
        assert document.uploaded_at is not None

        invalid_size = models.KnowledgeDocument(
            doc_id="document-2",
            title="Invalid size",
            publisher="Example publisher",
            s3_object_key="documents/document-2",
            file_size_bytes=10_000_001,
            content_sha256="b" * 64,
        )
        db.add(invalid_size)
        with pytest.raises(IntegrityError):
            db.commit()
