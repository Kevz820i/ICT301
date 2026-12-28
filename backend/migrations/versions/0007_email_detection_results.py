"""Add metadata-only email detection results."""

from alembic import op
import sqlalchemy as sa


revision = "0007_email_detection_results"
down_revision = "0006_auth_request_limits"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_detection_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("input_type", sa.String(length=20), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("warning_signs", sa.JSON(), nullable=False),
        sa.Column("result_source", sa.String(length=16), nullable=False),
    )
    op.create_index(
        "ix_email_detection_results_user_created_at",
        "email_detection_results",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_email_detection_results_user_created_at", table_name="email_detection_results")
    op.drop_table("email_detection_results")
