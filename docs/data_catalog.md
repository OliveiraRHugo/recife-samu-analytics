# Catálogo de Dados — Plataforma SAMU-192 Recife

- **Gerado automaticamente em:** 2026-12-08 15:18 UTC
- **Owner:** Analytics Engineering & Data Governance
- **SLA (RNF-04):** Mensal (último dia do mês, 00:00 UTC, idempotente/no-op)
- **Recursos monitorados na Bronze (CKAN):** 20
- **Privacidade (LGPD):** Coluna `endereco` excluída na camada Silver.

## `mart_samu_analitico` (Camada `gold`)

- **Descrição:** Mart Gold multidimensional para filtros cruzados, faixa etária, clusters e exportação.
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** stg_samu_ocorrencias
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `ano` | `integer` | Ano civil extraído da data da ocorrência (ex.: 2016 a 2026). |
| `mes_referencia` | `date` | Mês de referência (YYYY-MM-01) para séries temporais e projeções. |
| `municipio` | `varchar` | Município de atendimento padronizado. |
| `bairro` | `varchar` | Bairro de atendimento padronizado (sem endereço completo — LGPD). |
| `tipo_ocorrencia` | `varchar` | Categoria do chamado (nota DQ: nomes históricos como EXTERNA/CAUSAS EXTERNAS preservados da origem). |
| `faixa_etaria` | `varchar` | Faixa etária derivada: 00-17 ANOS, 18-29 ANOS, 30-44 ANOS, 45-59 ANOS, 60+ ANOS ou NAO INFORMADO. |
| `sexo` | `varchar` | Sexo padronizado: MASCULINO, FEMININO ou NAO INFORMADO. |
| `motivo_desfecho` | `varchar` | Desfecho final do atendimento registrado na central. |
| `total_ocorrencias` | `bigint` | Contagem aditiva de chamados no grão multidimensional. |
| `soma_idades` | `bigint` | Soma das idades válidas (usada para cálculo exato de média ponderada no BI). |
| `qtd_idades_validas` | `bigint` | Quantidade de registros com idade válida entre 0 e 120 anos. |

## `mart_samu_desfecho_tipo` (Camada `gold`)

- **Descrição:** Distribuição mensal por tipo de ocorrência, desfecho e sexo.
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** stg_samu_ocorrencias
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `mes_referencia` | `date` | Mês de referência da agregação (YYYY-MM-01). |
| `tipo_ocorrencia` | `varchar` | Categoria clínica/traumática do chamado. |
| `motivo_desfecho` | `varchar` | Desfecho operacional do atendimento. |
| `sexo` | `varchar` | Sexo padronizado (MASCULINO, FEMININO ou NAO INFORMADO). |
| `total_ocorrencias` | `bigint` | Quantidade de chamados na combinação mês × tipo × desfecho × sexo. |

## `mart_samu_mensal_bairro` (Camada `gold`)

- **Descrição:** Visão executiva mensal de ocorrências por município e bairro.
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** stg_samu_ocorrencias
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `mes_referencia` | `date` | Mês de referência da agregação (YYYY-MM-01). |
| `municipio` | `varchar` | Município de atendimento padronizado em maiúsculas. |
| `bairro` | `varchar` | Bairro de atendimento padronizado em maiúsculas. |
| `total_ocorrencias` | `bigint` | Quantidade total de chamados registrados no mês/bairro. |
| `idade_media_anos` | `double` | Média aritmética das idades válidas (0 a 120 anos) no agrupamento. |

## `stg_samu_ocorrencias` (Camada `silver`)

- **Descrição:** Camada Silver padronizada de ocorrências do SAMU-192 Recife (sem PII de endereço).
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** Bronze Parquet (`dlt`)
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `ocorrencia_sk` | `varchar` | Chave substituta MD5 gerada a partir de recurso, data, hora, bairro, tipo, subtipo e idade. |
| `data_ocorrencia` | `date` | Data oficial do chamado convertida com TRY_CAST (linhas sem data válida são descartadas). |
| `mes_referencia` | `date` | Primeiro dia do mês da ocorrência (YYYY-MM-01) para agregações temporais. |
| `hora_minuto` | `varchar` | Horário do chamado no formato HH:MM (pode ser nulo quando ausente na origem). |
| `municipio` | `varchar` | Município padronizado em maiúsculas; valores ausentes recebem 'NAO INFORMADO'. |
| `bairro` | `varchar` | Bairro padronizado em maiúsculas (granularidade máxima preservada pela política LGPD). |
| `origem_chamado` | `varchar` | Canal/origem da solicitação (ex.: TELEFONE 192, RESIDENCIA, VIA PUBLICA). |
| `tipo_ocorrencia` | `varchar` | Categoria clínica ou traumática principal (ex.: CARDIOLOGICA, CAUSAS EXTERNAS, RESPIRATORIA). |
| `subtipo_ocorrencia` | `varchar` | Subcategoria detalhada da ocorrência conforme classificação médica do SAMU. |
| `sexo` | `varchar` | Sexo padronizado do paciente. Valores permitidos: MASCULINO, FEMININO, NAO INFORMADO. |
| `idade_anos` | `integer` | Idade validada entre 0 e 120 anos (valores fora da faixa são convertidos para NULL). |
| `motivo_finalizacao` | `varchar` | Motivo operacional de encerramento do chamado na central de regulação. |
| `motivo_desfecho` | `varchar` | Desfecho clínico/operacional (ex.: REMOCAO, ORIENTACAO, CANCELADO, OBITO). |
| `source_resource_id` | `varchar` | Linhagem: UUID do recurso CSV original no Portal CKAN da Prefeitura do Recife. |
| `source_dataset_title` | `varchar` | Linhagem: título do dataset anual de origem no Portal CKAN. |
| `ingested_at` | `timestamp` | Linhagem: carimbo UTC do momento em que o dlt gravou o lote na camada Bronze. |
