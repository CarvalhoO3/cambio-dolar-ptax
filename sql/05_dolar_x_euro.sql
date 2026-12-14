-- Pergunta: o euro e o dólar andam juntos? Quanto o euro custou a mais que o dólar?
-- Por ano: média das duas, quanto o euro valeu em dólares (paridade implícita = EUR/USD)
-- e a correlação das variações diárias das duas moedas contra o real.
WITH pares AS (
    SELECT u.ano, u.var_pct AS vu, e.var_pct AS ve, u.venda AS usd, e.venda AS eur
    FROM variacao_diaria u
    JOIN variacao_diaria e ON e.data = u.data AND e.moeda = 'EUR'
    WHERE u.moeda = 'USD'
),
por_ano AS (
    SELECT ano,
           AVG(usd) AS usd_medio, AVG(eur) AS eur_medio, AVG(eur / usd) AS paridade,
           COUNT(vu * ve) AS n, AVG(vu) AS mu, AVG(ve) AS me, AVG(vu * ve) AS muv,
           AVG(vu * vu) AS mu2, AVG(ve * ve) AS me2
    FROM pares
    GROUP BY ano
)
SELECT
    ano,
    CASE WHEN ano = (SELECT MAX(ano) FROM por_ano) THEN 1 ELSE 0 END AS parcial,
    ROUND(usd_medio, 4)                          AS dolar_medio,
    ROUND(eur_medio, 4)                          AS euro_medio,
    ROUND(paridade, 4)                           AS euro_em_dolares,
    ROUND(100.0 * (eur_medio / usd_medio - 1), 1) AS euro_mais_caro_pct,
    -- correlação de Pearson das variações diárias (1 = sobem e descem juntas)
    ROUND((muv - mu * me) / sqrt((mu2 - mu * mu) * (me2 - me * me)), 2) AS correlacao_diaria
FROM por_ano
ORDER BY ano;
