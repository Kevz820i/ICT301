"""Add PRD-019 audit event details."""

from alembic import op
import sqlalchemy as sa


revision = "0005_audit_event_details"
down_revision = "0004_totp_admin_reset"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("security_audit_logs", sa.Column("outcome", sa.String(length=16), nullable=False, server_default="unknown"))
    op.add_column("security_audit_logs", sa.Column("reason", sa.String(length=64), nullable=True))
    op.add_column("security_audit_logs", sa.Column("ip_address", sa.String(length=45), nullable=True))


def downgrade() -> None:
    op.drop_column("security_audit_logs", "ip_address")
    op.drop_column("security_audit_logs", "reason")
    op.drop_column("security_audit_logs", "outcome")
