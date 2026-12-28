import pyotp

from app.config import settings
from app.models import Lesson, LessonCategory, User
from app.security import encrypt_totp_secret, hash_password


PASSWORD = "Correct horse battery1!"


def register_standard_user(client, email="standard@example.com"):
    assert client.post(
        "/auth/register",
        json={"name": "Standard User", "email": email, "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": email, "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def log_in_existing_admin(client, secret):
    with client.app.state.testing_session() as db:
        admin = db.query(User).filter_by(email="lesson-admin@example.com").one()
        admin.last_totp_step = None
        db.commit()
    assert client.post(
        "/auth/login",
        json={"email": "lesson-admin@example.com", "password": PASSWORD},
    ).json()["status"] == "requires_totp"
    assert client.post(
        "/auth/totp/verify",
        json={"code": pyotp.TOTP(secret).now()},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def sign_in_admin(client):
    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        admin = User(
            name="Lesson Admin",
            email="lesson-admin@example.com",
            role="admin",
            password_hash=hash_password(PASSWORD),
            totp_enabled=True,
            totp_secret_encrypted=encrypt_totp_secret(secret),
        )
        db.add(admin)
        db.commit()
    assert client.post(
        "/auth/login",
        json={"email": "lesson-admin@example.com", "password": PASSWORD},
    ).json()["status"] == "requires_totp"
    assert client.post(
        "/auth/totp/verify",
        json={"code": pyotp.TOTP(secret).now()},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name), secret


def test_standard_user_is_refused_admin_lesson_management(client):
    csrf_token = register_standard_user(client)
    response = client.post(
        "/admin/lessons/categories",
        json={"name": "Email scams"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 403


def test_admin_creates_draft_previews_publishes_and_unpublishes(client):
    csrf_token, admin_secret = sign_in_admin(client)

    category = client.post(
        "/admin/lessons/categories",
        json={"name": "Email scams"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert category.status_code == 200
    category_id = category.json()["id"]

    lesson = client.post(
        "/admin/lessons",
        json={
            "title": "Spot fake invoices",
            "category_id": category_id,
            "summary": "Check an invoice before paying.",
            "body": "<h2>Pause and verify</h2><p>Call the supplier.</p>",
            "tags": ["fake-invoice"],
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert lesson.status_code == 200
    lesson_id = lesson.json()["id"]
    assert lesson.json()["status"] == "DRAFT"

    preview = client.get(f"/admin/lessons/{lesson_id}")
    assert preview.status_code == 200
    assert preview.json()["status"] == "DRAFT"
    assert "<h2>Pause and verify</h2>" in preview.json()["body"]

    standard_csrf = register_standard_user(client)
    assert client.get("/lessons").json()["items"] == []
    assert client.get(f"/lessons/{lesson_id}").status_code == 404
    assert standard_csrf

    csrf_token = log_in_existing_admin(client, admin_secret)
    published = client.post(
        f"/admin/lessons/{lesson_id}/publish",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert published.status_code == 200
    assert published.json()["status"] == "PUBLISHED"
    standard_csrf = register_standard_user(client, email="published-reader@example.com")
    assert standard_csrf
    assert [item["id"] for item in client.get("/lessons").json()["items"]] == [lesson_id]

    csrf_token = log_in_existing_admin(client, admin_secret)
    unpublished = client.post(
        f"/admin/lessons/{lesson_id}/unpublish",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "DRAFT"
    standard_csrf = register_standard_user(client, email="unpublished-reader@example.com")
    assert standard_csrf
    assert client.get("/lessons").json()["items"] == []


def test_category_remove_is_refused_when_lessons_exist(client):
    csrf_token, _ = sign_in_admin(client)
    category = client.post(
        "/admin/lessons/categories",
        json={"name": "Fake websites"},
        headers={"X-CSRF-Token": csrf_token},
    ).json()

    lesson = client.post(
        "/admin/lessons",
        json={
            "title": "Check a web address",
            "category_id": category["id"],
            "summary": "Inspect domains.",
            "body": "<p>Compare the domain carefully.</p>",
            "tags": ["look-alike-domain"],
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert lesson.status_code == 200

    remove = client.delete(
        f"/admin/lessons/categories/{category['id']}",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert remove.status_code == 409
    assert "Reassign" in remove.text

    with client.app.state.testing_session() as db:
        assert db.get(LessonCategory, category["id"]) is not None
        assert db.scalar(
            Lesson.__table__.select().with_only_columns(Lesson.id).limit(1)
        ) is not None
