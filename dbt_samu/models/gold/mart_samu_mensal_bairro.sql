{{
  config(
    materialized='table',
    post_hook="COPY {{ this }} TO 'data/gold/{{ this.name }}.parquet' (FORMAT PARQUET)"
  )
}}

select
    mes_referencia,
    municipio,
    bairro,
    count(*) as total_ocorrencias,
    round(avg(idade_anos), 1) as idade_media_anos
from {{ ref('stg_samu_ocorrencias') }}
group by 1, 2, 3
