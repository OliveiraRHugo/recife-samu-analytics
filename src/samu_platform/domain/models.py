from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class SamuResource:
    dataset_id: str
    dataset_title: str
    resource_id: str
    resource_name: str
    resource_format: str
    url: str
    last_modified: str | None = None
    content_hash: str | None = None

    @property
    def fingerprint(self) -> tuple[str | None, str | None, str]:
        return (self.last_modified, self.content_hash, self.url)


@dataclass(frozen=True)
class ResourceState:
    resource_id: str
    last_modified: str | None
    content_hash: str | None
    url: str
    ingested_at: str


@dataclass(frozen=True)
class IngestionDecision:
    resource: SamuResource
    action: Literal["ingest", "skip_unchanged"]
    reason: str
