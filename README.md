# 🚑 Plataforma Analítica e de Governança de Dados — SAMU-192 Recife

Pipeline de dados ponta a ponta (*end-to-end*) construído sobre os dados abertos oficiais da **Prefeitura do Recife (Portal CKAN — Secretaria de Saúde / SAMU-192)**, projetado com foco em **Data Governance, Data Quality e Analytics Engineering**.

## 🎯 Problema de Negócio

O planejamento de frota, alocação de ambulâncias e análise epidemiológica de urgências exigem séries históricas confiáveis, padronizadas e auditáveis. Dados públicos abertos, porém, costumam apresentar variações de codificação (`UTF-8` vs `Latin-1`), delimitadores mistos (`;` vs `,`), campos sem validação rígida e publicações anuais sem notificação ativa.

Esta plataforma resolve o problema entregando:
- **Ingestão idempotente e econômica (RNF-04):** verificação automatizada no último dia de cada mês (`0 0 L * *`) com *Short-Circuit* (executa *no-op* quando não há novos arquivos ou alterações no portal).
- **Confiabilidade garantida por contrato:** modelos Silver e Gold protegidos por **Data Contracts** (`enforced: true`) e **25 testes automatizados de qualidade de dados** no dbt.
- **Privacidade desde o design (LGPD):** exclusão intencional de PII direta (`endereco`) na camada Silver, preservando a granularidade de gestão (município e bairro).
- **Catálogo de Dados como Código:** geração automática de dicionário de dados, linhagem e metadados (`docs/data_catalog.md` e `docs/catalog_metadata.json`) a partir do `manifest.json` do dbt.

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[API CKAN Recife] --> B["Python + dlt (Tolerant Reader)"]
    B --> C[("Bronze Parquet + _ingestion_state.json")]
    C --> D["dbt Core + DuckDB (Silver: Limpeza + LGPD)"]
    D --> E[("Gold Parquet (Data Contracts + 25 Testes)")]
    E --> F["Streamlit Dashboard (BI & Governança)"]
    D --> G["Catálogo Automático (docs/data_catalog.md)"]
    H["Airflow + Docker (0 0 L * * Short-Circuit)"] -. Orquestra .-> B
```

## 🛠️ Stack e Decisões Arquiteturais

| Camada | Tecnologia | Decisão / Padrão Aplicado |
| :--- | :--- | :--- |
| **Ingestão & Bronze** | Python 3.12, `uv`, `httpx`, `Pydantic`, `dlt`, Parquet | *Ports & Adapters*, *Tolerant Reader* (`extra="ignore"`), controle de estado atômico para idempotência. |
| **Transformação & DQ** | `dbt-core`, `dbt-duckdb`, DuckDB | Arquitetura Medalhão, `TRY_CAST`, **Data Contracts** rígidos, testes genéricos e singulares SQL. |
| **Governança** | Metadados CKAN + dbt `manifest.json` | Geração automática de catálogo Markdown/JSON, ADR (`docs/adr/`), glossário de negócio e remoção de PII. |
| **Orquestração & Infra** | Apache Airflow 2.10, Docker, Docker Compose | Cron mensal `0 0 L * *`, `ShortCircuitOperator`, imagem não-root. |
| **Qualidade de Código** | `ruff`, `mypy`, `pytest`, `pre-commit` | *Shift-Left Testing*, testes unitários com Fakes (AAA), testes de contrato e regressão. |
| **Consumo** | Streamlit + DuckDB | Leitura direta da camada Gold Parquet com aba dedicada de Governança & Contratos. |

## 🚀 Como Executar Localmente

### Pré-requisitos
- Python 3.12+ e `uv`
- *(Opcional)* Docker Desktop para subir o Apache Airflow

### 1. Instalar dependências e rodar os testes
```bash
uv sync
uv run ruff check src tests dags app
uv run mypy src
uv run pytest -v
```

### 2. Rodar o pipeline completo (Bronze -> Silver/Gold -> Catálogo)
```bash
uv run python -m samu_platform.entrypoints.cli
uv run dbt build --project-dir dbt_samu --profiles-dir dbt_samu
uv run python -m samu_platform.entrypoints.catalog_export
```

### 3. Abrir o Dashboard Analítico (Streamlit)
```bash
uv run streamlit run app/dashboard.py
```

### 4. *(Opcional)* Subir o Apache Airflow via Docker
```bash
docker compose up -d --build
# Acesse http://localhost:8080
```

## 📚 Documentação de Governança
- `docs/data_catalog.md` — Catálogo de Dados e Linhagem
- `docs/catalog_metadata.json` — Metadados Estruturados (JSON)
- `docs/adr/0001-arquitetura-modular-e-atualizacao-mensal.md` — ADR-001 (Arquitetura Modular e RNF-04)
- `docs/glossary.md` — Glossário de Negócio
