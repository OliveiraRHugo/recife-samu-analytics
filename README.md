# 🚑 Plataforma Analítica e de Governança de Dados — SAMU-192 Recife (RMR)

<a href="https://github.com/OliveiraRHugo/recife-samu-analytics/actions/workflows/ci.yml"><img src="https://github.com/OliveiraRHugo/recife-samu-analytics/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>

> **Resumo em 1 clique:** Análise ponta a ponta de **1.727.153 chamados do SAMU-192 (2016–2026)** da Central de Regulação do Recife e 17 municípios da Região Metropolitana, unindo **Analytics Engineering**, **Data Quality**, **Governança (DAMA-DMBOK + LGPD/ECA)** e **Modelagem Preditiva**.

---

## 1. Contexto de Negócio e Objetivos

O **Serviço de Atendimento Móvel de Urgência (SAMU-192)**, regulamentado pela **Portaria GM/MS nº 1.010/2012** do Ministério da Saúde, opera no Recife como **Central de Regulação Regional**, atendendo a capital e **17 municípios da Região Metropolitana do Recife (RMR)**.

Este projeto foi desenhado sob a ótica de um time de **Analytics Engineering & Data Governance** para responder a três perguntas estratégicas de gestão pública:
1. **Demanda e Sazonalidade:** Como evoluiu o volume de chamados na última década e qual a projeção para os próximos meses?
2. **Concentração Territorial e Perfil Clínico:** Quais territórios, faixas etárias e tipos de ocorrência concentram a pressão operacional sobre a frota?
3. **Confiabilidade e Conformidade:** Os dados abertos publicados pela origem possuem qualidade, padronização e proteção de privacidade (LGPD/ECA) suficientes para suportar decisões executivas?

*(Para detalhes técnicos de arquitetura, pipeline `dlt` + `dbt` + `DuckDB` + `Airflow` + `Docker` e instruções de execução, consulte o [Apêndice Técnico](#6-apêndice-técnico-arquitetura-e-como-executar) no final desta página.)*

---

## 2. Resumo Executivo (*Executive Summary*)

Entre **2016 e 2026**, a plataforma ingeriu e auditou **1.727.153 ocorrências** distribuídas em **1.328 localidades/bairros** da RMR. A análise revelou um **salto estrutural de +28% na demanda anual pós-2020** (de ~153 mil para ~196 mil chamados/ano, com pico histórico de **222.651 em 2024**), forte peso de **Causas Externas (25,3%)** e **Ocorrências Psiquiátricas (9,7%)**, além de **lacunas críticas de qualidade de dados na origem**: **39,2% dos chamados não possuem desfecho preenchido**, o ano de **2023 está ausente** no portal CKAN e a fragmentação de grafias divide indicadores-chave em múltiplas categorias.

---

## 🖼️ Visão Geral do Painel (*One Click Away*)

### Visão Executiva, KPIs YoY e Projeção Mensal (Holt-Winters)
![Visão Executiva SAMU-192](docs/assets/01_visao_executiva.png)

### Padrões, Segmentação Operacional e Associação (V de Cramér)
![Previsão e Padrões SAMU-192](docs/assets/02_previsao_e_padroes.png)

### Governança de Dados, Linhagem End-to-End e DAMA-DMBOK
![Governança e Linhagem SAMU-192](docs/assets/03_governanca_linhagem.png)

---

## 3. Insights Quantificados (*Deep Dive*)

### 📈 3.1. Mudança Estrutural de Demanda (2016–2026)
- **Novo patamar operacional:** Enquanto 2016 (`168.690`), 2018 (`148.147`) e 2019 (`143.156`) mantiveram média de ~153 mil chamados/ano, o período 2020–2026 elevou o patamar para ~196 mil/ano, atingindo **222.651 ocorrências em 2024** (seguido por `190.087` em 2025 e `179.998` em 2026).
- **Anomalia histórica em 2017 e lacuna em 2023:** 2017 registrou apenas `91.270` chamados (~48% abaixo da média histórica) e **2023 não está publicado** sob a tag oficial `samu` na API CKAN — evidenciando falhas de completude na publicação oficial.

### 📍 3.2. Concentração Territorial e Efeito Metropolitano
- **Top 5 Bairros:** `CENTRO` (`185.393` | `10,7%`), `BOA VIAGEM` (`40.385` | `2,3%`), `IBURA` (`38.543` | `2,2%`), `PRAZERES` (`23.904` | `1,4%`) e `IMBIRIBEIRA` (`23.868` | `1,4%`).
- **Por que `CENTRO` é um outlier extremo?** Como a central regula 18 municípios (Recife + 17 da RMR), a agregação isolada por `bairro` soma os bairros homônimos *"Centro"* de múltiplos municípios. Na segmentação K-Means do dashboard, tratamos esse efeito via filtro de outliers extremos (IQR 3x) e segmentação por **Volume (escala log) × % Idosos 60+ × % Causas Externas**.

### 🩺 3.3. Perfil Epidemiológico e Associação Estatística
- **Categorias predominantes (consolidando grafias da origem):**
  - `GERAIS` (`280.207`) + `GERAIS/OUTROS` (`266.741`) = **546.948 chamados (31,7%)**.
  - `CAUSAS EXTERNAS` (`261.799`) + `EXTERNA` (`176.026`) = **437.825 chamados (25,3%)** — alinhado à relevância de traumas e acidentes de trânsito apontada pela OMS/Ministério da Saúde.
  - `PSIQUIATRICA` = **166.986 chamados (9,7%)** — quase 1 em cada 10 chamados ao 192.
- **Associação Tipo × Faixa Etária (Qui-Quadrado & V de Cramér):** Associação estatisticamente significativa e **moderada (`V = 0,193`, `p < 0,001`)**, impulsionada pela forte concentração de pacientes **60+ anos** em ocorrências `CARDIOLOGICA`, `RESPIRATORIA` e `GERAIS/OUTROS`, enquanto `CAUSAS EXTERNAS` e `PSIQUIATRICA` concentram-se em adultos jovens (`18–44 anos`).

### 🛡️ 3.4. Diagnóstico de Data Quality na Origem (DAMA-DMBOK)
- **39,2% sem desfecho válido:** `SEM DESFECHO` (`507.843`) + `NAO INFORMADO` (`168.699`) totalizam **676.542 registros** sem encerramento clínico documentado.
- **Quebra de consistência e encoding:** O mesmo desfecho aparece sob 3 chaves distintas (`1. OCORRÊNCIA CONCLUÍDA COM ÊXITO`: `240.169`, `OCORRÊNCIA CONCLUÍDA COM ÊXITO`: `217.424` e `OCORRNCIA CONCLUDA COM XITO`: `127.529` — totalizando **585.122 chamados / 33,9%**).

---

## 4. Recomendações Acionáveis por Stakeholder

| Área / Stakeholder | Ação Recomendada | Impacto Esperado | Métrica de Acompanhamento |
| :--- | :--- | :--- | :--- |
| **Operações & Frota (SAMU-192)** | Reforçar bases descentralizadas nos polos de maior volume contínuo (`Boa Viagem`, `Ibura`, `Imbiribeira`, `Prazeres`) e dimensionar escalas usando o perfil dos clusters (demanda sênior vs. causas externas). | Redução do tempo de deslocamento em áreas críticas da RMR. | Volume mensal por cluster territorial e taxa de conclusão com êxito. |
| **Atenção Básica & Rede Psicossocial (RAPS)** | Integrar protocolos de acompanhamento preventivo para pacientes **60+** (cardiologia/respiratória) e criar fluxo de articulação com CAPS para o volume expressivo de chamados **psiquiátricos (9,7%)**. | Desafogamento de ambulâncias em chamados recorrentes não traumáticos. | Participação % de chamados psiquiátricos e clínicos 60+ no total mensal. |
| **Governança de Dados & TI (Portal CKAN)** | 1) Publicar o dataset faltante de **2023**; 2) Impor listas controladas (*dropdowns*) no sistema de regulação para eliminar as 3 grafias de desfecho e reduzir os **39,2% sem desfecho**; 3) Incluir carimbos de tempo-resposta (`T1–T4`) anonimizados. | Aumento imediato da confiabilidade para auditoria e gestão do SUS. | Taxa de completude de `motivo_desfecho` (meta > 90%) e 0 anomalias de encoding. |

---

## 5. Premissas, Limitações e Ressalvas (*Caveats & Assumptions*)

- **Ausência de Tempo-Resposta (`T1–T4`):** Os microdados abertos da Prefeitura contêm apenas data e hora do chamado, não trazendo horários de despacho, chegada à cena ou liberação hospitalar (indicadores-chave na literatura pré-hospitalar).
- **Transparência vs. Padronização Semântica:** Na camada Silver/Gold, mantivemos intencionalmente as grafias originais de `tipo_ocorrencia` e `motivo_desfecho` para preservar a rastreabilidade com o portal oficial e dar visibilidade ao diagnóstico de Data Quality.
- **Privacidade por Design (LGPD & ECA):** Em conformidade com a **LGPD (Art. 5º II, Art. 6º III, Art. 12 e Art. 14)**, **ECA (Art. 17)**, **LAI (Art. 8º e 31)** e **Marco Civil (Art. 3º e 7º)**, a coluna `endereco` foi excluída na camada Silver, preservando apenas município e bairro.

---

## 6. Apêndice Técnico: Arquitetura e Como Executar

### Arquitetura e Linhagem
```mermaid
flowchart LR
    A[API CKAN Recife] --> B["Python + dlt (Tolerant Reader)"]
    B --> C[("Bronze Parquet + _ingestion_state.json")]
    C --> D["dbt Core + DuckDB (Silver: Limpeza + LGPD)"]
    D --> E[("Gold Parquet (Data Contracts + 30+ Testes)")]
    E --> F["Streamlit Dashboard (BI, Forecast, K-Means & Governança)"]
    D --> G["Catálogo Automático (docs/data_catalog.md)"]
    H["Airflow + Docker (0 0 L * * Short-Circuit)"] -. Orquestra .-> B
```

### Stack e Engenharia
| Camada | Tecnologias | Padrões e Qualidade |
| :--- | :--- | :--- |
| **Ingestão & Bronze** | Python 3.12, `uv`, `httpx`, `Pydantic`, `dlt`, Parquet | *Ports & Adapters*, *Tolerant Reader* (`extra="ignore"`), idempotência atômica (RNF-04). |
| **Transformação & DQ** | `dbt-core`, `dbt-duckdb`, DuckDB | Arquitetura Medalhão, `TRY_CAST`, **Data Contracts (`enforced: true`)**, testes genéricos e singulares SQL. |
| **Governança** | Metadados CKAN + dbt `manifest.json` | Catálogo Markdown/JSON automatizado, papéis DAMA-DMBOK, ADR e conformidade LGPD/ECA/LAI. |
| **Orquestração & Infra** | Apache Airflow 2.10, Docker, Docker Compose | Cron mensal `0 0 L * *` (último dia do mês), `ShortCircuitOperator`, imagem não-root. |
| **Analytics & BI** | Streamlit, Altair, `statsmodels`, `scikit-learn`, `scipy` | Holt-Winters / Regressão, K-Means sem outliers (IQR 3x), Heatmap `%` + V de Cramér, exportação CSV. |
| **Testes (*Shift-Left*)** | `pytest`, `ruff`, `mypy`, `pre-commit` | 12 testes unitários/contrato/regressão (AAA com Fakes) + 100% tipagem estrita. |

### Como Executar Localmente
```bash
# 1. Instalar dependências e rodar os testes
uv sync
uv run ruff check src tests dags app && uv run mypy src && uv run pytest -v

# 2. Executar o pipeline completo (Bronze -> Silver/Gold -> Catálogo)
uv run python -m samu_platform.entrypoints.cli
uv run dbt build --project-dir dbt_samu --profiles-dir dbt_samu
uv run python -m samu_platform.entrypoints.catalog_export

# 3. Abrir o Dashboard Analítico e de Governança
uv run streamlit run app/dashboard.py

# 4. (Opcional) Subir o Apache Airflow via Docker
docker compose up -d --build
```

### Documentação de Governança
- `docs/data_catalog.md` — Catálogo de Dados, Papéis DMBOK, Marco Legal e Linhagem
- `docs/catalog_metadata.json` — Metadados Estruturados (pronto para OpenMetadata / Unity Catalog)
- `docs/adr/0001-arquitetura-modular-e-atualizacao-mensal.md` — ADR-001 (Arquitetura Modular e RNF-04)
- `docs/glossary.md` — Glossário de Negócio

---
**Data Steward & Engenharia:** Hugo Roberto de Oliveira (`oliveira.r.hugo@outlook.com`)
**Fonte de Origem (Data Owner):** Secretaria de Saúde da Prefeitura do Recife (`ouvidoria@recife.pe.gov.br`)
