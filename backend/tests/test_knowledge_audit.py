from app.audit import record_security_event
from app.models import SecurityAuditLog


def test_security_event_persists_structured_document_details(client):
    details = {
        "doc_id": "document-1",
        "title": "Public guidance",
        "publisher": "Example publisher",
        "file_size_bytes": 42,
        "sync_status": "WAITING",
    }
    session_factory = client.app.state.testing_session

    with session_factory() as db:
        record_security_event(
            db,
            "knowledge_document_upload",
            "success",
            reason="accepted",
            details=details,
        )
        db.commit()
        event = db.query(SecurityAuditLog).one()
        assert event.event_type == "knowledge_document_upload"
        assert event.outcome == "success"
        assert event.details == details
