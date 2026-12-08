# Catálogo de Dados — Plataforma SAMU-192 Recife

- **Gerado automaticamente em:** 2026-12-08 16:49 UTC
- **SLA (RNF-04):** Mensal (último dia do mês, 00:00 UTC, idempotente/no-op)
- **Recursos monitorados na Bronze (CKAN):** 20
- **Privacidade (LGPD):** Coluna `endereco` excluída na camada Silver.

## Papéis de Governança (DAMA-DMBOK)

| Papel | Responsável | Contato | Responsabilidade Principal |
| :--- | :--- | :--- | :--- |
| **Data Owner** | Secretaria de Saúde da Prefeitura do Recife (Origem) | `ouvidoria@recife.pe.gov.br` | Define regras de negócio, políticas de acesso, sensibilidade e SLA. |
| **Data Steward** | Hugo Roberto de Oliveira | `oliveira.r.hugo@outlook.com` | Mantém o glossário, monitora Data Quality (dbt), contratos e desvios. |
| **Data Custodian / Engineer** | Hugo Roberto de Oliveira (Analytics Engineering) | `oliveira.r.hugo@outlook.com` | Opera pipelines (dlt, DuckDB, Airflow), idempotência, segurança e linhagem. |
| **DPO / Encarregado** | Encarregado pelo Tratamento de Dados (Prefeitura do Recife) | `ouvidoria@recife.pe.gov.br` | Audita conformidade LGPD/ECA, minimização de PII e anonimização. |

## Marco Legal e Regulatório

| Legislação | Artigos de Referência | Aplicação no Projeto |
| :--- | :--- | :--- |
| **LGPD (Lei nº 13.709/2018)** | Art. 5º II; Art. 6º III; Art. 12; Art. 14 | Dados de saúde são sensíveis; aplicamos minimização removendo `endereco` na Silver e preservando apenas dados anonimizados (incl. 00-17 ANOS). |
| **ECA (Lei nº 8.069/1990)** | Art. 17 | Assegura inviolabilidade da identidade e privacidade de crianças e adolescentes, reforçando o mascaramento na faixa 00-17 ANOS. |
| **LAI (Lei nº 12.527/2011)** | Art. 8º; Art. 31 | Fundamenta a transparência ativa dos Dados Abertos do Recife (Art. 8º) equilibrada pela proteção da vida privada (Art. 31). |
| **Marco Civil da Internet (Lei nº 12.965/2014)** | Art. 3º II e III; Art. 7º I | Estabelece a proteção da privacidade e dos dados pessoais no consumo, transporte (HTTPS) e publicação digital das informações. |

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

- **Descrição:** Camada Silver padronizada, deduplicada e auditável de ocorrências do SAMU-192 Recife (sem PII de endereço).
- **Data Contract:** Ativo (`enforced: true`)
- **Linhagem (Upstream):** Bronze Parquet (`dlt`)
- **Política PII:** Sem PII direta (endereco removido na camada Silver - LGPD)

| Coluna | Tipo Contratado | Descrição |
| :--- | :--- | :--- |
| `ocorrencia_sk` | `varchar` | Chave substituta MD5 única após deduplicação via QUALIFY row_number(). |
| `data_ocorrencia` | `date` | Data oficial do chamado convertida com TRY_CAST (linhas sem data válida são descartadas). |
| `mes_referencia` | `date` | Primeiro dia do mês da ocorrência (YYYY-MM-01) para agregações temporais. |
| `hora_minuto` | `varchar` | Horário do chamado no formato HH:MM (pode ser nulo quando ausente na origem). |
| `municipio` | `varchar` | Município padronizado em maiúsculas; valores ausentes recebem 'NAO INFORMADO'. |
| `bairro` | `varchar` | Bairro padronizado em maiúsculas (granularidade máxima preservada pela política LGPD). |
| `origem_chamado` | `varchar` | Canal/origem da solicitação (ex.: TELEFONE 192, RESIDENCIA, VIA PUBLICA). |
| `tipo_ocorrencia_raw` | `varchar` | Auditoria: grafia original do tipo de ocorrência preservada da fonte CKAN. |
| `tipo_ocorrencia` | `varchar` | Categoria clínica/traumática padronizada (unifica EXTERNA->CAUSAS EXTERNAS e GERAIS/OUTROS->GERAIS). |
| `subtipo_ocorrencia` | `varchar` | Subcategoria detalhada da ocorrência conforme classificação médica do SAMU. |
| `sexo` | `varchar` | Sexo padronizado do paciente. Valores permitidos: MASCULINO, FEMININO, NAO INFORMADO. |
| `idade_anos` | `integer` | Idade validada entre 0 e 120 anos (valores fora da faixa são convertidos para NULL). |
| `motivo_finalizacao` | `varchar` | Motivo operacional de encerramento do chamado na central de regulação. |
| `motivo_desfecho_raw` | `varchar` | Auditoria: grafia original do desfecho preservada da fonte CKAN (inclui variantes sem acento). |
| `motivo_desfecho` | `varchar` | Desfecho clínico/operacional padronizado (unifica as 3 grafias de conclusão com êxito). |
| `source_resource_id` | `varchar` | Linhagem: UUID do recurso CSV original no Portal CKAN da Prefeitura do Recife. |
| `source_dataset_title` | `varchar` | Linhagem: título do dataset anual de origem no Portal CKAN. |
| `ingested_at` | `timestamp` | Linhagem: carimbo UTC do momento em que o dlt gravou o lote na camada Bronze. |
