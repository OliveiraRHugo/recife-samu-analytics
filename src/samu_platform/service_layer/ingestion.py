from dataclasses import dataclass
from datetime import UTC, datetime

from samu_platform.domain.models import IngestionDecision, ResourceState, SamuResource
from samu_platform.ports.catalog import BronzeWriter, CatalogRepository, MetadataStateStore


@dataclass(frozen=True)
class IngestionSummary:
    checked: int
    ingested: int
    skipped: int
    rows_written: int
    decisions: list[IngestionDecision]


def evaluate_resource(resource: SamuResource, previous: ResourceState | None) -> IngestionDecision:
    if previous is None:
        return IngestionDecision(resource=resource, action="ingest", reason="Recurso inédito.")

    previous_fp = (previous.last_modified, previous.content_hash, previous.url)
    if resource.last_modified is None and resource.content_hash is None:
        return IngestionDecision(
            resource=resource,
            action="ingest",
            reason="Sem carimbo de data ou hash na origem; reingestão preventiva.",
        )

    if resource.fingerprint == previous_fp:
        return IngestionDecision(
            resource=resource,
            action="skip_unchanged",
            reason="Metadados inalterados desde a última execução (no-op).",
        )

    return IngestionDecision(
        resource=resource,
        action="ingest",
        reason="Metadados atualizados detectados na origem.",
    )


def run_monthly_bronze_sync(
    catalog: CatalogRepository,
    state_store: MetadataStateStore,
    writer: BronzeWriter,
) -> IngestionSummary:
    resources = catalog.list_samu_resources()
    total = len(resources)
    decisions: list[IngestionDecision] = []
    ingested = 0
    skipped = 0
    rows_written = 0

    for idx, res in enumerate(resources, start=1):
        previous = state_store.get(res.resource_id)
        decision = evaluate_resource(res, previous)
        decisions.append(decision)

        label = f"[{idx}/{total}] {res.dataset_title} ({res.resource_format})"
        if decision.action == "skip_unchanged":
            skipped += 1
            print(f"SKIP {label}", flush=True)
            continue

        print(f"INGEST {label}...", flush=True)
        written = writer.write_resource(res)
        rows_written += written
        ingested += 1
        state_store.save(
            ResourceState(
                resource_id=res.resource_id,
                last_modified=res.last_modified,
                content_hash=res.content_hash,
                url=res.url,
                ingested_at=datetime.now(UTC).isoformat(),
            )
        )
        print(f"OK {label} -> {written} linhas gravadas", flush=True)

    return IngestionSummary(
        checked=total,
        ingested=ingested,
        skipped=skipped,
        rows_written=rows_written,
        decisions=decisions,
    )
