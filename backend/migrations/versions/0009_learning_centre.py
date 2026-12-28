"""Add learning-centre lessons, categories, and read tracking."""

from alembic import op
import sqlalchemy as sa


revision = "0009_learning_centre"
down_revision = "0008_knowledge_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False, unique=True),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("lesson_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("body_sanitised", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("reading_time_mins", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT', 'PUBLISHED')", name="ck_lessons_status"),
        sa.CheckConstraint("reading_time_mins >= 1", name="ck_lessons_reading_time_mins"),
    )
    op.create_index("ix_lessons_category_id", "lessons", ["category_id"])
    op.create_index("ix_lessons_status", "lessons", ["status"])
    op.create_index("ix_lessons_author_id", "lessons", ["author_id"])
    op.create_index("ix_lessons_category_status", "lessons", ["category_id", "status"])

    op.create_table(
        "lesson_reads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "lesson_id", name="uq_lesson_reads_user_lesson"),
    )
    op.create_index("ix_lesson_reads_user_id", "lesson_reads", ["user_id"])
    op.create_index("ix_lesson_reads_lesson_id", "lesson_reads", ["lesson_id"])
    op.create_index("ix_lesson_reads_user_lesson", "lesson_reads", ["user_id", "lesson_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_reads_user_lesson", table_name="lesson_reads")
    op.drop_index("ix_lesson_reads_lesson_id", table_name="lesson_reads")
    op.drop_index("ix_lesson_reads_user_id", table_name="lesson_reads")
    op.drop_table("lesson_reads")
    op.drop_index("ix_lessons_category_status", table_name="lessons")
    op.drop_index("ix_lessons_author_id", table_name="lessons")
    op.drop_index("ix_lessons_status", table_name="lessons")
    op.drop_index("ix_lessons_category_id", table_name="lessons")
    op.drop_table("lessons")
    op.drop_table("lesson_categories")
