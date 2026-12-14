# USD 2,000 of travel, paid in Brazilian reais: the dollar and the euro, 2012 to 2026

[Versão em português](README.md)

Within the same year, buying USD 2,000 on the most expensive day cost **BRL 1,854 more** than on the cheapest day, at the 2012 to 2025 median. The rate used is PTAX, the Central Bank of Brazil reference rate.

| Number | What it measures |
|---|---|
| 24.4% | median gap, within a year, between the cheapest and the most expensive dollar (10.8% to 62.9%, the latter in 2015) |
| BRL 3,910 and BRL 11,171 | the USD 2,000 package at the 2012 and 2025 average rate |
| 37.2% | how much more the 2025 package cost than the 2012 one after Brazilian inflation (IPCA) |
| 18.7% and 18.5% | the two largest 30-day rises of the dollar: 2015 and 23/10/2026 to 23/11/2026 |

The [dashboard](https://carvalhoo3.github.io/cambio-dolar-ptax/painel.html) (in Portuguese) has a travel cost simulator and the daily rate with the largest moves marked.

![USD 2,000 on the cheapest and the most expensive day of each year](graficos/faixa_no_ano.png)

Historical data; not investment advice nor a suggestion of when to buy currency.

## Before closing a travel budget

Leave room in reais, give any converted price a short validity (the dollar has risen 18.7% in 30 days), compare years in today's reais, and add IOF tax and the seller's margin, which put card and cash prices above PTAX.

## Where the rates come from

Central Bank of Brazil: PTAX closing selling rates for USD and EUR from the [Olinda PTAX API](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/) and monthly IPCA from [SGS series 433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json), 02/01/2012 to 07/12/2026. License: Open Data Commons Open Database License (ODbL), as stated on the [exchange rates dataset page](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios) of the Central Bank open data portal.

## Three calculations behind the numbers

The 30-day moves come from three chained CTEs with `ROW_NUMBER()` in [`sql/04_movimentos_30_dias.sql`](sql/04_movimentos_30_dias.sql); inflation is accumulated with `exp(SUM(ln(1 + ipca)) OVER (ORDER BY mes))`; and a linear regression in numpy over 3,516 business days shows that on a day the dollar rose 1% against the real, the euro rose 0.86% on average (correlation 0.85, so the dollar explains about 72% of the euro's daily moves).

## Commands

```
python -m pip install pandas matplotlib requests
python -I analise.py
```

Built with SQL (SQLite), Python, pandas, numpy, matplotlib, HTML, CSS and JavaScript.
