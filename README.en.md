# Exchange rates and travel costs: the US dollar and the euro since 2012

[Versão em português](README.md)

**Question:** how much did a trip with a fixed price in US dollars or euros cost in Brazilian reais each year, and how much does that cost swing within a single year?

**Result in 30 seconds**

- Within the same year, USD 2,000 cost **BRL 1,854 more** on the most expensive day than on the cheapest one (median of 2012 to 2025, a 24.4% gap in the rate).
- At the yearly average rate, the package went from BRL 3,910 in 2012 to BRL 11,171 in 2025; after adjusting for Brazilian inflation (IPCA), it still got 37.2% more expensive.
- The largest 30-day rise of the dollar was 18.7%, in 2015. The second largest, 18.5%, happened between 23/10/2026 and 23/11/2026.

**[Open the dashboard](https://carvalhoo3.github.io/cambio-dolar-ptax/painel.html)** (in Portuguese)

![USD 2,000 on the cheapest and the most expensive day of each year](graficos/faixa_no_ano.png)

Analysis of historical data. It is not investment advice nor a suggestion of when to buy currency.

## What else the data shows

- **The euro follows the dollar, but not completely.** A linear regression in Python over 3,516 business days (2012 to 2025) shows that on a day the dollar rose 1% against the real, the euro rose 0.86% on average. The correlation was 0.85, so the dollar explains about 72% of the euro's daily moves.
- **Volatility peaked in 2020**, with a standard deviation of 1.28 percentage points in the dollar's daily change.

## Data

- Central Bank of Brazil: PTAX closing rates (selling rate) for USD and EUR from the [Olinda PTAX API](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/) and monthly IPCA from [SGS series 433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json). Daily rates from 02/01/2012 to 07/12/2026.
- License: Open Data Commons Open Database License (ODbL), as stated on the [exchange rates dataset page](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios) of the Central Bank open data portal.

## How it was built

Python downloads and checks the data, loads it into SQLite and answers each question with commented SQL queries in [`sql/`](sql/), using CTEs and window functions (`LAG`, `ROW_NUMBER`, `SUM OVER`). The same script runs the regression, writes the charts, `resultados/numeros.json` and the interactive dashboard, which includes a travel cost simulator.

## How to run

```
python -m pip install pandas matplotlib requests
python -I analise.py
```

Tools: SQL (SQLite), Python, pandas, numpy, matplotlib, HTML, CSS and JavaScript.
