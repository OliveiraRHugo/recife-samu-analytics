import csv
import io
import json
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import dlt
import httpx

from samu_platform.domain.exceptions import BronzeIngestionError
from samu_platform.domain.models import SamuResource


def decode_bytes_resilient(raw_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise BronzeIngestionError("Não foi possível decodificar o arquivo em UTF-8 ou Latin-1.")


def parse_csv_rows(text: str) -> list[dict[str, str]]:
    clean_text = text.strip()
    if not clean_text:
        return []
    first_line = clean_text.splitlines()[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(clean_text), delimiter=delimiter)
    return [
        {
            str(k).strip(): (v.strip() if isinstance(v, str) else "")
            for k, v in row.items()
            if k is not None
        }
        for row in reader
        if any(row.values())
    ]


def sanitize_table_name(resource: SamuResource) -> str:
    short_id = re.sub(r"[^a-zA-Z0-9]", "", resource.resource_id.lower())[:8]
    fmt = resource.resource_format.lower()
    suffix = re.sub(r"[^a-zA-Z0-9]+", "_", resource.resource_name.lower()).strip("_")[:24]
    return f"samu_{fmt}_{suffix}_{short_id}"


class DltBronzeWriter:
    def __init__(
        self,
        bronze_dir: Path,
        timeout_seconds: float = 120.0,
        max_retries: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        self._bronze_dir = bronze_dir
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._client = client

    def _download_with_retry(self, url: str) -> bytes:
        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                if self._client is not None:
                    resp = self._client.get(url, timeout=self._timeout)
                else:
                    with httpx.Client(timeout=self._timeout, follow_redirects=True) as client:
                        resp = client.get(url)
                if resp.status_code >= 500:
                    raise httpx.HTTPStatusError(
                        f"Erro transitório HTTP {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                resp.raise_for_status()
                return bytes(resp.content)
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError) as exc:
                last_error = exc
                if attempt < self._max_retries:
                    time.sleep(0.5 * attempt)
        raise BronzeIngestionError(
            f"Falha ao baixar {url} após {self._max_retries} tentativas: {last_error}"
        )

    def write_resource(self, resource: SamuResource) -> int:
        self._bronze_dir.mkdir(parents=True, exist_ok=True)
        raw_bytes = self._download_with_retry(resource.url)

        text = decode_bytes_resilient(raw_bytes)
        if resource.resource_format == "CSV":
            rows = parse_csv_rows(text)
        else:
            parsed = json.loads(text)
            rows = parsed if isinstance(parsed, list) else parsed.get("records", [parsed])

        if not rows:
            return 0

        ingested_at = datetime.now(UTC).isoformat()
        table_name = sanitize_table_name(resource)
        batch_size = 10_000

        @dlt.resource(name=table_name, write_disposition="replace")
        def samu_rows() -> Iterator[list[dict[str, object]]]:
            for i in range(0, len(rows), batch_size):
                yield [
                    {
                        **row,
                        "_source_resource_id": resource.resource_id,
                        "_source_dataset_title": resource.dataset_title,
                        "_ingested_at": ingested_at,
                    }
                    for row in rows[i : i + batch_size]
                ]

        pipeline = dlt.pipeline(
            pipeline_name="samu_recife_bronze",
            destination=dlt.destinations.filesystem(bucket_url=str(self._bronze_dir.resolve())),
            dataset_name="samu_raw",
        )
        pipeline.run(samu_rows(), loader_file_format="parquet")
        return len(rows)
