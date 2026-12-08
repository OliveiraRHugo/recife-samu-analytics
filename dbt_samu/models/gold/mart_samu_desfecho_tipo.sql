{{
  config(
    materialized='table',
    post_hook="COPY {{ this }} TO 'data/gold/{{ this.name }}.parquet' (FORMAT PARQUET)"
  )
}}

select
    mes_referencia,
    tipo_ocorrencia,
    motivo_desfecho,
    sexo,
    count(*) as total_ocorrencias
from {{ ref('stg_samu_ocorrencias') }}
group by 1, 2, 3, 4
