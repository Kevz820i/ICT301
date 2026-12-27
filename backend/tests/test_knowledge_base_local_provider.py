import pytest

from app.knowledge_base.local import LocalKnowledgeBaseProvider


def test_local_provider_stores_syncs_retrieves_and_removes_documents(tmp_path):
    provider = LocalKnowledgeBaseProvider(tmp_path)
    object_key = "documents/document-1.txt"
    document_id = "document-1"
    content = b"Use unique passwords and report suspicious messages.\n\nContact the security team."
    provider.store_document(object_key, content)

    job_id = provider.start_sync(document_id, object_key)

    assert (tmp_path / object_key).read_bytes() == content
    assert provider.get_sync_status(job_id, object_key).status == "PROCESSING"
    assert provider.get_sync_status(job_id, object_key).status == "READY"
    assert provider.retrieve_passages("passwords") == [
        "Use unique passwords and report suspicious messages."
    ]

    provider.remove_document(document_id, object_key)

    assert not (tmp_path / object_key).exists()
    assert provider.retrieve_passages("passwords") == []


def test_local_provider_can_simulate_processing_failure(tmp_path):
    provider = LocalKnowledgeBaseProvider(tmp_path, sync_failure_detail="Local parsing failed.")
    provider.store_document("document-2.txt", b"Trusted guidance.")
    job_id = provider.start_sync("document-2", "document-2.txt")

    assert provider.get_sync_status(job_id, "document-2.txt").status == "PROCESSING"
    result = provider.get_sync_status(job_id, "document-2.txt")
    assert result.status == "FAILED"
    assert result.failure_detail == "Local parsing failed."
    assert provider.retrieve_passages("guidance") == []


@pytest.mark.parametrize("object_key", [".", "../outside.txt", "/absolute.txt", r"..\\outside.txt"])
def test_local_provider_rejects_path_traversal(tmp_path, object_key):
    provider = LocalKnowledgeBaseProvider(tmp_path / "storage")

    with pytest.raises(ValueError, match="Invalid knowledge document object key"):
        provider.store_document(object_key, b"document")
