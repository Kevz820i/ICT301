"""Add shared authentication request limits."""

from alembic import op
import sqlalchemy as sa


revision = "0006_auth_request_limits"
down_revision = "0005_audit_event_details"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_request_limits",
        sa.Column("peer_ip", sa.String(length=45), primary_key=True),
        sa.Column("timestamps", sa.JSON(), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_auth_request_limits_last_seen", "auth_request_limits", ["last_seen"])


def downgrade() -> None:
    op.drop_index("ix_auth_request_limits_last_seen", table_name="auth_request_limits")
    op.drop_table("auth_request_limits")
