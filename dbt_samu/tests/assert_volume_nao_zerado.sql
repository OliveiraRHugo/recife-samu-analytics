-- Trust, but Verify: falha se a tabela Gold estiver vazia
select count(*) as total
from {{ ref('mart_samu_mensal_bairro') }}
having count(*) = 0
