-- Falha se existir qualquer idade fora do intervalo plausível (0 a 120)
select ocorrencia_sk, idade_anos
from {{ ref('stg_samu_ocorrencias') }}
where idade_anos is not null
  and (idade_anos < 0 or idade_anos > 120)
