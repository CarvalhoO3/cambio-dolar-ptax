-- Pergunta: quais foram as maiores altas e quedas do dólar em 30 dias?
-- Para cada dia útil, compara com a cotação do último dia útil até 30 dias corridos antes.
-- Para não repetir o mesmo episódio em dias seguidos, fica a maior alta e a maior queda
-- de cada ano; o analise.py ordena e mostra as maiores.
WITH janela AS (
    SELECT
        c.data,
        CAST(substr(c.data, 1, 4) AS INTEGER) AS ano,
        c.venda,
        (SELECT c2.data FROM cotacoes c2
          WHERE c2.moeda = 'USD' AND c2.data <= date(c.data, '-30 days')
          ORDER BY c2.data DESC LIMIT 1)       AS data_base,
        (SELECT c2.venda FROM cotacoes c2
          WHERE c2.moeda = 'USD' AND c2.data <= date(c.data, '-30 days')
          ORDER BY c2.data DESC LIMIT 1)       AS venda_base
    FROM cotacoes c
    WHERE c.moeda = 'USD'
),
var AS (
    SELECT *, 100.0 * (venda / venda_base - 1) AS var_30d_pct
    FROM janela
    WHERE venda_base IS NOT NULL
),
ranqueado AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY ano ORDER BY var_30d_pct DESC) AS n_alta,
           ROW_NUMBER() OVER (PARTITION BY ano ORDER BY var_30d_pct)      AS n_queda
    FROM var
)
SELECT
    ano,
    CASE WHEN n_alta = 1 THEN 'alta' ELSE 'queda' END AS tipo,
    data_base   AS de,
    data        AS ate,
    ROUND(venda_base, 4) AS cotacao_de,
    ROUND(venda, 4)      AS cotacao_ate,
    ROUND(var_30d_pct, 1) AS variacao_30d_pct,
    ROUND(2000 * (venda - venda_base)) AS efeito_em_usd2000_reais
FROM ranqueado
WHERE n_alta = 1 OR n_queda = 1
ORDER BY tipo, variacao_30d_pct DESC;
