"""Add login throttling and security audit records."""

from alembic import op
import sqlalchemy as sa


revision = "0003_login_audit"
down_revision = "0002_profile_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "login_throttles",
        sa.Column("account_key", sa.String(length=64), primary_key=True),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "security_audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table("initial_administrator", sa.Column("id", sa.Integer(), primary_key=True))


def downgrade() -> None:
    op.drop_table("initial_administrator")
    op.drop_table("security_audit_logs")
    op.drop_table("login_throttles")
