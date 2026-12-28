from hashlib import sha256
from time import sleep

import boto3
from botocore.client import BaseClient
from botocore.exceptions import BotoCoreError, ClientError

from app.knowledge_base.providers import (
    KnowledgeBaseConfigurationError,
    KnowledgeBaseProviderError,
    KnowledgeBaseSyncStatus,
)


_PROCESSING_INGESTION_STATUSES = frozenset({"STARTING", "IN_PROGRESS", "STOPPING"})
_PROCESSING_DOCUMENT_STATUSES = frozenset(
    {"STARTING", "PENDING", "IN_PROGRESS", "DELETING", "DELETE_IN_PROGRESS"}
)
_DOCUMENT_FAILURE_DETAILS = {
    "FAILED": "Bedrock could not index this document.",
    "PARTIALLY_INDEXED": "Bedrock indexed only part of this document.",
    "METADATA_PARTIALLY_INDEXED": "Bedrock indexed only part of this document's metadata.",
    "METADATA_UPDATE_FAILED": "Bedrock could not update this document's metadata.",
    "IGNORED": "Bedrock ignored this document; check that its content is supported.",
    "NOT_FOUND": "Bedrock did not find this document after synchronization.",
}
_DELETE_RETRY_LIMIT = 10
_DELETE_POLL_SECONDS = 0.5


class AWSKnowledgeBaseProvider:
    def __init__(
        self,
        *,
        region_name: str,
        bucket_name: str,
        knowledge_base_id: str,
        data_source_id: str,
        s3_client: BaseClient | None = None,
        bedrock_agent_client: BaseClient | None = None,
        bedrock_agent_runtime_client: BaseClient | None = None,
    ) -> None:
        required_config = (region_name, bucket_name, knowledge_base_id, data_source_id)
        if any(not isinstance(value, str) or not value.strip() for value in required_config):
            raise KnowledgeBaseConfigurationError("AWS knowledge-base configuration is incomplete.")

        self.bucket_name = bucket_name
        self.knowledge_base_id = knowledge_base_id
        self.data_source_id = data_source_id
        self._s3_client = (
            s3_client if s3_client is not None else boto3.client("s3", region_name=region_name)
        )
        self._bedrock_agent_client = (
            bedrock_agent_client
            if bedrock_agent_client is not None
            else boto3.client("bedrock-agent", region_name=region_name)
        )
        self._bedrock_agent_runtime_client = (
            bedrock_agent_runtime_client
            if bedrock_agent_runtime_client is not None
            else boto3.client("bedrock-agent-runtime", region_name=region_name)
        )

    @staticmethod
    def _matches_source_uri(detail: dict, source_uri: str) -> bool:
        identifier = detail.get("identifier")
        if not isinstance(identifier, dict):
            return False
        s3_identifier = identifier.get("s3")
        return isinstance(s3_identifier, dict) and s3_identifier.get("uri") == source_uri

    def _source_uri(self, object_key: str) -> str:
        if not object_key or object_key.startswith("/") or "\\" in object_key or ".." in object_key.split("/"):
            raise ValueError("Invalid knowledge document object key")
        return f"s3://{self.bucket_name}/{object_key}"

    def store_document(self, object_key: str, content: bytes) -> None:
        self._source_uri(object_key)
        try:
            self._s3_client.put_object(Bucket=self.bucket_name, Key=object_key, Body=content)
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to store the public document in S3.") from error

    def start_sync(self, document_id: str, object_key: str) -> str:
        self._source_uri(object_key)
        try:
            response = self._bedrock_agent_client.start_ingestion_job(
                knowledgeBaseId=self.knowledge_base_id,
                dataSourceId=self.data_source_id,
                description="Administrator-requested knowledge-base synchronization",
            )
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to start Bedrock knowledge-base synchronization.") from error

        job = response.get("ingestionJob")
        job_id = job.get("ingestionJobId") if isinstance(job, dict) else None
        if not isinstance(job_id, str) or not job_id:
            raise KnowledgeBaseProviderError("Bedrock did not return a synchronization job identifier.")
        return job_id

    def get_sync_status(self, job_id: str, object_key: str) -> KnowledgeBaseSyncStatus:
        if not job_id:
            raise ValueError("A Bedrock synchronization job identifier is required")
        source_uri = self._source_uri(object_key)
        try:
            response = self._bedrock_agent_client.get_ingestion_job(
                knowledgeBaseId=self.knowledge_base_id,
                dataSourceId=self.data_source_id,
                ingestionJobId=job_id,
            )
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to read Bedrock synchronization status.") from error

        job = response.get("ingestionJob")
        status = job.get("status") if isinstance(job, dict) else None
        if status in _PROCESSING_INGESTION_STATUSES:
            return KnowledgeBaseSyncStatus("PROCESSING")
        if status in {"FAILED", "STOPPED"}:
            return KnowledgeBaseSyncStatus("FAILED", "Bedrock synchronization failed.")
        if status != "COMPLETE":
            raise KnowledgeBaseProviderError("Bedrock returned an unknown synchronization status.")

        try:
            document_response = self._bedrock_agent_client.get_knowledge_base_documents(
                knowledgeBaseId=self.knowledge_base_id,
                dataSourceId=self.data_source_id,
                documentIdentifiers=[
                    {"dataSourceType": "S3", "s3": {"uri": source_uri}},
                ],
            )
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to read the indexed document status.") from error

        details = document_response.get("documentDetails")
        if not isinstance(details, list):
            raise KnowledgeBaseProviderError("Bedrock returned an invalid document status response.")
        matching_details = [
            detail
            for detail in details
            if isinstance(detail, dict)
            and self._matches_source_uri(detail, source_uri)
        ]
        if not matching_details:
            return KnowledgeBaseSyncStatus("FAILED", _DOCUMENT_FAILURE_DETAILS["NOT_FOUND"])

        document_status = matching_details[0].get("status")
        if document_status == "INDEXED":
            return KnowledgeBaseSyncStatus("READY")
        if document_status in _PROCESSING_DOCUMENT_STATUSES:
            return KnowledgeBaseSyncStatus("PROCESSING")
        failure_detail = _DOCUMENT_FAILURE_DETAILS.get(document_status)
        if failure_detail is not None:
            return KnowledgeBaseSyncStatus("FAILED", failure_detail)
        raise KnowledgeBaseProviderError("Bedrock returned an unknown document status.")

    def remove_document(self, document_id: str, object_key: str) -> None:
        source_uri = self._source_uri(object_key)
        try:
            self._s3_client.delete_object(Bucket=self.bucket_name, Key=object_key)
            self._bedrock_agent_client.delete_knowledge_base_documents(
                knowledgeBaseId=self.knowledge_base_id,
                dataSourceId=self.data_source_id,
                clientToken=sha256(f"delete:{source_uri}".encode("utf-8")).hexdigest(),
                documentIdentifiers=[
                    {"dataSourceType": "S3", "s3": {"uri": source_uri}},
                ],
            )
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to remove the document from S3 and Bedrock.") from error

        for attempt in range(_DELETE_RETRY_LIMIT):
            try:
                response = self._bedrock_agent_client.get_knowledge_base_documents(
                    knowledgeBaseId=self.knowledge_base_id,
                    dataSourceId=self.data_source_id,
                    documentIdentifiers=[
                        {"dataSourceType": "S3", "s3": {"uri": source_uri}},
                    ],
                )
            except (BotoCoreError, ClientError) as error:
                raise KnowledgeBaseProviderError("Unable to confirm Bedrock document removal.") from error

            details = response.get("documentDetails")
            if not isinstance(details, list):
                raise KnowledgeBaseProviderError("Bedrock returned an invalid removal status response.")
            matching_details = [
                detail
                for detail in details
                if isinstance(detail, dict)
                and self._matches_source_uri(detail, source_uri)
            ]
            if not matching_details or all(detail.get("status") == "NOT_FOUND" for detail in matching_details):
                return
            if attempt + 1 < _DELETE_RETRY_LIMIT:
                sleep(_DELETE_POLL_SECONDS)

        raise KnowledgeBaseProviderError("Bedrock did not confirm document removal in time.")

    def retrieve_passages(self, query: str, *, limit: int = 4) -> list[str]:
        if not query.strip():
            return []
        if not 1 <= limit <= 100:
            raise ValueError("Retrieval limit must be between 1 and 100")
        try:
            response = self._bedrock_agent_runtime_client.retrieve(
                knowledgeBaseId=self.knowledge_base_id,
                retrievalQuery={"text": query},
                retrievalConfiguration={
                    "vectorSearchConfiguration": {"numberOfResults": limit},
                },
            )
        except (BotoCoreError, ClientError) as error:
            raise KnowledgeBaseProviderError("Unable to retrieve trusted guidance from Bedrock.") from error

        results = response.get("retrievalResults")
        if not isinstance(results, list):
            raise KnowledgeBaseProviderError("Bedrock returned an invalid retrieval response.")
        passages = []
        for result in results:
            if not isinstance(result, dict):
                continue
            content = result.get("content")
            if isinstance(content, dict):
                text = content.get("text")
                if isinstance(text, str) and text.strip():
                    passages.append(text)
        return passages
