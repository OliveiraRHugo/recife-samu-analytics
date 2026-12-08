# Catálogo de Dados — Plataforma SAMU-192 Recife

- **Gerado automaticamente em:** 2026-12-08 14:34 UTC
- **Owner:** Analytics Engineering & Data Governance
- **SLA de Verificação (RNF-04):** Mensal (dia 1º às 00:00 UTC, idempotente/no-op)
- **Recursos monitorados na Bronze (CKAN):** 20
- **Privacidade (LGPD):** Coluna `endereco` excluída na camada Silver.

## `mart_samu_desfecho_tipo` (Camada `gold`)

- **Descrição:** Distribuição mensal por tipo de ocorrência, desfecho e sexo.
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** stg_samu_ocorrencias
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `mes_referencia` | `date` | - |
| `tipo_ocorrencia` | `varchar` | - |
| `motivo_desfecho` | `varchar` | - |
| `sexo` | `varchar` | - |
| `total_ocorrencias` | `bigint` | - |

## `mart_samu_mensal_bairro` (Camada `gold`)

- **Descrição:** Visão executiva mensal de ocorrências por município e bairro.
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** stg_samu_ocorrencias
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `mes_referencia` | `date` | - |
| `municipio` | `varchar` | - |
| `bairro` | `varchar` | - |
| `total_ocorrencias` | `bigint` | - |
| `idade_media_anos` | `double` | - |

## `stg_samu_ocorrencias` (Camada `silver`)

- **Descrição:** Camada Silver padronizada de ocorrências do SAMU-192 Recife (sem PII de endereço).
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** Bronze Parquet (`dlt`)
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `ocorrencia_sk` | `varchar` | - |
| `data_ocorrencia` | `date` | - |
| `mes_referencia` | `date` | - |
| `hora_minuto` | `varchar` | - |
| `municipio` | `varchar` | - |
| `bairro` | `varchar` | - |
| `origem_chamado` | `varchar` | - |
| `tipo_ocorrencia` | `varchar` | - |
| `subtipo_ocorrencia` | `varchar` | - |
| `sexo` | `varchar` | - |
| `idade_anos` | `integer` | - |
| `motivo_finalizacao` | `varchar` | - |
| `motivo_desfecho` | `varchar` | - |
| `source_resource_id` | `varchar` | - |
| `source_dataset_title` | `varchar` | - |
| `ingested_at` | `timestamp` | - |
