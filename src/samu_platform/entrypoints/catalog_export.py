from pathlib import Path

from samu_platform.config import Settings
from samu_platform.service_layer.governance import export_governance_catalog


def main() -> None:
    settings = Settings()
    count = export_governance_catalog(
        manifest_path=Path("dbt_samu/target/manifest.json"),
        state_file=settings.state_file,
        output_md=Path("docs/data_catalog.md"),
        output_json=Path("docs/catalog_metadata.json"),
    )
    print(f"Catálogo de Governança exportado com sucesso ({count} modelos documentados).")


if __name__ == "__main__":
    main()
