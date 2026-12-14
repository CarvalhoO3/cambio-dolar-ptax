-- Views de apoio (não geram CSV). O analise.py roda este arquivo antes das consultas.

-- Variação de um dia útil para o seguinte, por moeda.
-- LAG pega a cotação do dia útil anterior da mesma moeda.
DROP VIEW IF EXISTS variacao_diaria;
CREATE VIEW variacao_diaria AS
SELECT
    moeda,
    data,
    CAST(substr(data, 1, 4) AS INTEGER)                              AS ano,
    venda,
    100.0 * (venda / LAG(venda) OVER (PARTITION BY moeda ORDER BY data) - 1) AS var_pct
FROM cotacoes;

-- Índice do IPCA (base 1 no mês anterior ao início): produto acumulado de (1 + variação mensal).
-- SQLite não tem PRODUCT(); exp(soma de ln) dá o mesmo resultado.
DROP VIEW IF EXISTS ipca_indice;
CREATE VIEW ipca_indice AS
SELECT
    mes,
    var_pct,
    exp(SUM(ln(1 + var_pct / 100.0)) OVER (ORDER BY mes)) AS indice
FROM ipca;

-- Dólar médio de cada mês, em reais da época e em reais do último mês com IPCA publicado.
-- Só entram meses que já têm IPCA.
DROP VIEW IF EXISTS dolar_mensal_real;
CREATE VIEW dolar_mensal_real AS
WITH mensal AS (
    SELECT substr(data, 1, 7) AS mes, AVG(venda) AS dolar_medio
    FROM cotacoes
    WHERE moeda = 'USD'
    GROUP BY mes
)
SELECT
    m.mes,
    m.dolar_medio,
    i.indice,
    m.dolar_medio * (SELECT indice FROM ipca_indice ORDER BY mes DESC LIMIT 1) / i.indice
        AS dolar_reais_de_hoje
FROM mensal m
JOIN ipca_indice i ON i.mes = m.mes;
