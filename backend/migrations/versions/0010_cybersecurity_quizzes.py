"""Add cybersecurity awareness quizzes and attempt snapshots."""

from alembic import op
import sqlalchemy as sa


revision = "0010_cybersecurity_quizzes"
down_revision = "0009_learning_centre"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "quizzes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=100), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("lesson_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="DRAFT"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT', 'PUBLISHED')", name="ck_quizzes_status"),
    )
    op.create_index("ix_quizzes_category_id", "quizzes", ["category_id"])
    op.create_index("ix_quizzes_status", "quizzes", ["status"])
    op.create_index("ix_quizzes_category_status", "quizzes", ["category_id", "status"])

    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("quiz_id", sa.Integer(), sa.ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("question_type", sa.String(length=20), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True),
        sa.CheckConstraint("display_order >= 1", name="ck_quiz_questions_display_order"),
        sa.CheckConstraint(
            "question_type IN ('MULTIPLE_CHOICE', 'TRUE_FALSE')",
            name="ck_quiz_questions_question_type",
        ),
        sa.UniqueConstraint("quiz_id", "display_order", name="uq_quiz_questions_quiz_order"),
    )
    op.create_index("ix_quiz_questions_quiz_id", "quiz_questions", ["quiz_id"])
    op.create_index("ix_quiz_questions_lesson_id", "quiz_questions", ["lesson_id"])

    op.create_table(
        "quiz_options",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("option_text", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.CheckConstraint("display_order >= 1", name="ck_quiz_options_display_order"),
        sa.UniqueConstraint("question_id", "display_order", name="uq_quiz_options_question_order"),
    )
    op.create_index("ix_quiz_options_question_id", "quiz_options", ["question_id"])

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quiz_id", sa.Integer(), sa.ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("score >= 0", name="ck_quiz_attempts_score"),
        sa.CheckConstraint("total >= 1", name="ck_quiz_attempts_total"),
        sa.CheckConstraint("score <= total", name="ck_quiz_attempts_score_total"),
    )
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"])
    op.create_index("ix_quiz_attempts_quiz_id", "quiz_attempts", ["quiz_id"])
    op.create_index(
        "ix_quiz_attempts_user_quiz_submitted",
        "quiz_attempts",
        ["user_id", "quiz_id", "submitted_at"],
    )

    op.create_table(
        "quiz_attempt_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("attempt_id", sa.Integer(), sa.ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Integer(), sa.ForeignKey("quiz_questions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("chosen_option_id", sa.Integer(), sa.ForeignKey("quiz_options.id", ondelete="SET NULL"), nullable=True),
        sa.Column("was_correct", sa.Boolean(), nullable=False),
        sa.Column("question_text_snapshot", sa.Text(), nullable=False),
        sa.Column("options_snapshot", sa.JSON(), nullable=False),
        sa.Column("chosen_option_text_snapshot", sa.Text(), nullable=False),
        sa.Column("correct_option_text_snapshot", sa.Text(), nullable=False),
        sa.Column("explanation_snapshot", sa.Text(), nullable=False),
        sa.Column("lesson_id_snapshot", sa.Integer(), nullable=True),
        sa.Column("lesson_slug_snapshot", sa.String(length=100), nullable=True),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_quiz_attempt_answers_attempt_question"),
    )
    op.create_index("ix_quiz_attempt_answers_attempt_id", "quiz_attempt_answers", ["attempt_id"])
    op.create_index("ix_quiz_attempt_answers_question_id", "quiz_attempt_answers", ["question_id"])
    op.create_index("ix_quiz_attempt_answers_chosen_option_id", "quiz_attempt_answers", ["chosen_option_id"])


def downgrade() -> None:
    op.drop_index("ix_quiz_attempt_answers_chosen_option_id", table_name="quiz_attempt_answers")
    op.drop_index("ix_quiz_attempt_answers_question_id", table_name="quiz_attempt_answers")
    op.drop_index("ix_quiz_attempt_answers_attempt_id", table_name="quiz_attempt_answers")
    op.drop_table("quiz_attempt_answers")
    op.drop_index("ix_quiz_attempts_user_quiz_submitted", table_name="quiz_attempts")
    op.drop_index("ix_quiz_attempts_quiz_id", table_name="quiz_attempts")
    op.drop_index("ix_quiz_attempts_user_id", table_name="quiz_attempts")
    op.drop_table("quiz_attempts")
    op.drop_index("ix_quiz_options_question_id", table_name="quiz_options")
    op.drop_table("quiz_options")
    op.drop_index("ix_quiz_questions_lesson_id", table_name="quiz_questions")
    op.drop_index("ix_quiz_questions_quiz_id", table_name="quiz_questions")
    op.drop_table("quiz_questions")
    op.drop_index("ix_quizzes_category_status", table_name="quizzes")
    op.drop_index("ix_quizzes_status", table_name="quizzes")
    op.drop_index("ix_quizzes_category_id", table_name="quizzes")
    op.drop_table("quizzes")
