"""Add verification reset and session assurance state."""

from alembic import op
import sqlalchemy as sa


revision = "0004_totp_admin_reset"
down_revision = "0003_login_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("totp_reenrollment_required", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("auth_sessions", sa.Column("second_factor_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table("security_audit_logs") as batch:
        batch.add_column(sa.Column("target_user_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_audit_target_user", "users", ["target_user_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    with op.batch_alter_table("security_audit_logs") as batch:
        batch.drop_constraint("fk_audit_target_user", type_="foreignkey")
        batch.drop_column("target_user_id")
    op.drop_column("auth_sessions", "second_factor_verified")
    op.drop_column("users", "totp_reenrollment_required")
