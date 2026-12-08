from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator, ShortCircuitOperator

from samu_platform.adapters.ckan_client import CkanApiAdapter
from samu_platform.adapters.dlt_bronze import DltBronzeWriter
from samu_platform.adapters.state_store import JsonStateStore
from samu_platform.config import Settings
from samu_platform.service_layer.ingestion import run_monthly_bronze_sync


def _run_bronze_sync() -> int:
    settings = Settings()
    catalog = CkanApiAdapter(
        base_url=settings.ckan_base_url,
        organization=settings.ckan_organization,
        tag=settings.ckan_tag,
        timeout_seconds=settings.request_timeout_seconds,
    )
    summary = run_monthly_bronze_sync(
        catalog=catalog,
        state_store=JsonStateStore(settings.state_file),
        writer=DltBronzeWriter(settings.bronze_dir),
    )
    return summary.ingested


def _should_run_transformations(ti: object) -> bool:
    ingested_count = int(ti.xcom_pull(task_ids="sync_bronze_ckan") or 0)  # type: ignore[attr-defined]
    gold_path = Settings().bronze_dir.parent / "gold" / "mart_samu_mensal_bairro.parquet"
    gold_exists = gold_path.exists()
    return ingested_count > 0 or not gold_exists


with DAG(
    dag_id="samu_recife_monthly_governance_pipeline",
    description="RNF-04: Verificação mensal idempotente CKAN -> Bronze -> Silver/Gold -> Catálogo",
    schedule="0 0 L * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "analytics-governance",
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["samu", "recife", "governance", "rnf-04"],
) as dag:
    sync_bronze = PythonOperator(
        task_id="sync_bronze_ckan",
        python_callable=_run_bronze_sync,
    )

    check_updates = ShortCircuitOperator(
        task_id="check_has_updates",
        python_callable=_should_run_transformations,
    )

    run_dbt = BashOperator(
        task_id="run_dbt_silver_gold",
        bash_command=(
            "dbt build --project-dir /opt/airflow/dbt_samu --profiles-dir /opt/airflow/dbt_samu"
        ),
    )

    export_catalog = BashOperator(
        task_id="refresh_governance_catalog",
        bash_command="python -m samu_platform.entrypoints.catalog_export",
    )

    sync_bronze >> check_updates >> run_dbt >> export_catalog
