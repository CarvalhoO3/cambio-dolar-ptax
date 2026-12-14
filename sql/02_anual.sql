-- Pergunta: como cada moeda se comportou ano a ano?
-- Média, mínimo, máximo, variação no ano (último dia útil contra o último do ano anterior),
-- volatilidade (desvio padrão das variações diárias) e dias com variação acima de 1%.
-- O ano corrente aparece com parcial = 1 (ainda não fechou).
WITH base AS (
    SELECT moeda, ano, data, venda, var_pct,
           ROW_NUMBER() OVER (PARTITION BY moeda, ano ORDER BY data DESC) AS n_fim
    FROM variacao_diaria
),
por_ano AS (
    SELECT
        moeda, ano,
        COUNT(*)                                           AS dias_uteis,
        AVG(venda)                                         AS media,
        MIN(venda)                                         AS minima,
        MAX(venda)                                         AS maxima,
        MAX(CASE WHEN n_fim = 1 THEN venda END)            AS fechamento,
        COUNT(var_pct)                                     AS n_var,
        AVG(var_pct)                                       AS media_var,
        AVG(var_pct * var_pct)                             AS media_var2,
        SUM(CASE WHEN ABS(var_pct) > 1 THEN 1 ELSE 0 END)  AS dias_mais_1pct,
        SUM(CASE WHEN var_pct > 1 THEN 1 ELSE 0 END)       AS dias_alta_mais_1pct,
        SUM(CASE WHEN var_pct < -1 THEN 1 ELSE 0 END)      AS dias_queda_mais_1pct
    FROM base
    GROUP BY moeda, ano
)
SELECT
    moeda,
    ano,
    CASE WHEN ano = (SELECT MAX(ano) FROM por_ano) THEN 1 ELSE 0 END AS parcial,
    dias_uteis,
    ROUND(media, 4)                                           AS media,
    ROUND(minima, 4)                                          AS minima,
    ROUND(maxima, 4)                                          AS maxima,
    ROUND(fechamento, 4)                                      AS fechamento,
    -- variação no ano: só existe quando há o fechamento do ano anterior
    ROUND(100.0 * (fechamento / LAG(fechamento) OVER (PARTITION BY moeda ORDER BY ano) - 1), 1)
                                                              AS variacao_ano_pct,
    -- distância entre o dia mais barato e o mais caro do ano
    ROUND(100.0 * (maxima / minima - 1), 1)                   AS amplitude_pct,
    -- desvio padrão amostral das variações diárias, em pontos percentuais
    ROUND(sqrt((media_var2 - media_var * media_var) * n_var / (n_var - 1)), 3)
                                                              AS desvio_padrao_diario_pct,
    dias_mais_1pct,
    dias_alta_mais_1pct,
    dias_queda_mais_1pct,
    ROUND(100.0 * dias_mais_1pct / n_var, 1)                  AS pct_dias_mais_1pct
FROM por_ano
ORDER BY moeda DESC, ano;
