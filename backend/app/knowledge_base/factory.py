from pathlib import Path

from app.config import Settings, settings
from app.knowledge_base.aws import AWSKnowledgeBaseProvider
from app.knowledge_base.local import LocalKnowledgeBaseProvider
from app.knowledge_base.providers import KnowledgeBaseConfigurationError, KnowledgeBaseProvider


_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def create_knowledge_base_provider(
    configuration: Settings = settings,
) -> KnowledgeBaseProvider:
    if configuration.knowledge_base_provider == "local":
        storage_dir = configuration.knowledge_base_storage_dir
        if not storage_dir.is_absolute():
            storage_dir = _PROJECT_ROOT / storage_dir
        return LocalKnowledgeBaseProvider(storage_dir)

    if configuration.knowledge_base_provider == "aws":
        region = configuration.knowledge_base_aws_region
        bucket = configuration.knowledge_base_s3_bucket
        knowledge_base_id = configuration.knowledge_base_id
        data_source_id = configuration.knowledge_base_data_source_id
        if (
            not region
            or not region.strip()
            or not bucket
            or not bucket.strip()
            or not knowledge_base_id
            or not knowledge_base_id.strip()
            or not data_source_id
            or not data_source_id.strip()
        ):
            raise KnowledgeBaseConfigurationError(
                "AWS knowledge-base configuration is incomplete; set all required knowledge-base settings."
            )
        return AWSKnowledgeBaseProvider(
            region_name=region,
            bucket_name=bucket,
            knowledge_base_id=knowledge_base_id,
            data_source_id=data_source_id,
        )

    raise KnowledgeBaseConfigurationError("Unsupported knowledge-base provider.")
