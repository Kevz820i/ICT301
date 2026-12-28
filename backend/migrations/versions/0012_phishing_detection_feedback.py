"""Add phishing detection feedback and comment tables."""

from alembic import op
import sqlalchemy as sa


revision = "0012_phishing_detection_feedback"
down_revision = "0011_detection_history_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "detection_feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "result_id",
            sa.Integer(),
            sa.ForeignKey("email_detection_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="SUBMITTED"),
        sa.Column("outcome", sa.String(length=32), nullable=True),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "reason IN ('SHOULD_BE_HIGHER', 'SHOULD_BE_LOWER', 'EXPLANATION_WRONG', 'OTHER')",
            name="ck_detection_feedback_reason",
        ),
        sa.CheckConstraint(
            "status IN ('SUBMITTED', 'IN_REVIEW', 'RESOLVED')",
            name="ck_detection_feedback_status",
        ),
        sa.CheckConstraint(
            "outcome IS NULL OR outcome IN ('CORRECTED', 'NO_CHANGE')",
            name="ck_detection_feedback_outcome",
        ),
    )
    op.create_index("ix_detection_feedback_user_id", "detection_feedback", ["user_id"])
    op.create_index("ix_detection_feedback_result_id", "detection_feedback", ["result_id"])
    op.create_index("ix_detection_feedback_status", "detection_feedback", ["status"])
    op.create_index("ix_detection_feedback_user_created", "detection_feedback", ["user_id", "created_at"])
    op.create_index("ix_detection_feedback_result_status", "detection_feedback", ["result_id", "status"])
    op.create_index(
        "uq_detection_feedback_one_open_per_result",
        "detection_feedback",
        ["result_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('SUBMITTED', 'IN_REVIEW')"),
        sqlite_where=sa.text("status IN ('SUBMITTED', 'IN_REVIEW')"),
    )

    op.create_table(
        "detection_feedback_comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "feedback_id",
            sa.Integer(),
            sa.ForeignKey("detection_feedback.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("text", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(text) <= 500", name="ck_detection_feedback_comments_text_length"),
    )
    op.create_index(
        "ix_detection_feedback_comments_feedback_id",
        "detection_feedback_comments",
        ["feedback_id"],
    )
    op.create_index(
        "ix_detection_feedback_comments_author_id",
        "detection_feedback_comments",
        ["author_id"],
    )
    op.create_index(
        "ix_detection_feedback_comments_feedback_created",
        "detection_feedback_comments",
        ["feedback_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_detection_feedback_comments_feedback_created",
        table_name="detection_feedback_comments",
    )
    op.drop_index(
        "ix_detection_feedback_comments_author_id",
        table_name="detection_feedback_comments",
    )
    op.drop_index(
        "ix_detection_feedback_comments_feedback_id",
        table_name="detection_feedback_comments",
    )
    op.drop_table("detection_feedback_comments")
    op.drop_index(
        "uq_detection_feedback_one_open_per_result",
        table_name="detection_feedback",
    )
    op.drop_index("ix_detection_feedback_result_status", table_name="detection_feedback")
    op.drop_index("ix_detection_feedback_user_created", table_name="detection_feedback")
    op.drop_index("ix_detection_feedback_status", table_name="detection_feedback")
    op.drop_index("ix_detection_feedback_result_id", table_name="detection_feedback")
    op.drop_index("ix_detection_feedback_user_id", table_name="detection_feedback")
    op.drop_table("detection_feedback")
