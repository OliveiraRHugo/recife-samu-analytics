from typing import Protocol

from samu_platform.domain.models import ResourceState, SamuResource


class CatalogRepository(Protocol):
    def list_samu_resources(self) -> list[SamuResource]:
        """Lista os recursos CSV/JSON dos datasets do SAMU no catálogo."""
        ...


class MetadataStateStore(Protocol):
    def get(self, resource_id: str) -> ResourceState | None:
        """Retorna o último estado ingerido de um recurso, se existir."""
        ...

    def save(self, state: ResourceState) -> None:
        """Persiste o estado após ingestão bem-sucedida."""
        ...


class BronzeWriter(Protocol):
    def write_resource(self, resource: SamuResource) -> int:
        """Baixa o recurso e grava em Parquet na camada Bronze. Retorna qtd de linhas."""
        ...
