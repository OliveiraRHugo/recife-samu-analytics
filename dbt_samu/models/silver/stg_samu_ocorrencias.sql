{{
  config(
    materialized='table',
    post_hook="COPY {{ this }} TO 'data/silver/{{ this.name }}.parquet' (FORMAT PARQUET)"
  )
}}

with bronze_raw as (
    select *
    from read_parquet(
        'data/bronze/samu_raw/samu_csv_*/*.parquet',
        union_by_name=true,
        filename=true
    )
),

cleaned as (
    select
        md5(
            coalesce(cast(_source_resource_id as varchar), '') || '|' ||
            coalesce(cast(data as varchar), '') || '|' ||
            coalesce(cast(hora_minuto as varchar), '') || '|' ||
            coalesce(cast(bairro as varchar), '') || '|' ||
            coalesce(cast(tipo as varchar), '') || '|' ||
            coalesce(cast(subtipo as varchar), '') || '|' ||
            coalesce(cast(idade as varchar), '')
        ) as ocorrencia_sk,

        try_cast(data as date) as data_ocorrencia,
        date_trunc('month', try_cast(data as date))::date as mes_referencia,
        nullif(trim(cast(hora_minuto as varchar)), '') as hora_minuto,

        coalesce(upper(nullif(trim(cast(municipio as varchar)), '')), 'NAO INFORMADO') as municipio,
        coalesce(upper(nullif(trim(cast(bairro as varchar)), '')), 'NAO INFORMADO') as bairro,

        coalesce(upper(nullif(trim(cast(origem_chamado as varchar)), '')), 'NAO INFORMADO') as origem_chamado,

        coalesce(upper(nullif(trim(cast(tipo as varchar)), '')), 'NAO INFORMADO') as tipo_ocorrencia_raw,
        case
            when upper(trim(cast(tipo as varchar))) in ('EXTERNA', 'CAUSAS EXTERNAS') then 'CAUSAS EXTERNAS'
            when upper(trim(cast(tipo as varchar))) in ('GERAIS', 'GERAIS/OUTROS') then 'GERAIS'
            else coalesce(upper(nullif(trim(cast(tipo as varchar)), '')), 'NAO INFORMADO')
        end as tipo_ocorrencia,

        coalesce(upper(nullif(trim(cast(subtipo as varchar)), '')), 'NAO INFORMADO') as subtipo_ocorrencia,

        case
            when upper(trim(cast(sexo as varchar))) in ('M', 'MASCULINO') then 'MASCULINO'
            when upper(trim(cast(sexo as varchar))) in ('F', 'FEMININO') then 'FEMININO'
            else 'NAO INFORMADO'
        end as sexo,

        case
            when try_cast(replace(cast(idade as varchar), ',', '.') as integer) between 0 and 120
            then try_cast(replace(cast(idade as varchar), ',', '.') as integer)
            else null
        end as idade_anos,

        coalesce(upper(nullif(trim(cast(motivo_finalizacao as varchar)), '')), 'NAO INFORMADO') as motivo_finalizacao,

        coalesce(upper(nullif(trim(cast(motivo_desfecho as varchar)), '')), 'NAO INFORMADO') as motivo_desfecho_raw,
        case
            when upper(trim(cast(motivo_desfecho as varchar))) like '%CONCLU%XITO%'
            then 'OCORRENCIA CONCLUIDA COM EXITO'
            else coalesce(upper(nullif(trim(cast(motivo_desfecho as varchar)), '')), 'NAO INFORMADO')
        end as motivo_desfecho,

        cast(_source_resource_id as varchar) as source_resource_id,
        cast(_source_dataset_title as varchar) as source_dataset_title,
        try_cast(_ingested_at as timestamp) as ingested_at

    from bronze_raw
    where try_cast(data as date) is not null
    qualify row_number() over (partition by ocorrencia_sk order by ingested_at desc) = 1
)

select * from cleaned
