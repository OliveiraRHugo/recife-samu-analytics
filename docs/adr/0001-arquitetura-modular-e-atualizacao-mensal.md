# ADR 0001: Monólito Modular, Processamento Single-Node e Verificação Mensal Idempotente

* **Status:** Aceito
* **Data:** 2026-12-08

## Contexto
O projeto consome dados abertos do SAMU via API CKAN da Prefeitura do Recife (atualização anual), visando demonstrar boas práticas de Engenharia Analítica, Qualidade de Dados e Governança (DMBOK).

## Decisões
1. **Monólito Modular (`src/` layout) com Ports & Adapters:** Isola regras de domínio e contratos da API externa e do disco, garantindo testes unitários em memória (`FakeRepository`).
2. **Processamento Single-Node (Parquet + DuckDB):** Evita complexidade distribuída desnecessária para volumes de megabytes/gigabytes, tratando o Datalake como sistema de dados derivados reprocessável.
3. **Verificação Mensal com Detecção de Mudanças (RNF-04):** A orquestração rodará todo último dia do mês (`0 0 L * *`) consultando metadados do CKAN (`last_modified` / `hash`). Se não houver alterações ou novos recursos, o pipeline encerra de forma idempotente (*no-op*) sem reprocessar a camada analítica sem necessidade.

## Consequências
* **Positivas:** Alta testabilidade, zero desperdício de processamento nos 11 meses sem atualização anual, e capacidade de capturar retificações ou publicações antecipadas com atraso máximo de 1 mês.
* **Trade-offs:** Exige persistir um registro leve de estado dos metadados já ingeridos (que será coberto pelo adaptador/dlt nas próximas etapas).
