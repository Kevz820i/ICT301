"""Add user profile and last sign-in fields."""

from alembic import op
import sqlalchemy as sa


revision = "0002_profile_fields"
down_revision = "0001_auth_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("name", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("last_sign_in_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "last_sign_in_at")
    op.drop_column("users", "name")
