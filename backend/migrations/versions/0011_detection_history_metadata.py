"""Add bounded metadata fields and indexes for phishing detection history."""

from alembic import op
import sqlalchemy as sa


revision = "0011_detection_history_metadata"
down_revision = "0010_cybersecurity_quizzes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "email_detection_results",
        sa.Column("subject_preview", sa.String(length=80), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column("sender_preview", sa.String(length=254), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column("address_preview", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column("findings", sa.JSON(), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column("advice", sa.Text(), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column("sources", sa.JSON(), nullable=True),
    )
    op.add_column(
        "email_detection_results",
        sa.Column(
            "ai_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.create_index(
        "ix_email_detection_results_user_risk_created",
        "email_detection_results",
        ["user_id", "risk_level", "created_at"],
    )
    op.create_index(
        "ix_email_detection_results_user_type_created",
        "email_detection_results",
        ["user_id", "input_type", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_email_detection_results_user_type_created",
        table_name="email_detection_results",
    )
    op.drop_index(
        "ix_email_detection_results_user_risk_created",
        table_name="email_detection_results",
    )
    op.drop_column("email_detection_results", "ai_completed")
    op.drop_column("email_detection_results", "sources")
    op.drop_column("email_detection_results", "advice")
    op.drop_column("email_detection_results", "findings")
    op.drop_column("email_detection_results", "address_preview")
    op.drop_column("email_detection_results", "sender_preview")
    op.drop_column("email_detection_results", "subject_preview")
