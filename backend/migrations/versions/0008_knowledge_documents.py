"""Add knowledge documents and structured audit details."""

from alembic import op
import sqlalchemy as sa


revision = "0008_knowledge_documents"
down_revision = "0007_email_detection_results"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("security_audit_logs", sa.Column("details", sa.JSON(), nullable=True))
    op.create_table(
        "knowledge_documents",
        sa.Column("doc_id", sa.String(length=36), primary_key=True),
        sa.Column(
            "uploaded_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("publisher", sa.String(length=255), nullable=False),
        sa.Column("s3_object_key", sa.String(length=512), nullable=False, unique=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False, unique=True),
        sa.Column("sync_status", sa.String(length=16), nullable=False, server_default="WAITING"),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("provider_job_id", sa.String(length=255), nullable=True),
        sa.Column("failure_detail", sa.String(length=512), nullable=True),
        sa.CheckConstraint(
            "file_size_bytes > 0 AND file_size_bytes <= 10000000",
            name="ck_knowledge_documents_file_size_bytes",
        ),
        sa.CheckConstraint(
            "sync_status IN ('WAITING', 'PROCESSING', 'READY', 'FAILED')",
            name="ck_knowledge_documents_sync_status",
        ),
    )
    op.create_index("ix_knowledge_documents_uploaded_by", "knowledge_documents", ["uploaded_by"])
    op.create_index("ix_knowledge_documents_sync_status", "knowledge_documents", ["sync_status"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_documents_sync_status", table_name="knowledge_documents")
    op.drop_index("ix_knowledge_documents_uploaded_by", table_name="knowledge_documents")
    op.drop_table("knowledge_documents")
    op.drop_column("security_audit_logs", "details")
