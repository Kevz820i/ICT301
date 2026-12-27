from dataclasses import dataclass
from typing import Literal, Protocol


SyncState = Literal["PROCESSING", "READY", "FAILED"]


@dataclass(frozen=True)
class KnowledgeBaseSyncStatus:
    status: SyncState
    failure_detail: str | None = None


class KnowledgeBaseProviderError(RuntimeError):
    pass


class KnowledgeBaseConfigurationError(KnowledgeBaseProviderError):
    pass


class KnowledgeBaseProvider(Protocol):
    def store_document(self, object_key: str, content: bytes) -> None: ...

    def start_sync(self, document_id: str, object_key: str) -> str: ...

    def get_sync_status(self, job_id: str, object_key: str) -> KnowledgeBaseSyncStatus: ...

    def remove_document(self, document_id: str, object_key: str) -> None: ...

    def retrieve_passages(self, query: str, *, limit: int = 4) -> list[str]: ...
