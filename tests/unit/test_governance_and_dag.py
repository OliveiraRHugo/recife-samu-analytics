import json
from pathlib import Path

from samu_platform.service_layer.governance import export_governance_catalog


def test_export_governance_catalog_generates_md_and_json(tmp_path: Path) -> None:
    manifest = {
        "nodes": {
            "model.samu.stg_samu": {
                "resource_type": "model",
                "name": "stg_samu_ocorrencias",
                "fqn": ["samu_analytics", "silver", "stg_samu_ocorrencias"],
                "description": "Camada Silver padronizada.",
                "config": {"contract": {"enforced": True}},
                "depends_on": {"nodes": []},
                "columns": {
                    "bairro": {"data_type": "varchar", "description": "Bairro da ocorrência"}
                },
            }
        }
    }
    manifest_file = tmp_path / "manifest.json"
    state_file = tmp_path / "_state.json"
    out_md = tmp_path / "data_catalog.md"
    out_json = tmp_path / "catalog_metadata.json"

    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    state_file.write_text(json.dumps({"r1": {}}), encoding="utf-8")

    count = export_governance_catalog(manifest_file, state_file, out_md, out_json)

    assert count == 1
    md_text = out_md.read_text(encoding="utf-8")
    assert "stg_samu_ocorrencias" in md_text
    assert "enforced: true" in md_text
    assert "LGPD" in md_text
    assert json.loads(out_json.read_text(encoding="utf-8"))["bronze_resources_tracked"] == 1


def test_airflow_dag_enforces_rnf04_monthly_schedule() -> None:
    dag_source = Path("dags/samu_monthly_pipeline.py").read_text(encoding="utf-8")

    assert 'schedule="0 0 L * *"' in dag_source
    assert "catchup=False" in dag_source
    assert "ShortCircuitOperator" in dag_source
