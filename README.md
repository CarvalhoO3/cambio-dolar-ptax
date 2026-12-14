# US$ 2.000 de viagem, pagos em reais: o dólar e o euro de 2012 a 2026

[English version](README.en.md)

Dentro de um mesmo ano, a cotação do dólar oscilou 24,4% entre o dia mais barato e o mais caro, na mediana de 2012 a 2025. Num custo de US$ 2.000, em reais da época, essa oscilação teve mediana de **R$ 1.854**. Como são só 14 anos, calculei o intervalo de 95% dessa mediana por bootstrap: de R$ 1.102 a R$ 2.173. A conta usa a PTAX, a cotação de referência do Banco Central.

A medida é a distância entre os dois extremos e não olha qual veio primeiro. Em 2025, o dia mais caro foi 02/01/2025 (R$ 6,21, a máxima da série inteira), e o dólar não voltou a esse valor no resto do ano; o ano fechou em queda. Os valores em reais também juntam anos com dólar em patamares bem diferentes, por isso o percentual compara melhor um ano com outro.

| Número | O que mede |
|---|---|
| 24,4% | distância mediana, no mesmo ano, entre o dólar mais barato e o mais caro (de 10,8% a 62,9%, este em 2015) |
| R$ 3.910 e R$ 11.171 | o pacote de US$ 2.000 na cotação média de 2012 e de 2025 |
| 37,2% | quanto o pacote de 2025 ficou mais caro que o de 2012 depois de descontar o IPCA |
| 18,7% e 18,5% | as duas maiores altas do dólar em 30 dias: 2015 e de 23/10/2026 a 23/11/2026 |

No [painel](https://carvalhoo3.github.io/cambio-dolar-ptax/painel.html) você digita o valor da viagem, escolhe a moeda e vê quanto ela custaria em cada ano, além da cotação dia a dia com as maiores altas e quedas marcadas.

![US$ 2.000 no dia mais barato e no mais caro de cada ano](graficos/faixa_no_ano.png)

São dados históricos; não servem para dizer quando comprar moeda e não são recomendação de investimento.

## Antes de fechar o orçamento de uma viagem

Para quem monta o orçamento de uma viagem com meses de antecedência ou paga fornecedor no exterior, os números sugerem quatro pontos. O câmbio oscila bastante dentro do ano: a distância entre o dia mais barato e o mais caro teve mediana de 24,4% e chegou a 62,9% em 2015. Em reais da época, no pacote de US$ 2.000, a mediana dessa distância foi R$ 1.854, e o maior valor, R$ 3.832, veio em 2020. Dar prazo curto a qualquer preço convertido, porque em 30 dias o dólar já subiu 18,7%; agência de turismo ou empresa que passa um valor em reais de um custo em dólar pode dizer até quando ele vale. Comparar anos em reais de hoje: na cotação da época o pacote ficou 2,9 vezes mais caro de 2012 a 2025, e descontado o IPCA a alta foi de 37,2%. E somar o IOF e a margem de quem vende, que deixam o valor pago no cartão ou no balcão acima da PTAX.

## De onde vêm as cotações

Banco Central do Brasil: cotações PTAX de fechamento (taxa de venda) do dólar e do euro pela [API Olinda de PTAX](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/), e IPCA mensal pela [série 433 do SGS](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json). São 3.749 dias úteis por moeda, de 02/01/2012 a 07/12/2026. As comparações entre anos usam os 14 anos completos, 2012 a 2025, e 2026 aparece como ano em andamento. O IPCA vai até out/2026, o último publicado quando o script rodou.

A série começa em 2012 porque em julho de 2011 a PTAX passou a ser a média de quatro consultas diárias aos dealers de câmbio (Circular 3.506); o primeiro ano inteiro depois disso deixa toda a série com a mesma regra. Entram só o boletim de fechamento e a taxa de venda, a mesma da série 1 do SGS.

Licença: Open Data Commons Open Database License (ODbL), conforme as páginas no Portal de Dados Abertos do BC: [Taxas de Câmbio, todos os boletins diários](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios) (inclui o euro) e [Dólar comercial, cotações diárias](https://dadosabertos.bcb.gov.br/dataset/dolar-americano-usd-todos-os-boletins-diarios). A ODbL permite usar e compartilhar com crédito à fonte, e tabelas derivadas compartilhadas seguem a mesma licença. A série 433 não tem página própria no portal; outras séries do IPCA no SGS aparecem lá com ODbL, e a [Política de Privacidade e Termos de Uso do BC](https://www.bcb.gov.br/acessoinformacao/politicaprivacidade) permite reproduzir o conteúdo dos serviços digitais do BC citando a fonte. O IPCA é calculado pelo IBGE; o SGS só republica.

Antes das contas, o script procura datas repetidas, cotações vazias, fora de faixa ou em fim de semana, buracos entre cotações, datas que só uma moeda tem e meses sem IPCA. A API trouxe 23/04/2025 duas vezes, com a mesma cotação, nas duas moedas, e ficou uma. Também comparei o dólar da Olinda com a série 1 do SGS: os 252 dias de 2025 batem, sem nenhuma diferença.

## Três contas por trás dos números

### A maior alta e a maior queda em 30 dias de cada ano

Três CTEs encadeadas em [`sql/04_movimentos_30_dias.sql`](sql/04_movimentos_30_dias.sql). A última numera os dias de cada ano com `ROW_NUMBER()` e fica só com o maior movimento, para não contar o mesmo episódio em dias seguidos:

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

A maior alta foi de 18,7%, de 25/08/2015 a 24/09/2015 (R$ 3,53 para R$ 4,19, ou R$ 1.321 a mais no pacote). A segunda, de 18,5%, é de 23/10/2026 a 23/11/2026 (R$ 1.866 a mais). A maior queda foi de 15,6%, de 11/05/2020 a 10/06/2020 (R$ 1.812 a menos). Dos 13 anos completos com comparação, o dólar fechou em alta em 9 e em queda em 4; a maior alta anual foi a de 2015 (47,0%) e a maior queda, a de 2016 (16,5%).

Movimento grande também aparece no dia a dia: o desvio padrão da variação diária do dólar foi maior em 2020 (1,28 ponto percentual) e menor em 2012 (0,63), e de 2012 a 2025 o dólar variou mais de 1% em 702 dias úteis, 20,0% dos dias, de 17 em 2017 a 98 em 2015.

### O dólar em reais de hoje

Em [`sql/00_views.sql`](sql/00_views.sql), `exp(SUM(ln(1 + ipca)) OVER (ORDER BY mes))` acumula o IPCA mês a mês, já que o SQLite não tem função de produto. O pacote de 2012 equivale a R$ 8.601 de hoje e o de 2025, a R$ 11.803. O dólar corrigido teve o pico em mai/2020 (R$ 8,19) e o ponto mais baixo em fev/2012 (R$ 3,85); em out/2026 estava em R$ 5,13, 9,8% abaixo da média corrigida do período (R$ 5,68). A variação diária usa `LAG`:

```sql
SELECT moeda, data, venda,
       100.0 * (venda / LAG(venda) OVER (PARTITION BY moeda ORDER BY data) - 1) AS var_pct
FROM cotacoes;
```

### O euro segue o dólar?

Uma regressão linear em numpy da variação diária do euro sobre a do dólar, nos 3.516 dias úteis de 2012 a 2025: num dia em que o dólar subiu 1% contra o real, o euro subiu em média 0,86%. A correlação foi 0,85, e o R² de 72% indica que a variação do dólar acompanha cerca de 72% da variação diária do euro; o restante a regressão não explica. Se não houvesse relação nenhuma, uma inclinação assim apareceria com chance menor que 0,001 (teste t da inclinação), e o intervalo de 95% da inclinação vai de 0,84 a 0,88. Para quem paga em euro, a oscilação medida no dólar serve de referência, sem cobrir tudo. Na média de cada ano, o euro custou de 5,4% (2022) a 32,9% (2013) a mais que o dólar, e o pacote de € 2.000 foi de R$ 5.021 em 2012 para R$ 12.619 em 2025.

![Quanto custou um pacote de US$ 2.000, ano a ano](graficos/pacote_viagem.png)

## Até onde a conta vai

- A PTAX é a média do mercado interbancário. Os valores em reais servem para comparar anos; o preço de balcão é outro.
- O custo do pacote no ano usa a média das cotações diárias. Ninguém compra na média, e por isso a consulta `03_pacote_viagem.sql` traz também o dia mais barato e o mais caro.
- Na correção pela inflação, a média de cada mês é multiplicada pelo IPCA acumulado até out/2026, e o valor anual é a média desses meses. Em 2026 entram só os 10 meses com IPCA.
- Na variação em 30 dias, cada dia útil é comparado com o último dia útil até 30 dias corridos antes.
- A volatilidade é o desvio padrão amostral da variação diária. Em 2012 o primeiro dia não tem variação, e o ano não tem variação anual, porque a base começa nele.
- O intervalo da mediana trata cada ano como uma observação: com 14 anos ele fica largo. O intervalo da inclinação supõe dias independentes; como o câmbio tem semanas calmas e semanas agitadas em sequência, o intervalo verdadeiro deve ser um pouco mais largo que o calculado.

## Escolhas que fiz

Comecei a série em 2012 mesmo com a API tendo cotações mais antigas. Perdi anos interessantes, mas misturar a PTAX antiga com a calculada pela regra de 2011 deixaria a comparação entre anos com duas réguas diferentes.

Nos movimentos de 30 dias, uma lista dos maiores valores da série inteira teria no topo vários dias seguidos do mesmo episódio. Por isso guardo só o maior de cada ano com `ROW_NUMBER()`, e cada linha da tabela é um episódio diferente.

Resumi a diferença dentro do ano pela mediana dos 14 anos. Para dar um intervalo a ela com tão poucas observações, escolhi o bootstrap com semente fixa: rodando o script de novo, o intervalo sai igual.

Errei uma vez no painel: o simulador recalculava a diferença de 2020 a partir de valores já arredondados e mostrava R$ 1 a menos que o `numeros.json`. Troquei a conta para usar as colunas do CSV, e os dois passaram a bater.

## Depois daqui

- Trocar o erro padrão da regressão por um robusto à volatilidade que muda no tempo (Newey-West), para ver quanto o intervalo da inclinação alarga.
- Somar IOF e uma margem típica de casa de câmbio no simulador, deixando claro de onde vem cada taxa.
- Agendar a atualização mensal, para o ano em andamento e o IPCA entrarem sem rodar nada à mão.

## Comandos

```
python -m pip install pandas matplotlib requests
python -I analise.py
```

Na primeira vez o script baixa os dados para `dados/`, fora do git; depois usa os arquivos baixados (apague a pasta para atualizar até hoje). Saem as 6 consultas da pasta [`sql/`](sql/) em CSV em `resultados/`, os números do texto em `resultados/numeros.json` e `resultados/conclusoes.md`, os gráficos em [`graficos/`](graficos/) e o `painel.html`, montado a partir de `painel_modelo.html` com os dados de `resultados/painel_dados.json`. Feito com SQL (SQLite, CTE e funções de janela), Python, pandas, numpy, matplotlib, requests e HTML/CSS/JavaScript.

O código está sob a [licença MIT](LICENSE). Os dados do Banco Central seguem a ODbL, com crédito à fonte.
