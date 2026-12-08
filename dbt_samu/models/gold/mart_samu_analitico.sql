{{
  config(
    materialized='table',
    post_hook="COPY {{ this }} TO 'data/gold/{{ this.name }}.parquet' (FORMAT PARQUET)"
  )
}}

with base as (
    select
        extract(year from mes_referencia)::integer as ano,
        mes_referencia,
        municipio,
        bairro,
        tipo_ocorrencia,
        sexo,
        motivo_desfecho,
        case
            when idade_anos is null then 'NAO INFORMADO'
            when idade_anos < 18 then '00-17 ANOS'
            when idade_anos < 30 then '18-29 ANOS'
            when idade_anos < 45 then '30-44 ANOS'
            when idade_anos < 60 then '45-59 ANOS'
            else '60+ ANOS'
        end as faixa_etaria,
        idade_anos
    from {{ ref('stg_samu_ocorrencias') }}
)

select
    ano,
    mes_referencia,
    municipio,
    bairro,
    tipo_ocorrencia,
    faixa_etaria,
    sexo,
    motivo_desfecho,
    count(*) as total_ocorrencias,
    coalesce(sum(idade_anos), 0)::bigint as soma_idades,
    count(idade_anos)::bigint as qtd_idades_validas
from base
group by 1, 2, 3, 4, 5, 6, 7, 8
