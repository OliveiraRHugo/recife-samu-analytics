import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

GOVERNANCE_ROLES = [
    {
        "papel": "Data Owner",
        "responsavel": "Secretaria de Saúde da Prefeitura do Recife (Origem)",
        "contato": "ouvidoria@recife.pe.gov.br",
        "responsabilidade": ("Define regras de negócio, políticas de acesso, sensibilidade e SLA."),
    },
    {
        "papel": "Data Steward",
        "responsavel": "Hugo Roberto de Oliveira",
        "contato": "oliveira.r.hugo@outlook.com",
        "responsabilidade": (
            "Mantém o glossário, monitora Data Quality (dbt), contratos e desvios."
        ),
    },
    {
        "papel": "Data Custodian / Engineer",
        "responsavel": "Hugo Roberto de Oliveira (Analytics Engineering)",
        "contato": "oliveira.r.hugo@outlook.com",
        "responsabilidade": (
            "Opera pipelines (dlt, DuckDB, Airflow), idempotência, segurança e linhagem."
        ),
    },
    {
        "papel": "DPO / Encarregado",
        "responsavel": "Encarregado pelo Tratamento de Dados (Prefeitura do Recife)",
        "contato": "ouvidoria@recife.pe.gov.br",
        "responsabilidade": ("Audita conformidade LGPD/ECA, minimização de PII e anonimização."),
    },
]

LEGAL_FRAMEWORK = [
    {
        "norma": "LGPD (Lei nº 13.709/2018)",
        "artigos": "Art. 5º II; Art. 6º III; Art. 12; Art. 14",
        "aplicacao": (
            "Dados de saúde são sensíveis; aplicamos minimização removendo `endereco` "
            "na Silver e preservando apenas dados anonimizados (incl. 00-17 ANOS)."
        ),
    },
    {
        "norma": "ECA (Lei nº 8.069/1990)",
        "artigos": "Art. 17",
        "aplicacao": (
            "Assegura inviolabilidade da identidade e privacidade de crianças e "
            "adolescentes, reforçando o mascaramento na faixa 00-17 ANOS."
        ),
    },
    {
        "norma": "LAI (Lei nº 12.527/2011)",
        "artigos": "Art. 8º; Art. 31",
        "aplicacao": (
            "Fundamenta a transparência ativa dos Dados Abertos do Recife (Art. 8º) "
            "equilibrada pela proteção da vida privada (Art. 31)."
        ),
    },
    {
        "norma": "Marco Civil da Internet (Lei nº 12.965/2014)",
        "artigos": "Art. 3º II e III; Art. 7º I",
        "aplicacao": (
            "Estabelece a proteção da privacidade e dos dados pessoais no consumo, "
            "transporte (HTTPS) e publicação digital das informações."
        ),
    },
]


@dataclass(frozen=True)
class ColumnCatalogEntry:
    name: str
    data_type: str
    description: str


@dataclass(frozen=True)
class ModelCatalogEntry:
    name: str
    layer: str
    description: str
    contract_enforced: bool
    pii_policy: str
    depends_on: list[str]
    columns: list[ColumnCatalogEntry]


def extract_dbt_catalog(manifest_path: Path) -> list[ModelCatalogEntry]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    nodes = manifest.get("nodes", {})
    entries: list[ModelCatalogEntry] = []

    for node in nodes.values():
        if node.get("resource_type") != "model":
            continue
        fqn = node.get("fqn", [])
        layer = fqn[1] if len(fqn) > 1 else "unknown"
        config = node.get("config", {})
        contract = config.get("contract", {})
        enforced = bool(contract.get("enforced", False))

        raw_cols = node.get("columns", {})
        columns = [
            ColumnCatalogEntry(
                name=str(col_name),
                data_type=str(col_meta.get("data_type") or "inferred"),
                description=str(col_meta.get("description") or "-"),
            )
            for col_name, col_meta in raw_cols.items()
        ]
        depends = [str(dep).split(".")[-1] for dep in node.get("depends_on", {}).get("nodes", [])]

        entries.append(
            ModelCatalogEntry(
                name=str(node["name"]),
                layer=str(layer),
                description=str(node.get("description") or ""),
                contract_enforced=enforced,
                pii_policy="Sem PII direta (endereco removido na camada Silver - LGPD)",
                depends_on=depends,
                columns=columns,
            )
        )

    return sorted(entries, key=lambda item: (item.layer, item.name))


def render_markdown_catalog(models: list[ModelCatalogEntry], bronze_count: int) -> str:
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Catálogo de Dados — Plataforma SAMU-192 Recife",
        "",
        f"- **Gerado automaticamente em:** {generated_at}",
        "- **SLA (RNF-04):** Mensal (último dia do mês, 00:00 UTC, idempotente/no-op)",
        f"- **Recursos monitorados na Bronze (CKAN):** {bronze_count}",
        "- **Privacidade (LGPD):** Coluna `endereco` excluída na camada Silver.",
        "",
        "## Papéis de Governança (DAMA-DMBOK)",
        "",
        "| Papel | Responsável | Contato | Responsabilidade Principal |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for role in GOVERNANCE_ROLES:
        row = (
            f"| **{role['papel']}** | {role['responsavel']} "
            f"| `{role['contato']}` | {role['responsabilidade']} |"
        )
        lines.append(row)

    lines.extend(
        [
            "",
            "## Marco Legal e Regulatório",
            "",
            "| Legislação | Artigos de Referência | Aplicação no Projeto |",
            "| :--- | :--- | :--- |",
        ]
    )
    for law in LEGAL_FRAMEWORK:
        lines.append(f"| **{law['norma']}** | {law['artigos']} | {law['aplicacao']} |")
    lines.append("")

    for model in models:
        status = "Ativo (`enforced: true`)" if model.contract_enforced else "Inativo"
        lineage = ", ".join(model.depends_on) if model.depends_on else "Bronze Parquet (`dlt`)"
        lines.extend(
            [
                f"## `{model.name}` (Camada `{model.layer}`)",
                "",
                f"- **Descrição:** {model.description or 'Não informada'}",
                f"- **Data Contract:** {status}",
                f"- **Linhagem (Upstream):** {lineage}",
                f"- **Política PII:** {model.pii_policy}",
                "",
                "| Coluna | Tipo Contratado | Descrição |",
                "| :--- | :--- | :--- |",
            ]
        )
        for col in model.columns:
            lines.append(f"| `{col.name}` | `{col.data_type}` | {col.description} |")
        lines.append("")

    return "\n".join(lines)


def export_governance_catalog(
    manifest_path: Path,
    state_file: Path,
    output_md: Path,
    output_json: Path,
) -> int:
    models = extract_dbt_catalog(manifest_path)
    bronze_count = 0
    if state_file.exists():
        bronze_count = len(json.loads(state_file.read_text(encoding="utf-8")))

    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(render_markdown_catalog(models, bronze_count), encoding="utf-8")

    payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "bronze_resources_tracked": bronze_count,
        "governance_roles": GOVERNANCE_ROLES,
        "legal_framework": LEGAL_FRAMEWORK,
        "models": [asdict(m) for m in models],
    }
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    output_json.write_text(serialized, encoding="utf-8")
    return len(models)
