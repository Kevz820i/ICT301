from pathlib import Path

import pyotp
from sqlalchemy import select

from app.config import settings
from app.knowledge_base.local import LocalKnowledgeBaseProvider
from app.models import KnowledgeDocument, SecurityAuditLog, User
from app.security import encrypt_totp_secret, hash_password


PASSWORD = "Correct horse battery1!"
PUBLIC_TEXT = b"Public cybersecurity guidance for account protection."


def use_local_provider(client, tmp_path: Path) -> LocalKnowledgeBaseProvider:
    provider = LocalKnowledgeBaseProvider(tmp_path / "knowledge-base")
    client.app.state.knowledge_base_provider = provider
    return provider


def register_and_login(client) -> str:
    assert client.post(
        "/auth/register",
        json={"name": "Standard User", "email": "user@example.com", "password": PASSWORD},
    ).status_code == 201
    assert client.post(
        "/auth/login", json={"email": "user@example.com", "password": PASSWORD}
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name)


def create_and_sign_in_admin(client) -> tuple[str, int]:
    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        admin = User(
            name="Knowledge Administrator",
            email="admin@example.com",
            role="admin",
            password_hash=hash_password(PASSWORD),
            totp_enabled=True,
            totp_secret_encrypted=encrypt_totp_secret(secret),
        )
        db.add(admin)
        db.commit()
        admin_id = admin.id

    login = client.post("/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert login.json()["status"] == "requires_totp"
    assert client.post(
        "/auth/totp/verify", json={"code": pyotp.TOTP(secret).now()}
    ).status_code == 200
    return client.cookies.get(settings.csrf_cookie_name), admin_id


def upload_document(client, csrf_token, content=PUBLIC_TEXT, **form_fields):
    fields = {
        "title": "Account protection guide",
        "publisher": "Public Cyber Agency",
        "public_cybersecurity": "true",
        **form_fields,
    }
    return client.post(
        "/admin/knowledge-base/documents",
        files={"file": ("account-guide.txt", content, "text/plain")},
        data=fields,
        headers={"X-CSRF-Token": csrf_token} if csrf_token else {},
    )


def test_admin_upload_returns_only_metadata_and_audits_success(client, tmp_path):
    provider = use_local_provider(client, tmp_path)
    csrf_token, admin_id = create_and_sign_in_admin(client)
    private_content = b"PRIVATE-DOCUMENT-CONTENT-5d20"

    response = upload_document(client, csrf_token, content=private_content)

    assert response.status_code == 201
    item = response.json()
    assert set(item) == {
        "doc_id",
        "title",
        "publisher",
        "uploaded_by",
        "file_size_bytes",
        "sync_status",
        "uploaded_at",
        "failure_detail",
    }
    assert item["title"] == "Account protection guide"
    assert item["publisher"] == "Public Cyber Agency"
    assert item["uploaded_by"] == "Knowledge Administrator"
    assert item["file_size_bytes"] == len(private_content)
    assert item["sync_status"] == "WAITING"
    assert private_content.decode() not in response.text
    stored_file = provider.storage_dir / "documents" / f"{item['doc_id']}.txt"
    assert stored_file.read_bytes() == private_content

    with client.app.state.testing_session() as db:
        document = db.get(KnowledgeDocument, item["doc_id"])
        audit = db.scalar(
            select(SecurityAuditLog).where(
                SecurityAuditLog.event_type == "knowledge_document_upload"
            )
        )
        assert document is not None
        assert document.uploaded_by == admin_id
        assert document.sync_status == "WAITING"
        assert audit is not None
        assert audit.user_id == admin_id
        assert audit.outcome == "success"
        assert audit.details["action"] == "upload"
        assert audit.details["file_size_bytes"] == len(private_content)
        assert private_content.decode() not in str(audit.details)

    listed = client.get("/admin/knowledge-base/documents")
    assert listed.status_code == 200
    assert listed.json()["items"] == [item]
    assert private_content.decode() not in listed.text


def test_invalid_and_duplicate_uploads_are_rejected_before_storage(client, tmp_path):
    provider = use_local_provider(client, tmp_path)
    csrf_token, _ = create_and_sign_in_admin(client)

    not_attested = upload_document(
        client,
        csrf_token,
        content=PUBLIC_TEXT,
        public_cybersecurity="false",
    )
    assert not_attested.status_code == 422
    unsupported = client.post(
        "/admin/knowledge-base/documents",
        files={"file": ("notes.bin", b"unsupported", "application/octet-stream")},
        data={
            "title": "Unsupported file",
            "publisher": "Public Cyber Agency",
            "public_cybersecurity": "true",
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert unsupported.status_code == 422
    accepted = upload_document(client, csrf_token)
    assert accepted.status_code == 201
    duplicate = upload_document(client, csrf_token)
    assert duplicate.status_code == 422
    assert duplicate.json()["detail"] == "This document has already been uploaded."

    with client.app.state.testing_session() as db:
        documents = db.scalars(select(KnowledgeDocument)).all()
        audits = db.scalars(
            select(SecurityAuditLog)
            .where(SecurityAuditLog.event_type == "knowledge_document_upload")
            .order_by(SecurityAuditLog.id)
        ).all()
        assert len(documents) == 1
        assert len(list((provider.storage_dir / "documents").iterdir())) == 1
        assert [audit.reason for audit in audits] == [
            "public_guidance_required",
            "unsupported_format",
            None,
            "duplicate_document",
        ]
        assert [audit.outcome for audit in audits] == ["failure", "failure", "success", "failure"]


def test_library_refuses_visitors_and_standard_users_and_audits_upload_attempts(client, tmp_path):
    provider = use_local_provider(client, tmp_path)

    visitor_upload = client.post("/admin/knowledge-base/documents")
    assert visitor_upload.status_code == 401

    csrf_token = register_and_login(client)
    missing_csrf = upload_document(client, None)
    assert missing_csrf.status_code == 403
    refused_upload = upload_document(client, csrf_token)
    assert refused_upload.status_code == 403
    refused_list = client.get("/admin/knowledge-base/documents")
    assert refused_list.status_code == 403
    assert not (provider.storage_dir / "documents").exists()

    with client.app.state.testing_session() as db:
        events = db.scalars(
            select(SecurityAuditLog).order_by(SecurityAuditLog.id)
        ).all()
        knowledge_events = [
            event for event in events
            if event.event_type in {"knowledge_document_upload", "knowledge_library_list"}
        ]
        assert [event.event_type for event in knowledge_events] == [
            "knowledge_document_upload",
            "knowledge_document_upload",
            "knowledge_document_upload",
            "knowledge_library_list",
        ]
        assert [event.reason for event in knowledge_events] == [
            "authentication_required",
            "csrf_invalid",
            "administrator_required",
            "administrator_required",
        ]
        assert knowledge_events[0].user_id is None
        assert all(event.outcome == "blocked" for event in knowledge_events)
        assert db.scalar(select(KnowledgeDocument.doc_id)) is None
