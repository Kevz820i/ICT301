from unittest.mock import Mock

import boto3
from botocore.exceptions import ClientError
import pytest

from app.knowledge_base.aws import AWSKnowledgeBaseProvider
from app.knowledge_base.providers import KnowledgeBaseConfigurationError, KnowledgeBaseProviderError


BUCKET = "public-guidance-bucket"
KNOWLEDGE_BASE_ID = "KB00000001"
DATA_SOURCE_ID = "DS00000001"
OBJECT_KEY = "documents/document-1.txt"
SOURCE_URI = f"s3://{BUCKET}/{OBJECT_KEY}"


def _provider():
    s3_client = Mock()
    bedrock_agent_client = Mock()
    bedrock_agent_runtime_client = Mock()
    provider = AWSKnowledgeBaseProvider(
        region_name="us-east-1",
        bucket_name=BUCKET,
        knowledge_base_id=KNOWLEDGE_BASE_ID,
        data_source_id=DATA_SOURCE_ID,
        s3_client=s3_client,
        bedrock_agent_client=bedrock_agent_client,
        bedrock_agent_runtime_client=bedrock_agent_runtime_client,
    )
    return provider, s3_client, bedrock_agent_client, bedrock_agent_runtime_client


def _document_detail(status: str) -> dict:
    return {
        "identifier": {"dataSourceType": "S3", "s3": {"uri": SOURCE_URI}},
        "status": status,
    }


def test_aws_provider_requires_complete_configuration():
    with pytest.raises(KnowledgeBaseConfigurationError, match="configuration is incomplete"):
        AWSKnowledgeBaseProvider(
            region_name="us-east-1",
            bucket_name=BUCKET,
            knowledge_base_id="",
            data_source_id=DATA_SOURCE_ID,
        )


def test_aws_provider_uses_default_credential_chain_without_static_keys(monkeypatch):
    calls = []

    def make_client(service_name, **kwargs):
        calls.append((service_name, kwargs))
        return Mock()

    monkeypatch.setattr(boto3, "client", make_client)

    AWSKnowledgeBaseProvider(
        region_name="us-east-1",
        bucket_name=BUCKET,
        knowledge_base_id=KNOWLEDGE_BASE_ID,
        data_source_id=DATA_SOURCE_ID,
    )

    assert calls == [
        ("s3", {"region_name": "us-east-1"}),
        ("bedrock-agent", {"region_name": "us-east-1"}),
        ("bedrock-agent-runtime", {"region_name": "us-east-1"}),
    ]


def test_store_document_uses_s3_and_surfaces_safe_errors():
    provider, s3_client, _, _ = _provider()
    provider.store_document(OBJECT_KEY, b"public guidance bytes")
    s3_client.put_object.assert_called_once_with(
        Bucket=BUCKET,
        Key=OBJECT_KEY,
        Body=b"public guidance bytes",
    )

    s3_client.put_object.side_effect = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "sensitive provider detail"}},
        "PutObject",
    )
    with pytest.raises(KnowledgeBaseProviderError, match="Unable to store the public document"):
        provider.store_document(OBJECT_KEY, b"public guidance bytes")


def test_sync_tracks_job_and_maps_document_status():
    provider, _, bedrock_agent_client, _ = _provider()
    bedrock_agent_client.start_ingestion_job.return_value = {
        "ingestionJob": {"ingestionJobId": "ingest-123"}
    }
    job_id = provider.start_sync("document-1", OBJECT_KEY)
    assert job_id == "ingest-123"
    bedrock_agent_client.start_ingestion_job.assert_called_once_with(
        knowledgeBaseId=KNOWLEDGE_BASE_ID,
        dataSourceId=DATA_SOURCE_ID,
        description="Administrator-requested knowledge-base synchronization",
    )

    bedrock_agent_client.get_ingestion_job.return_value = {
        "ingestionJob": {"status": "IN_PROGRESS"}
    }
    assert provider.get_sync_status(job_id, OBJECT_KEY).status == "PROCESSING"

    bedrock_agent_client.get_ingestion_job.return_value = {
        "ingestionJob": {"status": "COMPLETE"}
    }
    bedrock_agent_client.get_knowledge_base_documents.return_value = {
        "documentDetails": [_document_detail("INDEXED")]
    }
    assert provider.get_sync_status(job_id, OBJECT_KEY).status == "READY"
    bedrock_agent_client.get_knowledge_base_documents.assert_called_with(
        knowledgeBaseId=KNOWLEDGE_BASE_ID,
        dataSourceId=DATA_SOURCE_ID,
        documentIdentifiers=[{"dataSourceType": "S3", "s3": {"uri": SOURCE_URI}}],
    )


def test_failed_sync_exposes_safe_detail_without_provider_payload():
    provider, _, bedrock_agent_client, _ = _provider()
    bedrock_agent_client.get_ingestion_job.return_value = {
        "ingestionJob": {
            "status": "FAILED",
            "failureReasons": ["sensitive provider response"],
        }
    }

    result = provider.get_sync_status("ingest-123", OBJECT_KEY)

    assert result.status == "FAILED"
    assert result.failure_detail == "Bedrock synchronization failed."
    assert "sensitive provider response" not in result.failure_detail


def test_retrieval_uses_runtime_client_and_returns_only_passage_text():
    provider, _, _, runtime_client = _provider()
    runtime_client.retrieve.return_value = {
        "retrievalResults": [
            {"content": {"text": "Trusted guidance passage."}},
            {"content": {"text": ""}},
            {"content": {}},
        ]
    }

    passages = provider.retrieve_passages("suspicious message", limit=3)

    assert passages == ["Trusted guidance passage."]
    runtime_client.retrieve.assert_called_once_with(
        knowledgeBaseId=KNOWLEDGE_BASE_ID,
        retrievalQuery={"text": "suspicious message"},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 3}},
    )


def test_remove_deletes_source_and_waits_for_bedrock_removal(monkeypatch):
    provider, s3_client, bedrock_agent_client, _ = _provider()
    monkeypatch.setattr("app.knowledge_base.aws.sleep", lambda _: None)
    bedrock_agent_client.get_knowledge_base_documents.side_effect = [
        {"documentDetails": [_document_detail("DELETE_IN_PROGRESS")]},
        {"documentDetails": [_document_detail("NOT_FOUND")]},
    ]

    provider.remove_document("document-1", OBJECT_KEY)

    s3_client.delete_object.assert_called_once_with(Bucket=BUCKET, Key=OBJECT_KEY)
    bedrock_agent_client.delete_knowledge_base_documents.assert_called_once()
    delete_args = bedrock_agent_client.delete_knowledge_base_documents.call_args.kwargs
    assert delete_args["knowledgeBaseId"] == KNOWLEDGE_BASE_ID
    assert delete_args["dataSourceId"] == DATA_SOURCE_ID
    assert delete_args["documentIdentifiers"] == [
        {"dataSourceType": "S3", "s3": {"uri": SOURCE_URI}}
    ]
    assert len(delete_args["clientToken"]) == 64
    assert bedrock_agent_client.get_knowledge_base_documents.call_count == 2
