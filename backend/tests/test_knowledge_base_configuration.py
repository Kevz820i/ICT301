import pytest

from app.config import Settings
from app.knowledge_base.aws import AWSKnowledgeBaseProvider
from app.knowledge_base.factory import create_knowledge_base_provider
from app.knowledge_base.local import LocalKnowledgeBaseProvider
from app.knowledge_base.providers import KnowledgeBaseConfigurationError


def test_provider_defaults_to_local_storage(tmp_path):
    configuration = Settings(
        _env_file=None,
        knowledge_base_storage_dir=tmp_path / "knowledge-base",
    )

    provider = create_knowledge_base_provider(configuration)

    assert isinstance(provider, LocalKnowledgeBaseProvider)
    assert provider.storage_dir == (tmp_path / "knowledge-base").resolve()
    assert provider.storage_dir.is_dir()


def test_aws_provider_requires_complete_configuration_before_client_creation(monkeypatch):
    def fail_if_client_is_created(*args, **kwargs):
        raise AssertionError("AWS client must not be created for incomplete configuration")

    monkeypatch.setattr("app.knowledge_base.aws.boto3.client", fail_if_client_is_created)
    configuration = Settings(_env_file=None, knowledge_base_provider="aws")

    with pytest.raises(KnowledgeBaseConfigurationError, match="configuration is incomplete"):
        create_knowledge_base_provider(configuration)


def test_aws_provider_is_selected_only_when_explicitly_configured(monkeypatch):
    clients = []

    class Client:
        pass

    def make_client(service_name, **kwargs):
        clients.append((service_name, kwargs))
        return Client()

    monkeypatch.setattr("app.knowledge_base.aws.boto3.client", make_client)
    configuration = Settings(
        _env_file=None,
        knowledge_base_provider="aws",
        knowledge_base_aws_region="us-east-1",
        knowledge_base_s3_bucket="public-guidance-bucket",
        knowledge_base_id="KB00000001",
        knowledge_base_data_source_id="DS00000001",
    )

    provider = create_knowledge_base_provider(configuration)

    assert isinstance(provider, AWSKnowledgeBaseProvider)
    assert [service for service, _ in clients] == [
        "s3",
        "bedrock-agent",
        "bedrock-agent-runtime",
    ]
