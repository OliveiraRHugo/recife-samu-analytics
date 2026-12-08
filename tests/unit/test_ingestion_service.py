import pytest

from samu_platform.domain.exceptions import BronzeIngestionError
from samu_platform.domain.models import ResourceState, SamuResource
from samu_platform.service_layer.ingestion import run_monthly_bronze_sync


class FakeCatalogRepository:
    def __init__(self, resources: list[SamuResource]) -> None:
        self._resources = resources

    def list_samu_resources(self) -> list[SamuResource]:
        return self._resources


class FakeStateStore:
    def __init__(self, initial: dict[str, ResourceState] | None = None) -> None:
        self._states = dict(initial or {})

    def get(self, resource_id: str) -> ResourceState | None:
        return self._states.get(resource_id)

    def save(self, state: ResourceState) -> None:
        self._states[state.resource_id] = state


class FakeBronzeWriter:
    def __init__(self, should_fail: bool = False) -> None:
        self.written_ids: list[str] = []
        self._should_fail = should_fail

    def write_resource(self, resource: SamuResource) -> int:
        if self._should_fail:
            raise BronzeIngestionError("Falha simulada de disco/rede")
        self.written_ids.append(resource.resource_id)
        return 42


def _make_resource(
    last_modified: str | None = "2026-01-10T12:00:00",
    content_hash: str | None = "abc",
) -> SamuResource:
    return SamuResource(
        dataset_id="ds-1",
        dataset_title="SAMU 2025",
        resource_id="res-1",
        resource_name="ocorrencias.csv",
        resource_format="CSV",
        url="https://dados.recife.pe.gov.br/ocorrencias.csv",
        last_modified=last_modified,
        content_hash=content_hash,
    )


def test_ingests_new_resource_and_saves_state() -> None:
    # Arrange
    res = _make_resource()
    catalog = FakeCatalogRepository([res])
    state_store = FakeStateStore()
    writer = FakeBronzeWriter()

    # Act
    summary = run_monthly_bronze_sync(catalog, state_store, writer)

    # Assert
    assert summary.ingested == 1
    assert summary.skipped == 0
    assert summary.rows_written == 42
    assert writer.written_ids == ["res-1"]
    assert state_store.get("res-1") is not None


def test_skips_unchanged_resource_for_idempotent_monthly_run() -> None:
    # Arrange
    res = _make_resource()
    previous = ResourceState(
        resource_id="res-1",
        last_modified="2026-01-10T12:00:00",
        content_hash="abc",
        url="https://dados.recife.pe.gov.br/ocorrencias.csv",
        ingested_at="2026-02-01T00:00:00+00:00",
    )
    catalog = FakeCatalogRepository([res])
    state_store = FakeStateStore({"res-1": previous})
    writer = FakeBronzeWriter()

    # Act
    summary = run_monthly_bronze_sync(catalog, state_store, writer)

    # Assert
    assert summary.ingested == 0
    assert summary.skipped == 1
    assert writer.written_ids == []


def test_reingests_when_metadata_missing_as_boundary_safety() -> None:
    # Arrange
    res = _make_resource(last_modified=None, content_hash=None)
    previous = ResourceState(
        resource_id="res-1",
        last_modified=None,
        content_hash=None,
        url="https://dados.recife.pe.gov.br/ocorrencias.csv",
        ingested_at="2026-02-01T00:00:00+00:00",
    )
    catalog = FakeCatalogRepository([res])
    state_store = FakeStateStore({"res-1": previous})
    writer = FakeBronzeWriter()

    # Act
    summary = run_monthly_bronze_sync(catalog, state_store, writer)

    # Assert
    assert summary.ingested == 1
    assert summary.skipped == 0


def test_does_not_update_state_when_bronze_write_fails() -> None:
    # Arrange
    res = _make_resource()
    catalog = FakeCatalogRepository([res])
    state_store = FakeStateStore()
    writer = FakeBronzeWriter(should_fail=True)

    # Act & Assert
    with pytest.raises(BronzeIngestionError):
        run_monthly_bronze_sync(catalog, state_store, writer)
    assert state_store.get("res-1") is None
