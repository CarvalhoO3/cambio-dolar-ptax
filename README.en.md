# USD 2,000 of travel, paid in Brazilian reais: the dollar and the euro, 2012 to 2026

[Versão em português](README.md)

Within a single year, the dollar swung 24.4% between its cheapest and its most expensive day, at the 2012 to 2025 median. For a USD 2,000 cost, in reais of each year, that swing had a median of **BRL 1,854**. With only 14 years behind that median, I bootstrapped a 95% interval: BRL 1,102 to BRL 2,173.

The measure is the distance between the two extremes and ignores which came first. In 2025 the most expensive day was 02/01/2025 (BRL 6.21, the peak of the whole series), and the dollar never got back there for the rest of the year; the year closed lower. The BRL values also mix years with very different dollar levels, so the percentage is the better way to compare years. The rate used is PTAX, the Central Bank of Brazil reference rate.

| Number | What it measures |
|---|---|
| 24.4% | median gap, within a year, between the cheapest and the most expensive dollar (10.8% to 62.9%, the latter in 2015) |
| BRL 3,910 and BRL 11,171 | the USD 2,000 package at the 2012 and 2025 average rate |
| 37.2% | how much more the 2025 package cost than the 2012 one after Brazilian inflation (IPCA) |
| 18.7% and 18.5% | the two largest 30-day rises of the dollar: 2015 and 23/10/2026 to 23/11/2026 |

The [dashboard](https://carvalhoo3.github.io/cambio-dolar-ptax/painel.html) (in Portuguese) has a travel cost simulator and the daily rate with the largest moves marked.

![USD 2,000 on the cheapest and the most expensive day of each year](graficos/faixa_no_ano.png)

Historical data; not investment advice nor a suggestion of when to buy currency.

## Data and license

Central Bank of Brazil: PTAX closing selling rates for USD and EUR from the [Olinda PTAX API](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/) and monthly IPCA from [SGS series 433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json), 02/01/2012 to 07/12/2026, 3,749 business days per currency. The data is published under the Open Data Commons Open Database License (ODbL), as stated on the [exchange rates dataset page](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios) of the Central Bank open data portal. The code in this repository is under the [MIT license](LICENSE).

Before any calculation the script checks for repeated dates, empty or out-of-range rates, weekend dates, gaps and months without IPCA. The API returned 23/04/2025 twice with the same rate, so one copy was dropped. I also compared the Olinda dollar with SGS series 1: all 252 days of 2025 match.

## How the numbers are built

The 30-day moves use three chained CTEs in [`sql/04_movimentos_30_dias.sql`](sql/04_movimentos_30_dias.sql). Each business day is compared with the last business day at least 30 calendar days earlier, and `ROW_NUMBER() OVER (PARTITION BY ano ...)` keeps only the largest rise and fall of each year, so the same episode does not fill the list on consecutive days. Inflation is accumulated with `exp(SUM(ln(1 + ipca)) OVER (ORDER BY mes))`, since SQLite has no product aggregate; daily changes use `LAG`.

A linear regression in numpy over 3,516 business days shows that on a day the dollar rose 1% against the real, the euro rose 0.86% on average (95% interval 0.84 to 0.88, t-test p below 0.001). The correlation is 0.85, and the R² of 0.72 means dollar moves line up with about 72% of the variance in daily euro moves. If there were no relationship at all, a slope like this would show up with probability below 0.001.

## Limits

- PTAX is the interbank reference. Card and cash prices add IOF tax and the seller's margin.
- The bootstrap treats each year as one observation, so with 14 years the interval is wide.
- The regression interval assumes independent days. Exchange rates have calm and turbulent stretches, so the true interval is probably a bit wider.

## Choices I made

I started in 2012 on purpose: in July 2011 PTAX became the average of four daily dealer surveys (Circular 3,506), and mixing both rules would compare years with two different rulers. I summarised the within-year gap with the median and used a bootstrap with a fixed seed, so a rerun gives the same interval. One mistake I caught: the dashboard simulator recomputed the 2020 gap from rounded values and showed BRL 1 less than `numeros.json`; it now reads the CSV columns and both match.

## Next

Swap the regression standard error for a Newey-West one, add IOF and a typical exchange-house margin to the simulator with their sources, and schedule a monthly refresh.

## Run it

```
python -m pip install pandas matplotlib requests
python -I analise.py
```

Built with SQL (SQLite, CTEs and window functions), Python, pandas, numpy, matplotlib, HTML, CSS and JavaScript.
