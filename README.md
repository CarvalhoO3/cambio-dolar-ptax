# Câmbio e custo de viagem: o dólar e o euro desde 2012

[English version](README.en.md)

**Pergunta:** quanto uma viagem com valor fixo em dólar ou euro custou em reais a cada ano, e quanto esse valor balança dentro de um mesmo ano?

**Resultado em 30 segundos**

- No mesmo ano, US$ 2.000 custaram **R$ 1.854 a mais** no dia mais caro do que no mais barato (mediana de 2012 a 2025, diferença de 24,4% na cotação).
- Na média do ano, o pacote foi de R$ 3.910 em 2012 para R$ 11.171 em 2025; descontada a inflação, ficou 37,2% mais caro.
- A maior alta do dólar em 30 dias foi de 18,7%, em 2015. A segunda maior, de 18,5%, foi entre 23/10/2026 e 23/11/2026.

**[Ver o painel](https://carvalhoo3.github.io/cambio-dolar-ptax/painel.html)**

![US$ 2.000 no dia mais barato e no mais caro de cada ano](graficos/faixa_no_ano.png)

**O que dá para fazer com isso:** quem planeja uma viagem paga em dólar com meses de antecedência pode deixar uma folga no orçamento, porque dentro de um ano a cotação variou de 10,8% a 62,9% entre o dia mais barato e o mais caro. Agências de turismo e empresas que pagam fornecedores lá fora podem usar a mesma conta para dizer até quando um orçamento em reais vale. A cotação usada aqui é a de referência do Banco Central; no balcão e no cartão entram ainda IOF e a margem da casa de câmbio ou do banco.

Análise de dados históricos. Não é recomendação de investimento nem de quando comprar moeda.

## Perguntas

1. Quanto um pacote fixo de US$ 2.000 ou € 2.000 custou em reais, ano a ano, e quanto ele custa corrigido pela inflação.
2. Dentro de um mesmo ano, qual a distância entre o dia mais barato e o mais caro.
3. Quais foram as maiores altas e quedas do dólar em 30 dias.
4. Quão volátil foi cada ano (desvio padrão da variação diária) e em quantos dias o dólar subiu ou caiu mais de 1%.
5. O euro e o dólar andam juntos contra o real?
6. Descontada a inflação brasileira (IPCA), o dólar de hoje está alto ou baixo perto do passado?

## Dados

- **Fonte:** Banco Central do Brasil. Cotações PTAX de fechamento (taxa de venda) do dólar e do euro pela [API Olinda de PTAX](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/) e IPCA mensal pela [série 433 do SGS](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json).
- **Licença:** Open Data Commons Open Database License (ODbL), conforme as páginas dos conjuntos no Portal de Dados Abertos do BC: [Taxas de Câmbio, todos os boletins diários](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios) (inclui o euro) e [Dólar comercial, cotações diárias](https://dadosabertos.bcb.gov.br/dataset/dolar-americano-usd-todos-os-boletins-diarios). A ODbL permite usar e compartilhar com crédito à fonte; tabelas derivadas compartilhadas seguem a mesma licença. A série 433 não tem página própria no portal; outras séries do IPCA no SGS aparecem lá com ODbL, e a [Política de Privacidade e Termos de Uso do BC](https://www.bcb.gov.br/acessoinformacao/politicaprivacidade) permite reproduzir o conteúdo dos serviços digitais do BC citando a fonte. O IPCA é calculado pelo IBGE; o SGS só republica.
- **Período:** cotações diárias de 02/01/2012 a 07/12/2026 (3.749 dias úteis por moeda). As comparações entre anos usam os 14 anos completos, de 2012 a 2025; 2026 aparece marcado como ano em andamento. O IPCA vai até out/2026, o último publicado quando o script rodou. O script baixa até a data em que for rodado.
- **Por que começar em 2012:** em julho de 2011 a PTAX passou a ser a média de quatro consultas diárias aos dealers de câmbio (Circular 3.506). Começar no primeiro ano inteiro depois disso deixa toda a série com a mesma regra.
- **Filtros:** só o boletim de fechamento de cada dia e só a taxa de venda (a mesma da série 1 do SGS).

As cotações baixadas ficam em `dados/`, fora do repositório. Ficam no repositório os resultados agregados (`resultados/`).

## O que foi feito

1. **Download:** o `analise.py` baixa as duas moedas da API Olinda, o IPCA da série 433 e, só para conferência, um ano da série 1 do SGS (dólar venda).
2. **Conferência:** antes das contas, o script mostra datas repetidas, cotações vazias ou fora de faixa, cotações em fim de semana, o maior intervalo entre cotações, datas que só uma das moedas tem e meses faltando no IPCA. Também compara o dólar da Olinda com a série 1 do SGS: em 2025, os 252 dias batem, sem nenhuma diferença.
3. **Banco SQLite** com duas tabelas (`cotacoes` e `ipca`) e três views em [`sql/00_views.sql`](sql/00_views.sql): variação diária (com `LAG`), índice acumulado do IPCA (com `exp(SUM(ln(...)))` em janela) e dólar mensal corrigido.
4. **6 consultas SQL comentadas** na pasta [`sql/`](sql/):
   - `01_visao_geral.sql`: período, primeira e última cotação, mínima e máxima de cada moeda
   - `02_anual.sql`: média, mínima, máxima, variação no ano, amplitude, desvio padrão diário e dias com variação acima de 1%
   - `03_pacote_viagem.sql`: US$ 2.000 e € 2.000 em reais na média, no dia mais barato e no mais caro de cada ano, e em reais de hoje
   - `04_movimentos_30_dias.sql`: maior alta e maior queda do dólar em 30 dias corridos, por ano
   - `05_dolar_x_euro.sql`: quanto o euro custou a mais que o dólar e a correlação das variações diárias
   - `06_dolar_real_mensal.sql`: dólar médio do mês, nominal e corrigido pelo IPCA
5. **Gráficos** em [`graficos/`](graficos/), feitos com matplotlib.
6. **Painel interativo** de uma página ([`painel.html`](painel.html)), gerado pelo script a partir de `painel_modelo.html`: simulador em que a pessoa digita o valor da viagem e escolhe a moeda, cotação dia a dia com escolha de período e as maiores altas e quedas em 30 dias marcadas, dólar com e sem a inflação, balanço de cada ano e tabelas ordenáveis. Os gráficos são desenhados no navegador a partir dos dados em `resultados/painel_dados.json`; sem JavaScript, o painel mostra os PNG de `graficos/`.
7. **Estatística em Python:** regressão linear da variação diária do euro sobre a do dólar, com correlação, R² e teste t (detalhes abaixo).
8. Cada consulta vira um CSV em `resultados/`. Os números do texto ficam em `resultados/numeros.json`.

![Quanto custou um pacote de US$ 2.000, ano a ano](graficos/pacote_viagem.png)

## SQL em destaque

As maiores altas e quedas do dólar em 30 dias ([`sql/04_movimentos_30_dias.sql`](sql/04_movimentos_30_dias.sql)) saem de três CTEs encadeadas. A última numera os dias de cada ano com `ROW_NUMBER()` para ficar só com o maior movimento de cada ano, sem contar o mesmo episódio em dias seguidos:

```sql
WITH janela AS (
    SELECT c.data,
           CAST(substr(c.data, 1, 4) AS INTEGER) AS ano,
           c.venda,
           (SELECT c2.venda FROM cotacoes c2
             WHERE c2.moeda = 'USD' AND c2.data <= date(c.data, '-30 days')
             ORDER BY c2.data DESC LIMIT 1) AS venda_base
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
SELECT ano, data, ROUND(var_30d_pct, 1) AS variacao_30d_pct
FROM ranqueado
WHERE n_alta = 1 OR n_queda = 1;
```

O arquivo completo também traz a data de início de cada movimento e o efeito em reais no pacote de US$ 2.000. A correção pela inflação usa outra janela, em [`sql/00_views.sql`](sql/00_views.sql): `exp(SUM(ln(1 + ipca)) OVER (ORDER BY mes))` acumula o IPCA mês a mês, já que o SQLite não tem uma função de produto. A variação diária usa `LAG`, que pega a cotação do dia útil anterior da mesma moeda:

```sql
SELECT moeda, data, venda,
       100.0 * (venda / LAG(venda) OVER (PARTITION BY moeda ORDER BY data) - 1) AS var_pct
FROM cotacoes;
```

## Estatística: o euro acompanha o dólar?

O `analise.py` faz uma regressão linear (com numpy) da variação diária do euro sobre a variação diária do dólar, nos 3.516 dias úteis de 2012 a 2025. O que o resultado diz:

- Num dia em que o dólar subiu 1% contra o real, o euro subiu em média **0,86%**.
- A correlação foi 0,85. Elevada ao quadrado, dá que o dólar explica cerca de **72%** do sobe e desce diário do euro; o resto vem da relação entre euro e dólar lá fora.
- O teste t da inclinação dá chance menor que 0,001 de uma relação assim aparecer por acaso.

Para quem paga em euro, isso quer dizer que a folga do orçamento em dólar serve de ponto de partida, mas não cobre tudo, porque uma parte do movimento do euro vem da relação entre euro e dólar lá fora. Os números ficam em `resultados/numeros.json` (campos `reg_*`).

## Cuidados nas contas

- **Cotação de referência.** A PTAX é a média do mercado interbancário. Quem compra dólar em espécie ou paga no cartão paga mais, por causa do IOF e da margem de quem vende. Os valores em reais aqui servem para comparar anos, não como preço de balcão.
- **Pacote na média do ano.** "Custo do pacote no ano" usa a média das cotações diárias do ano. Ninguém compra na média; por isso a tabela traz também o dia mais barato e o mais caro.
- **Correção pela inflação.** A média de cada mês é multiplicada pelo IPCA acumulado até o último mês publicado (out/2026). O valor anual em reais de hoje é a média desses meses. Em 2026 entram só os 10 meses com IPCA.
- **Variação em 30 dias.** Cada dia útil é comparado com o último dia útil até 30 dias corridos antes. Para não contar o mesmo episódio em dias seguidos, fica só a maior alta e a maior queda de cada ano.
- **Volatilidade.** É o desvio padrão amostral da variação diária, em pontos percentuais. Em 2012 o primeiro dia não tem variação (não há cotação anterior na base).
- **Variação no ano.** Último dia útil do ano contra o último do ano anterior. Como a base começa em 2012, esse ano não tem variação anual.
- **Correlação descreve, não explica.** Dólar e euro sobem juntos contra o real em boa parte dos dias, mas a conta não diz por quê.
- **Dado repetido.** A API trouxe a data 23/04/2025 duas vezes, com a mesma cotação, nas duas moedas. Fica uma.

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md`):

<!-- CONCLUSOES:INICIO -->
1. Pacote de US$ 2.000: na cotação média do ano, custou R$ 3.910 em 2012 e R$ 11.171 em 2025, 2,9 vezes mais. 2025 foi o ano mais caro da série. Em 2026, até 07/12/2026, a média dá R$ 10.398. O mesmo pacote em euros foi de R$ 5.021 para R$ 12.619.
2. Descontada a inflação (IPCA até out/2026), o pacote de 2012 equivale a R$ 8.601 em reais de hoje e o de 2025 a R$ 11.803: mesmo assim ficou 37,2% mais caro. O dólar corrigido teve o pico em mai/2020 (R$ 8,19 em reais de hoje) e o ponto mais baixo em fev/2012 (R$ 3,85). Em out/2026 estava em R$ 5,13, 9,8% abaixo da média do período corrigida (R$ 5,68).
3. Dentro de um mesmo ano, a diferença entre o dia mais barato e o mais caro do dólar teve mediana de 24,4% (de 10,8% a 62,9%, este em 2015). Para US$ 2.000, isso foi uma diferença mediana de R$ 1.854 no mesmo ano, chegando a R$ 3.832 em 2020.
4. Em 30 dias, a maior alta foi de 18,7% (25/08/2015 a 24/09/2015, de R$ 3,53 para R$ 4,19): R$ 1.321 a mais no pacote de US$ 2.000. A segunda maior é recente: 18,5% de 23/10/2026 a 23/11/2026 (R$ 1.866 a mais). A maior queda foi de 15,6% (11/05/2020 a 10/06/2020), R$ 1.812 a menos. De 13 anos completos com comparação, o dólar fechou em alta em 9 e em queda em 4; a maior alta anual foi em 2015 (alta de 47,0%) e a maior queda em 2016 (queda de 16,5%).
5. Volatilidade: o desvio padrão da variação diária do dólar foi maior em 2020 (1,28 ponto percentual) e menor em 2012 (0,63). O dólar variou mais de 1% (para cima ou para baixo) em 702 dias úteis de 2012 a 2025, 20,0% dos dias, em média 50 por ano: de 17 em 2017 a 98 em 2015.
6. Dólar x euro: na média de cada ano, o euro custou de 5,4% (2022) a 32,9% (2013) a mais que o dólar. As duas moedas andam juntas contra o real: a correlação das variações diárias teve mediana de 0,86 por ano (de 0,60 a 0,93). A volatilidade diária mediana foi parecida: 0,80 no dólar e 0,85 no euro; o euro passou de 1% em média 52 dias por ano.
7. Estatística (regressão linear em Python, 3.516 dias úteis de 2012 a 2025): num dia em que o dólar subiu 1% contra o real, o euro subiu em média 0,86%. A correlação diária no período todo foi 0,85, então o dólar explica cerca de 72% do sobe e desce diário do euro; o resto vem da relação entre euro e dólar lá fora. A chance de uma relação assim aparecer por acaso é menor que 0,001 (teste t da inclinação).
<!-- CONCLUSOES:FIM -->

![Dólar médio do mês, com e sem a inflação brasileira](graficos/dolar_corrigido_ipca.png)

![Dias em que a moeda subiu ou caiu mais de 1%](graficos/dias_mais_1pct.png)

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas, matplotlib e requests, e de internet na primeira vez:

```
python -m pip install pandas matplotlib requests
python -I analise.py
```

Na primeira execução o script baixa os dados para `dados/` (alguns segundos). Depois ele usa os arquivos já baixados; para atualizar até o dia de hoje, apague a pasta `dados/` e rode de novo. O `-I` faz o Python ignorar pacotes instalados só para o seu usuário; se aparecer "No module named pandas", use um ambiente virtual (`python -m venv .venv`) ou rode sem o `-I`.

O comando gera `graficos/`, `resultados/` e `painel.html` (a partir do modelo `painel_modelo.html`).

## Ferramentas

SQL (SQLite, com CTE e funções de janela), Python, pandas, numpy (regressão linear), matplotlib, requests (API do Banco Central), HTML/CSS/JavaScript.

## O que eu faria com isso

Para quem monta o orçamento de uma viagem ou paga fornecedor no exterior (não é sobre quando comprar moeda):

1. **Deixar folga no orçamento em reais.** Dentro de um mesmo ano, a distância entre o dia mais barato e o mais caro do dólar teve mediana de 24,4% e chegou a 62,9% em 2015. Para US$ 2.000, a mediana foi R$ 1.854.
2. **Dar prazo curto a orçamento convertido.** Em 30 dias o dólar já subiu 18,7%. Quem passa um preço em reais de um custo em dólar pode dizer até quando o valor vale.
3. **Comparar anos em reais de hoje.** Na cotação da época o pacote ficou 2,9 vezes mais caro de 2012 a 2025; descontado o IPCA, a alta foi de 37,2%.
4. **Somar IOF e a margem de quem vende.** A PTAX é a cotação de referência do Banco Central; no cartão e no balcão o valor pago fica acima dela.
