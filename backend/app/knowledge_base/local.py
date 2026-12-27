from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import re
from typing import Literal
from uuid import uuid4

from app.knowledge_base.documents import extract_document_text
from app.knowledge_base.providers import KnowledgeBaseSyncStatus, SyncState


@dataclass
class _LocalSyncJob:
    document_id: str
    passages: tuple[str, ...]
    final_status: Literal["READY", "FAILED"]
    failure_detail: str | None
    status: SyncState = "PROCESSING"
    polls: int = 0


class LocalKnowledgeBaseProvider:
    def __init__(self, storage_dir: str | Path, *, sync_failure_detail: str | None = None) -> None:
        self.storage_dir = Path(storage_dir).resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._sync_failure_detail = sync_failure_detail
        self._jobs: dict[str, _LocalSyncJob] = {}
        self._indexed_passages: dict[str, tuple[str, ...]] = {}

    def _object_path(self, object_key: str) -> Path:
        relative_path = PurePosixPath(object_key)
        if (
            not object_key
            or relative_path.is_absolute()
            or not relative_path.parts
            or "\\" in object_key
            or any(part in {"", ".", ".."} for part in relative_path.parts)
        ):
            raise ValueError("Invalid knowledge document object key")
        target = (self.storage_dir / Path(*relative_path.parts)).resolve()
        if not target.is_relative_to(self.storage_dir):
            raise ValueError("Invalid knowledge document object key")
        return target

    def store_document(self, object_key: str, content: bytes) -> None:
        if not content:
            raise ValueError("Knowledge documents must not be empty")
        target = self._object_path(object_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def start_sync(self, document_id: str, object_key: str) -> str:
        object_path = self._object_path(object_key)
        if not object_path.is_file():
            raise FileNotFoundError("Knowledge document content is unavailable")
        extracted_text = extract_document_text(object_path.name, object_path.read_bytes())
        job_id = str(uuid4())
        passages = tuple(
            passage.strip()
            for passage in re.split(r"\n+", extracted_text)
            if passage.strip()
        )
        if self._sync_failure_detail is None:
            final_status: Literal["READY", "FAILED"] = "READY"
        else:
            final_status = "FAILED"
        self._jobs[job_id] = _LocalSyncJob(
            document_id=document_id,
            passages=passages,
            final_status=final_status,
            failure_detail=self._sync_failure_detail,
        )
        return job_id

    def get_sync_status(self, job_id: str, object_key: str) -> KnowledgeBaseSyncStatus:
        job = self._jobs.get(job_id)
        if job is None:
            raise KeyError("Unknown local knowledge-base job")
        if not self._object_path(object_key).is_file():
            raise FileNotFoundError("Knowledge document content is unavailable")
        if job.status == "PROCESSING":
            job.polls += 1
            if job.polls > 1:
                job.status = job.final_status
                if job.status == "READY":
                    self._indexed_passages[job.document_id] = job.passages
        return KnowledgeBaseSyncStatus(job.status, job.failure_detail if job.status == "FAILED" else None)

    def remove_document(self, document_id: str, object_key: str) -> None:
        self._object_path(object_key).unlink(missing_ok=True)
        self._indexed_passages.pop(document_id, None)

    def retrieve_passages(self, query: str, *, limit: int = 4) -> list[str]:
        if limit <= 0:
            return []
        terms = {term.casefold() for term in re.findall(r"\w+", query) if term}
        if not terms:
            return []
        matching = [
            passage
            for passages in self._indexed_passages.values()
            for passage in passages
            if terms.intersection(re.findall(r"\w+", passage.casefold()))
        ]
        return matching[:limit]
