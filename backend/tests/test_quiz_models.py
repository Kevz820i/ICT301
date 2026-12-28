from pathlib import Path

from alembic import command
from alembic import config as alembic_config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app import models
from app.config import settings
from app.database import Base


QUIZ_TABLES = {
    "quizzes",
    "quiz_questions",
    "quiz_options",
    "quiz_attempts",
    "quiz_attempt_answers",
}


def test_quiz_migration_matches_metadata(tmp_path, monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'quizzes.db'}"
    monkeypatch.setattr(settings, "database_url", database_url)

    config = alembic_config.Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            relevant_diffs = [
                diff
                for diff in compare_metadata(context, Base.metadata)
                if any(table in repr(diff) for table in QUIZ_TABLES)
            ]
            assert relevant_diffs == []

        inspector = inspect(engine)
        assert QUIZ_TABLES <= set(inspector.get_table_names())

        answer_columns = {
            column["name"]: column
            for column in inspector.get_columns("quiz_attempt_answers")
        }
        assert answer_columns["question_id"]["nullable"] is True
        assert answer_columns["chosen_option_id"]["nullable"] is True

        question_foreign_keys = inspector.get_foreign_keys("quiz_attempt_answers")
        on_delete = {
            tuple(foreign_key["constrained_columns"])[0]: foreign_key["options"]["ondelete"]
            for foreign_key in question_foreign_keys
        }
        assert on_delete["question_id"] == "SET NULL"
        assert on_delete["chosen_option_id"] == "SET NULL"

        question_lesson_fks = inspector.get_foreign_keys("quiz_questions")
        lesson_fk = next(
            foreign_key
            for foreign_key in question_lesson_fks
            if foreign_key["constrained_columns"] == ["lesson_id"]
        )
        assert lesson_fk["options"]["ondelete"] == "SET NULL"

        question_unique_constraints = inspector.get_unique_constraints("quiz_questions")
        assert any(
            constraint["column_names"] == ["quiz_id", "display_order"]
            for constraint in question_unique_constraints
        )
    finally:
        engine.dispose()


def test_quiz_order_constraints_and_attempt_snapshot_survive_question_delete(client):
    session_factory = client.app.state.testing_session
    with session_factory() as db:
        category = models.LessonCategory(name="Email scams", slug="email-scams")
        db.add(category)
        db.flush()
        quiz = models.Quiz(
            slug="email-safety",
            title="Email safety",
            category_id=category.id,
        )
        db.add(quiz)
        db.flush()
        question = models.QuizQuestion(
            quiz_id=quiz.id,
            display_order=1,
            question_type="MULTIPLE_CHOICE",
            question_text="What is safest?",
            explanation="Verify before acting.",
        )
        db.add(question)
        db.flush()
        option = models.QuizOption(
            question_id=question.id,
            display_order=1,
            option_text="Check through a known channel",
            is_correct=True,
        )
        db.add(option)
        db.flush()

        user = models.User(
            email="quiz-owner@example.com",
            password_hash="unused",
            role="user",
        )
        db.add(user)
        db.flush()
        attempt = models.QuizAttempt(
            user_id=user.id,
            quiz_id=quiz.id,
            score=1,
            total=1,
        )
        db.add(attempt)
        db.flush()
        answer = models.QuizAttemptAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            chosen_option_id=option.id,
            was_correct=True,
            question_text_snapshot="What is safest?",
            options_snapshot=[
                {"id": option.id, "text": "Check through a known channel", "is_correct": True}
            ],
            chosen_option_text_snapshot="Check through a known channel",
            correct_option_text_snapshot="Check through a known channel",
            explanation_snapshot="Verify before acting.",
        )
        db.add(answer)
        db.commit()

        db.delete(question)
        db.commit()
        db.expire_all()

        saved_answer = db.get(models.QuizAttemptAnswer, answer.id)
        assert saved_answer is not None
        assert saved_answer.question_text_snapshot == "What is safest?"
        assert saved_answer.correct_option_text_snapshot == "Check through a known channel"
