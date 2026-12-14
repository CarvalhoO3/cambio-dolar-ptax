-- Pergunta: quanto um pacote fixo de US$ 2.000 ou € 2.000 custou em reais, ano a ano?
-- Custo na cotação média do ano, no dia mais barato e no mais caro do ano.
-- "em reais de hoje": média mensal do dólar corrigida pelo IPCA até o último mês publicado.
-- Valores sem IOF, spread de casa de câmbio ou taxa de cartão (veja o README).
WITH anual AS (
    SELECT moeda, CAST(substr(data, 1, 4) AS INTEGER) AS ano,
           AVG(venda) AS media, MIN(venda) AS minima, MAX(venda) AS maxima
    FROM cotacoes
    GROUP BY moeda, ano
),
real AS (
    SELECT CAST(substr(mes, 1, 4) AS INTEGER) AS ano,
           AVG(dolar_reais_de_hoje)            AS dolar_reais_de_hoje,
           COUNT(*)                            AS meses_com_ipca
    FROM dolar_mensal_real
    GROUP BY ano
)
SELECT
    u.ano,
    CASE WHEN u.ano = (SELECT MAX(ano) FROM anual) THEN 1 ELSE 0 END AS parcial,
    ROUND(2000 * u.media)                      AS usd2000_media,
    ROUND(2000 * u.minima)                     AS usd2000_dia_mais_barato,
    ROUND(2000 * u.maxima)                     AS usd2000_dia_mais_caro,
    ROUND(2000 * (u.maxima - u.minima))        AS usd2000_diferenca_no_ano,
    ROUND(2000 * e.media)                      AS eur2000_media,
    ROUND(2000 * e.minima)                     AS eur2000_dia_mais_barato,
    ROUND(2000 * e.maxima)                     AS eur2000_dia_mais_caro,
    ROUND(2000 * r.dolar_reais_de_hoje)        AS usd2000_reais_de_hoje,
    r.meses_com_ipca
FROM anual u
JOIN anual e ON e.ano = u.ano AND e.moeda = 'EUR'
LEFT JOIN real r ON r.ano = u.ano
WHERE u.moeda = 'USD'
ORDER BY u.ano;
