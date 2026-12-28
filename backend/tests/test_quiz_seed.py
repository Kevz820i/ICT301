from sqlalchemy import select

from app.models import LessonCategory, Quiz, QuizOption, QuizQuestion
from scripts.seed_quizzes import QUIZZES, seed_quizzes


def test_seed_is_published_idempotent_and_fixed_order(client):
    session_factory = client.app.state.testing_session
    with session_factory() as db:
        db.add_all(
            [
                LessonCategory(name="Email scams", slug="email-scams"),
                LessonCategory(name="Fake websites", slug="fake-websites"),
            ]
        )
        db.commit()

        assert seed_quizzes(db) == {"quizzes_created": 2}
        assert seed_quizzes(db) == {"quizzes_created": 0}

        quizzes = db.scalars(select(Quiz).order_by(Quiz.slug)).all()
        assert {quiz.slug for quiz in quizzes} == {item["slug"] for item in QUIZZES}
        assert all(quiz.status == "PUBLISHED" for quiz in quizzes)

        for quiz in quizzes:
            questions = db.scalars(
                select(QuizQuestion)
                .where(QuizQuestion.quiz_id == quiz.id)
                .order_by(QuizQuestion.display_order)
            ).all()
            assert len(questions) == 5
            assert [question.display_order for question in questions] == [1, 2, 3, 4, 5]
            for question in questions:
                options = db.scalars(
                    select(QuizOption)
                    .where(QuizOption.question_id == question.id)
                    .order_by(QuizOption.display_order)
                ).all()
                assert [option.display_order for option in options] == list(range(1, len(options) + 1))
