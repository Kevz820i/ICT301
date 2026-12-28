from sqlalchemy import select

from app.config import settings
from app.models import Lesson, LessonCategory, LessonRead, User


PASSWORD = "Correct horse battery1!"


def register_and_login(client):
    assert client.post(
        "/auth/register",
        json={"name": "Learning User", "email": "learning@example.com", "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login",
        json={"email": "learning@example.com", "password": PASSWORD},
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def add_lessons(client):
    with client.app.state.testing_session() as db:
        email = LessonCategory(name="Email scams", slug="email-scams")
        web = LessonCategory(name="Fake websites", slug="fake-websites")
        db.add_all([email, web])
        db.flush()
        published = Lesson(
            slug="fake-invoices",
            title="Spot fake invoices",
            category_id=email.id,
            summary="Check invoice requests carefully.",
            body_sanitised="<p>Call the supplier using a known number.</p>",
            status="PUBLISHED",
            tags=["fake-invoice", "email-domain"],
            reading_time_mins=3,
        )
        draft = Lesson(
            slug="draft-web-lesson",
            title="Draft web lesson",
            category_id=web.id,
            summary="Not published yet.",
            body_sanitised="<p>Draft body.</p>",
            status="DRAFT",
            tags=["look-alike-domain"],
            reading_time_mins=1,
        )
        db.add_all([published, draft])
        db.commit()
        return published.id, draft.id


def test_published_list_filters_and_hides_drafts(client):
    register_and_login(client)
    published_id, draft_id = add_lessons(client)

    response = client.get("/lessons")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [published_id]
    assert all(item["read"] is False for item in response.json()["items"])

    filtered = client.get("/lessons?category=email-scams")
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()["items"]] == [published_id]

    empty = client.get("/lessons?category=fake-websites")
    assert empty.status_code == 200
    assert empty.json()["items"] == []

    assert client.get(f"/lessons/{published_id}").status_code == 200
    assert client.get(f"/lessons/{draft_id}").status_code == 404
    assert "Draft body" not in client.get(f"/lessons/{draft_id}").text


def test_mark_read_is_idempotent_and_updates_read_tick(client):
    csrf_token = register_and_login(client)
    published_id, _ = add_lessons(client)

    first = client.post(
        f"/lessons/{published_id}/read",
        headers={"X-CSRF-Token": csrf_token},
    )
    second = client.post(
        f"/lessons/{published_id}/read",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert first.status_code == 200
    assert second.status_code == 200

    listed = client.get("/lessons").json()["items"]
    assert listed[0]["read"] is True

    with client.app.state.testing_session() as db:
        user = db.scalar(select(User).where(User.email == "learning@example.com"))
        assert db.scalar(
            select(LessonRead.id).where(
                LessonRead.user_id == user.id,
                LessonRead.lesson_id == published_id,
            )
        ) is not None
        assert db.query(LessonRead).filter_by(
            user_id=user.id,
            lesson_id=published_id,
        ).count() == 1


def test_related_returns_only_published_tag_matches(client):
    register_and_login(client)
    published_id, _ = add_lessons(client)

    matched = client.get("/lessons/related?tag=email-domain")
    assert matched.status_code == 200
    assert [item["id"] for item in matched.json()["items"]] == [published_id]

    missing = client.get("/lessons/related?tag=look-alike-domain")
    assert missing.status_code == 200
    assert missing.json()["items"] == []


def test_lesson_api_requires_authentication(client):
    assert client.get("/lessons").status_code == 401
    assert client.get("/lessons/1").status_code == 401
    assert client.post("/lessons/1/read").status_code == 401
    assert client.get("/lessons/related?tag=fake-invoice").status_code == 401
