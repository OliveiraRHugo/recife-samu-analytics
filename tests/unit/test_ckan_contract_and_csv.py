import httpx
import pytest

from samu_platform.adapters.ckan_client import CkanApiAdapter
from samu_platform.adapters.dlt_bronze import decode_bytes_resilient, parse_csv_rows
from samu_platform.domain.exceptions import ContractValidationError

BASE_URL = "https://dados.recife.pe.gov.br/api/3/action"


def test_tolerant_reader_ignores_unknown_ckan_fields() -> None:
    payload = {
        "success": True,
        "extra_root_field": "ignored",
        "result": {
            "count": 1,
            "results": [
                {
                    "id": "samu-2025",
                    "title": "SAMU 2025",
                    "unknown_pkg_field": 123,
                    "resources": [
                        {
                            "id": "r1",
                            "name": "Ocorrencias 2025",
                            "format": "csv",
                            "url": "https://dados.recife.pe.gov.br/r1.csv",
                            "last_modified": "2026-01-05T10:00:00",
                            "extra_res_field": True,
                        },
                        {
                            "id": "r2",
                            "name": "Dicionario PDF",
                            "format": "PDF",
                            "url": "https://dados.recife.pe.gov.br/doc.pdf",
                        },
                    ],
                }
            ],
        },
    }
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=payload))
    client = httpx.Client(transport=transport)
    adapter = CkanApiAdapter(BASE_URL, "secretaria-de-saude", "samu", client=client)

    resources = adapter.list_samu_resources()

    assert len(resources) == 1
    assert resources[0].resource_id == "r1"
    assert resources[0].resource_format == "CSV"


def test_contract_validation_fails_early_on_missing_required_fields() -> None:
    transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"success": True, "result": {}})
    )
    client = httpx.Client(transport=transport)
    adapter = CkanApiAdapter(BASE_URL, "secretaria-de-saude", "samu", client=client)

    with pytest.raises(ContractValidationError):
        adapter.list_samu_resources()


def test_csv_parser_handles_semicolon_and_latin1() -> None:
    raw = "bairro;tipo_ocorrencia\nBoa Viagem;Clínico\n".encode("latin-1")
    text = decode_bytes_resilient(raw)
    rows = parse_csv_rows(text)

    assert rows == [{"bairro": "Boa Viagem", "tipo_ocorrencia": "Clínico"}]


def test_table_names_do_not_collide_for_long_similar_titles() -> None:
    from samu_platform.adapters.dlt_bronze import sanitize_table_name
    from samu_platform.domain.models import SamuResource

    r1 = SamuResource(
        "d1", "Serviço SAMU 2024", "aaaa1111-0000", "ocorrencias", "CSV", "https://x/1"
    )
    r2 = SamuResource(
        "d2", "Serviço SAMU 2025", "bbbb2222-0000", "ocorrencias", "CSV", "https://x/2"
    )

    assert sanitize_table_name(r1) != sanitize_table_name(r2)
