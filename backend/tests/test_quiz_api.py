from sqlalchemy import select

from app.config import settings
from app.models import (
    LessonCategory,
    Quiz,
    QuizAttempt,
    QuizOption,
    QuizQuestion,
    User,
)


PASSWORD = "Correct horse battery1!"


def register_and_login(client, email):
    assert client.post(
        "/auth/register",
        json={"name": "Quiz User", "email": email, "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": email, "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def add_quiz(client):
    with client.app.state.testing_session() as db:
        category = LessonCategory(name="Email scams", slug="email-scams")
        db.add(category)
        db.flush()
        quiz = Quiz(
            slug="email-safety",
            title="Email safety",
            category_id=category.id,
            status="PUBLISHED",
        )
        db.add(quiz)
        db.flush()
        question = QuizQuestion(
            quiz_id=quiz.id,
            display_order=1,
            question_type="MULTIPLE_CHOICE",
            question_text="What should you do with a suspicious invoice?",
            explanation="Verify through a known supplier channel.",
        )
        db.add(question)
        db.flush()
        db.add_all(
            [
                QuizOption(question_id=question.id, display_order=1, option_text="Ignore it", is_correct=False),
                QuizOption(question_id=question.id, display_order=2, option_text="Verify with the supplier", is_correct=True),
            ]
        )
        db.commit()
        return quiz.id


def test_quiz_list_detail_and_attempt_privacy(client):
    quiz_id = add_quiz(client)
    register_and_login(client, "quiz-owner@example.com")

    listed = client.get("/quizzes")
    assert listed.status_code == 200
    item = listed.json()["items"][0]
    assert item["question_count"] == 1
    assert item["category"]["slug"] == "email-scams"
    assert item["latest_score"] is None
    assert item["best_score"] is None

    detail = client.get(f"/quizzes/{quiz_id}")
    assert detail.status_code == 200
    payload = detail.text
    assert "is_correct" not in payload
    assert "Verify through a known supplier channel." not in payload
    assert "explanation" not in payload

    assert client.get(f"/quizzes/{quiz_id}/attempts").json()["items"] == []


def test_quiz_list_formats_percentage_and_unpublished_is_hidden(client):
    quiz_id = add_quiz(client)
    register_and_login(client, "quiz-owner@example.com")
    with client.app.state.testing_session() as db:
        quiz = db.get(Quiz, quiz_id)
        quiz.status = "PUBLISHED"
        user = db.scalar(select(User).where(User.email == "quiz-owner@example.com"))
        db.add_all(
            [
                QuizAttempt(user_id=user.id, quiz_id=quiz_id, score=6, total=8),
                QuizAttempt(user_id=user.id, quiz_id=quiz_id, score=7, total=8),
            ]
        )
        quiz_draft = Quiz(
            slug="hidden-draft",
            title="Hidden draft",
            category_id=quiz.category_id,
            status="DRAFT",
        )
        db.add(quiz_draft)
        db.commit()

    item = client.get("/quizzes").json()["items"][0]
    assert item["latest_score"] == "7 / 8 (88%)"
    assert item["best_score"] == "7 / 8 (88%)"
    assert "hidden-draft" not in [quiz["slug"] for quiz in client.get("/quizzes").json()["items"]]


def test_quiz_api_requires_authentication(client):
    assert client.get("/quizzes").status_code == 401
    assert client.get("/quizzes/1").status_code == 401
    assert client.get("/quizzes/1/attempts").status_code == 401


def test_submit_scores_and_owner_can_refresh_snapshot_review(client):
    quiz_id = add_quiz(client)
    csrf_token = register_and_login(client, "attempt-owner@example.com")

    with client.app.state.testing_session() as db:
        question = db.scalar(
            select(QuizQuestion).where(QuizQuestion.quiz_id == quiz_id)
        )
        option = db.scalars(
            select(QuizOption).where(QuizOption.question_id == question.id)
        ).all()
        wrong_id = next(item.id for item in option if not item.is_correct)
        correct_id = next(item.id for item in option if item.is_correct)

    wrong = client.post(
        f"/quizzes/{quiz_id}/attempts",
        json={"answers": [{"question_id": question.id, "option_id": wrong_id}]},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert wrong.status_code == 200
    assert wrong.json()["score"] == 0
    assert wrong.json()["score_label"] == "0 / 1 (0%)"
    assert wrong.json()["review"][0]["was_correct"] is False
    assert wrong.json()["review"][0]["correct_option_text"] == "Verify with the supplier"

    second = client.post(
        f"/quizzes/{quiz_id}/attempts",
        json={"answers": [{"question_id": question.id, "option_id": correct_id}]},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert second.status_code == 200
    assert second.json()["score"] == 1
    attempt_id = second.json()["id"]

    refresh = client.get(f"/quizzes/attempts/{attempt_id}")
    assert refresh.status_code == 200
    assert refresh.json()["review"][0]["question_text"] == "What should you do with a suspicious invoice?"
    assert refresh.json()["review"][0]["explanation"] == "Verify through a known supplier channel."

    other_csrf = register_and_login(client, "other-quiz-user@example.com")
    assert other_csrf
    assert client.get(f"/quizzes/attempts/{attempt_id}").status_code == 404


def test_deleting_question_keeps_attempt_snapshot_review(client):
    quiz_id = add_quiz(client)
    csrf_token = register_and_login(client, "snapshot-owner@example.com")

    with client.app.state.testing_session() as db:
        question = db.scalar(select(QuizQuestion).where(QuizQuestion.quiz_id == quiz_id))
        correct = db.scalar(
            select(QuizOption).where(
                QuizOption.question_id == question.id,
                QuizOption.is_correct.is_(True),
            )
        )
        question_id = question.id
        correct_id = correct.id

    submitted = client.post(
        f"/quizzes/{quiz_id}/attempts",
        json={"answers": [{"question_id": question_id, "option_id": correct_id}]},
        headers={"X-CSRF-Token": csrf_token},
    )
    attempt_id = submitted.json()["id"]

    with client.app.state.testing_session() as db:
        db.delete(db.get(QuizQuestion, question_id))
        db.commit()

    review = client.get(f"/quizzes/attempts/{attempt_id}")
    assert review.status_code == 200
    assert review.json()["review"][0]["question_text"] == "What should you do with a suspicious invoice?"
