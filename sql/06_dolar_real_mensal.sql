-- Pergunta: descontada a inflação brasileira, o dólar de hoje é caro ou barato perto do passado?
-- Dólar médio de cada mês em reais da época e corrigido pelo IPCA até o último mês publicado.
SELECT
    mes,
    ROUND(dolar_medio, 4)          AS dolar_medio,
    ROUND(dolar_reais_de_hoje, 4)  AS dolar_reais_de_hoje
FROM dolar_mensal_real
ORDER BY mes;
