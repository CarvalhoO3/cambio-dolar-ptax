-- Pergunta: qual o período coberto e onde ficaram o menor e o maior valor de cada moeda?
-- Uma linha por moeda (USD e EUR), cotação PTAX de venda do fechamento.
WITH ordenado AS (
    SELECT moeda, data, venda,
           ROW_NUMBER() OVER (PARTITION BY moeda ORDER BY data)        AS n_inicio,
           ROW_NUMBER() OVER (PARTITION BY moeda ORDER BY data DESC)   AS n_fim,
           ROW_NUMBER() OVER (PARTITION BY moeda ORDER BY venda)       AS n_min,
           ROW_NUMBER() OVER (PARTITION BY moeda ORDER BY venda DESC)  AS n_max
    FROM cotacoes
)
SELECT
    moeda,
    COUNT(*)                                       AS dias_uteis,
    MAX(CASE WHEN n_inicio = 1 THEN data END)      AS primeira_data,
    MAX(CASE WHEN n_inicio = 1 THEN venda END)     AS primeira_cotacao,
    MAX(CASE WHEN n_fim = 1 THEN data END)         AS ultima_data,
    MAX(CASE WHEN n_fim = 1 THEN venda END)        AS ultima_cotacao,
    MAX(CASE WHEN n_min = 1 THEN data END)         AS data_minima,
    MAX(CASE WHEN n_min = 1 THEN venda END)        AS cotacao_minima,
    MAX(CASE WHEN n_max = 1 THEN data END)         AS data_maxima,
    MAX(CASE WHEN n_max = 1 THEN venda END)        AS cotacao_maxima,
    ROUND(100.0 * (MAX(CASE WHEN n_fim = 1 THEN venda END)
                 / MAX(CASE WHEN n_inicio = 1 THEN venda END) - 1), 1) AS variacao_periodo_pct
FROM ordenado
GROUP BY moeda
ORDER BY moeda DESC;
