import pyotp
from sqlalchemy import select

from app.config import settings
from app.knowledge_base.local import LocalKnowledgeBaseProvider
from app.models import KnowledgeDocument, SecurityAuditLog, User
from app.security import encrypt_totp_secret, hash_password


PASSWORD = "Correct horse battery1!"
PUBLIC_GUIDANCE = (
    b"Protect each account with a unique password.\n\n"
    b"Report suspicious messages to the security team."
)


def setup_admin_and_provider(client, tmp_path, *, sync_failure_detail=None):
    provider = LocalKnowledgeBaseProvider(
        tmp_path / "knowledge-base",
        sync_failure_detail=sync_failure_detail,
    )
    client.app.state.knowledge_base_provider = provider

    secret = pyotp.random_base32()
    with client.app.state.testing_session() as db:
        db.add(
            User(
                name="Knowledge Administrator",
                email="admin@example.com",
                role="admin",
                password_hash=hash_password(PASSWORD),
                totp_enabled=True,
                totp_secret_encrypted=encrypt_totp_secret(secret),
            )
        )
        db.commit()

    login = client.post("/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert login.json()["status"] == "requires_totp"
    assert client.post(
        "/auth/totp/verify", json={"code": pyotp.TOTP(secret).now()}
    ).status_code == 200
    return provider, client.cookies.get(settings.csrf_cookie_name)


def upload_public_document(client, csrf_token):
    response = client.post(
        "/admin/knowledge-base/documents",
        files={"file": ("account-protection.txt", PUBLIC_GUIDANCE, "text/plain")},
        data={
            "title": "Account protection guidance",
            "publisher": "Public Cyber Agency",
            "public_cybersecurity": "true",
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 201
    return response.json()


def mutation_headers(csrf_token):
    return {"X-CSRF-Token": csrf_token}


def refresh_document(client, csrf_token, document_id):
    return client.post(
        f"/admin/knowledge-base/documents/{document_id}/refresh",
        headers=mutation_headers(csrf_token),
    )


def test_sync_progresses_from_waiting_to_ready_and_retrieves_passages(client, tmp_path):
    provider, csrf_token = setup_admin_and_provider(client, tmp_path)
    uploaded = upload_public_document(client, csrf_token)
    document_id = uploaded["doc_id"]

    waiting_retrieval = client.post(
        "/admin/knowledge-base/retrieve",
        json={"query": "unique password"},
        headers=mutation_headers(csrf_token),
    )
    assert waiting_retrieval.status_code == 200
    assert waiting_retrieval.json() == {"passages": []}

    started = client.post(
        f"/admin/knowledge-base/documents/{document_id}/sync",
        headers=mutation_headers(csrf_token),
    )
    assert started.status_code == 200
    assert started.json()["sync_status"] == "PROCESSING"
    assert started.json()["failure_detail"] is None
    assert refresh_document(client, csrf_token, document_id).json()["sync_status"] == "PROCESSING"
    ready = refresh_document(client, csrf_token, document_id)
    assert ready.status_code == 200
    assert ready.json()["sync_status"] == "READY"

    retrieval = client.post(
        "/admin/knowledge-base/retrieve",
        json={"query": "unique password"},
        headers=mutation_headers(csrf_token),
    )
    assert retrieval.status_code == 200
    assert retrieval.json()["passages"] == [
        "Protect each account with a unique password."
    ]

    with client.app.state.testing_session() as db:
        document = db.get(KnowledgeDocument, document_id)
        events = db.scalars(
            select(SecurityAuditLog)
            .where(SecurityAuditLog.event_type.in_((
                "knowledge_document_sync",
                "knowledge_document_status_refresh",
            )))
            .order_by(SecurityAuditLog.id)
        ).all()
        assert document.sync_status == "READY"
        assert [event.event_type for event in events] == [
            "knowledge_document_sync",
            "knowledge_document_status_refresh",
            "knowledge_document_status_refresh",
        ]
        assert all(event.outcome == "success" for event in events)
        assert all("Protect each account" not in str(event.details) for event in events)
    assert provider.retrieve_passages("security team") == [
        "Report suspicious messages to the security team."
    ]


def test_failed_processing_can_be_retried_with_a_new_job(client, tmp_path):
    _, csrf_token = setup_admin_and_provider(
        client, tmp_path, sync_failure_detail="The local test index failed."
    )
    uploaded = upload_public_document(client, csrf_token)
    document_id = uploaded["doc_id"]
    started = client.post(
        f"/admin/knowledge-base/documents/{document_id}/sync",
        headers=mutation_headers(csrf_token),
    )
    assert started.status_code == 200
    with client.app.state.testing_session() as db:
        first_job_id = db.get(KnowledgeDocument, document_id).provider_job_id

    assert refresh_document(client, csrf_token, document_id).json()["sync_status"] == "PROCESSING"
    failed = refresh_document(client, csrf_token, document_id)
    assert failed.status_code == 200
    assert failed.json()["sync_status"] == "FAILED"
    assert failed.json()["failure_detail"] == "The local test index failed."

    retried = client.post(
        f"/admin/knowledge-base/documents/{document_id}/retry",
        headers=mutation_headers(csrf_token),
    )
    assert retried.status_code == 200
    assert retried.json()["sync_status"] == "PROCESSING"
    assert retried.json()["failure_detail"] is None
    with client.app.state.testing_session() as db:
        document = db.get(KnowledgeDocument, document_id)
        retry_audit = db.scalar(
            select(SecurityAuditLog).where(
                SecurityAuditLog.event_type == "knowledge_document_retry"
            )
        )
        assert document.provider_job_id != first_job_id
        assert retry_audit is not None
        assert retry_audit.outcome == "success"
        assert retry_audit.details["status"] == "PROCESSING"


def test_removal_requires_confirmation_and_removes_document_from_retrieval(client, tmp_path):
    provider, csrf_token = setup_admin_and_provider(client, tmp_path)
    uploaded = upload_public_document(client, csrf_token)
    document_id = uploaded["doc_id"]
    object_path = provider.storage_dir / "documents" / f"{document_id}.txt"

    assert client.post(
        f"/admin/knowledge-base/documents/{document_id}/sync",
        headers=mutation_headers(csrf_token),
    ).json()["sync_status"] == "PROCESSING"
    assert refresh_document(client, csrf_token, document_id).json()["sync_status"] == "PROCESSING"
    assert refresh_document(client, csrf_token, document_id).json()["sync_status"] == "READY"

    cancelled = client.post(
        f"/admin/knowledge-base/documents/{document_id}/remove",
        json={"confirmed": False},
        headers=mutation_headers(csrf_token),
    )
    assert cancelled.status_code == 200
    assert cancelled.json() == {"status": "cancelled"}
    assert object_path.is_file()
    assert provider.retrieve_passages("unique password")

    removed = client.post(
        f"/admin/knowledge-base/documents/{document_id}/remove",
        json={"confirmed": True},
        headers=mutation_headers(csrf_token),
    )
    assert removed.status_code == 200
    assert removed.json() == {"status": "removed"}
    assert not object_path.exists()
    assert provider.retrieve_passages("unique password") == []

    with client.app.state.testing_session() as db:
        assert db.get(KnowledgeDocument, document_id) is None
        events = db.scalars(
            select(SecurityAuditLog)
            .where(SecurityAuditLog.event_type == "knowledge_document_remove")
            .order_by(SecurityAuditLog.id)
        ).all()
        assert [event.outcome for event in events] == ["cancelled", "success"]
        assert [event.reason for event in events] == ["confirmation_required", None]
        assert events[1].details["status"] == "REMOVED"
