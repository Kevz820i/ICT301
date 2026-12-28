import pyotp
from sqlalchemy import select
from uuid import uuid4

from app.config import settings
from app.models import LessonCategory, Quiz, QuizOption, QuizQuestion, User
from app.security import encrypt_totp_secret, hash_password


PASSWORD = "Correct horse battery1!"


def sign_in_admin(client):
    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        db.add(
            User(
                name="Quiz Admin",
                email="quiz-admin@example.com",
                role="admin",
                password_hash=hash_password(PASSWORD),
                totp_enabled=True,
                totp_secret_encrypted=encrypt_totp_secret(secret),
            )
        )
        db.commit()
    assert client.post(
        "/auth/login",
        json={"email": "quiz-admin@example.com", "password": PASSWORD},
    ).json()["status"] == "requires_totp"
    assert client.post(
        "/auth/totp/verify",
        json={"code": pyotp.TOTP(secret).now()},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def register_standard(client):
    assert client.post(
        "/auth/register",
        json={"name": "Standard", "email": "standard-quiz@example.com", "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": "standard-quiz@example.com", "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def make_quiz(client, question_count, *, correct_counts=None, option_counts=None):
    with client.app.state.testing_session() as db:
        category = db.scalar(select(LessonCategory))
        if category is None:
            category = LessonCategory(name="Email scams", slug="email-scams")
            db.add(category)
            db.flush()
        quiz = Quiz(
            slug=f"validation-{question_count}-{uuid4().hex[:8]}",
            title="Validation quiz",
            category_id=category.id,
            status="DRAFT",
        )
        db.add(quiz)
        db.flush()
        for index in range(1, question_count + 1):
            question_type = "TRUE_FALSE" if index == 1 else "MULTIPLE_CHOICE"
            question = QuizQuestion(
                quiz_id=quiz.id,
                display_order=index,
                question_type=question_type,
                question_text=f"Question {index}",
                explanation="This is the explanation.",
            )
            db.add(question)
            db.flush()
            option_count = (option_counts or {}).get(index, 2 if question_type == "TRUE_FALSE" else 2)
            correct_count = (correct_counts or {}).get(index, 1)
            for option_index in range(1, option_count + 1):
                db.add(
                    QuizOption(
                        question_id=question.id,
                        display_order=option_index,
                        option_text=f"Option {option_index}",
                        is_correct=option_index <= correct_count,
                    )
                )
        db.commit()
        return quiz.id


def test_standard_user_refused_admin_list_and_preview(client):
    csrf_token = register_standard(client)
    assert client.get("/admin/quizzes").status_code == 403
    assert client.post(
        "/admin/quizzes",
        json={"title": "Quiz", "category_id": 1, "questions": []},
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 403


def test_admin_list_and_preview_hide_answers(client):
    csrf_token = sign_in_admin(client)
    quiz_id = make_quiz(client, 5)

    listed = client.get("/admin/quizzes")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["status"] == "DRAFT"

    preview = client.get(f"/admin/quizzes/{quiz_id}")
    assert preview.status_code == 200
    assert preview.text.count("question_text") == 5
    assert "is_correct" not in preview.text
    assert "explanation" not in preview.text


def test_publish_question_count_boundaries(client):
    csrf_token = sign_in_admin(client)
    for count, expected in [(4, 422), (5, 200), (10, 200), (11, 422)]:
        quiz_id = make_quiz(client, count)
        response = client.post(
            f"/admin/quizzes/{quiz_id}/publish",
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == expected


def test_publish_rejects_correct_option_and_option_boundaries(client):
    csrf_token = sign_in_admin(client)

    zero_correct = make_quiz(client, 5, correct_counts={1: 0})
    assert client.post(
        f"/admin/quizzes/{zero_correct}/publish",
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 422

    two_correct = make_quiz(client, 5, correct_counts={1: 2})
    assert client.post(
        f"/admin/quizzes/{two_correct}/publish",
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 422

    mc_one_option = make_quiz(client, 5, option_counts={2: 1, 3: 1})
    assert client.post(
        f"/admin/quizzes/{mc_one_option}/publish",
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 422
