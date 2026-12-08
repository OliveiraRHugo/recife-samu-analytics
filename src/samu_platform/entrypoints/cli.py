from samu_platform.adapters.ckan_client import CkanApiAdapter
from samu_platform.adapters.dlt_bronze import DltBronzeWriter
from samu_platform.adapters.state_store import JsonStateStore
from samu_platform.config import Settings
from samu_platform.service_layer.ingestion import run_monthly_bronze_sync


def main() -> None:
    settings = Settings()
    catalog = CkanApiAdapter(
        base_url=settings.ckan_base_url,
        organization=settings.ckan_organization,
        tag=settings.ckan_tag,
        timeout_seconds=settings.request_timeout_seconds,
    )
    state_store = JsonStateStore(settings.state_file)
    writer = DltBronzeWriter(settings.bronze_dir)

    summary = run_monthly_bronze_sync(catalog=catalog, state_store=state_store, writer=writer)
    print(
        f"Sync finalizado | Verificados: {summary.checked} | "
        f"Ingeridos: {summary.ingested} | Ignorados (no-op): {summary.skipped} | "
        f"Linhas gravadas: {summary.rows_written}"
    )


if __name__ == "__main__":
    main()
