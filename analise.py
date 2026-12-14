"""
Câmbio e custo de viagem: quanto o dólar e o euro (PTAX, Banco Central) custaram
em reais desde 2012, quanto eles balançam e quanto pesa a inflação.

O que faz:
1. Baixa (se ainda não estiverem em dados/) as cotações PTAX de fechamento do dólar
   e do euro pela API Olinda do Banco Central e o IPCA mensal (série 433 do SGS).
2. Confere os dados e grava num banco SQLite (dados/cambio.sqlite, recriado a cada execução).
3. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
4. Gera os gráficos em graficos/, resultados/numeros.json, resultados/conclusoes.md,
   resultados/painel_dados.json, o painel.html (a partir de painel_modelo.html)
   e a imagem linkedin-imagem.png.

Como rodar:  python -I analise.py
(para baixar tudo de novo, apague a pasta dados/ antes)

Análise de dados históricos. Não é recomendação de investimento nem de compra de moeda.
"""
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import requests

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "cambio.sqlite"

INICIO = date(2012, 1, 1)  # a PTAX tem a metodologia atual desde jul/2011; 2012 é o 1º ano inteiro
CONFERENCIA = {}  # resultado da conferência PTAX x SGS 1, vai para o numeros.json
PACOTE = 2000              # valor fixo do pacote de viagem, em dólares ou euros
OLINDA = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
          "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,"
          "dataFinalCotacao=@dataFinalCotacao)")
SGS_IPCA = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
SGS_DOLAR = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"  # só para conferência

# mesma identidade do portfólio; dólar e euro conferidos com o validador de paleta da skill dataviz
AZUL = "#0E5C6B"     # dólar (petróleo)
LARANJA = "#B4572A"  # euro (cobre)
CINZA = "#8A8478"
TEXTO = "#1C1B18"
GRAFITE = "#57524A"
MARCA_TEXTO = "#C8E06A"
PAPEL = "#F3EFE6"
GRADE = "#e6e9ed"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b0b8c1",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "text.color": TEXTO,
    "axes.labelcolor": "#444444",
    "xtick.color": "#444444",
    "ytick.color": "#444444",
})


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def reais(valor):
    return "R$ " + br(valor, 0)


def cotacao(valor):
    return "R$ " + br(valor, 2)


def data_br(iso):
    a, m, d = iso.split("-")
    return f"{d}/{m}/{a}"


def rotulo_mes(mes):
    ano, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]}/{ano}"


# ---------- 1. download ----------

def baixar():
    DADOS.mkdir(exist_ok=True)
    hoje = date.today()
    for moeda in ("USD", "EUR"):
        arquivo = DADOS / f"ptax_{moeda}.json"
        if arquivo.exists():
            continue
        print(f"Baixando PTAX {moeda}...")
        # a API Olinda não aceita @ e $ codificados; a URL vai montada à mão
        url = (f"{OLINDA}?@moeda='{moeda}'&@dataInicial='{INICIO:%m-%d-%Y}'"
               f"&@dataFinalCotacao='{hoje:%m-%d-%Y}'&$format=json"
               f"&$filter=tipoBoletim%20eq%20'Fechamento'"
               f"&$select=cotacaoVenda,dataHoraCotacao,tipoBoletim")
        r = requests.get(url, timeout=180)
        r.raise_for_status()
        arquivo.write_bytes(r.content)
    arquivo = DADOS / "ipca_433.json"
    if not arquivo.exists():
        print("Baixando IPCA (SGS 433)...")
        r = requests.get(SGS_IPCA, params={"formato": "json", "dataInicial": f"{INICIO:%d/%m/%Y}",
                                           "dataFinal": f"{hoje:%d/%m/%Y}"}, timeout=180)
        r.raise_for_status()
        arquivo.write_bytes(r.content)
    arquivo = DADOS / "sgs1_conferencia.json"
    if not arquivo.exists():
        # série 1 do SGS (dólar venda) de um ano fechado, para conferir contra a PTAX da Olinda
        r = requests.get(SGS_DOLAR, params={"formato": "json", "dataInicial": f"01/01/{hoje.year - 1}",
                                            "dataFinal": f"31/12/{hoje.year - 1}"}, timeout=180)
        r.raise_for_status()
        arquivo.write_bytes(r.content)


# ---------- 2. conferência e banco ----------

def carregar_banco():
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    print("Conferência dos dados")
    tabelas = []
    for moeda in ("USD", "EUR"):
        bruto = json.loads((DADOS / f"ptax_{moeda}.json").read_text(encoding="utf-8"))["value"]
        df = pd.DataFrame(bruto)
        boletins = set(df["tipoBoletim"])
        df["data"] = df["dataHoraCotacao"].str[:10]
        df["venda"] = pd.to_numeric(df["cotacaoVenda"], errors="coerce")
        repetidas = int(df["data"].duplicated().sum())
        CONFERENCIA[f"datas_repetidas_{moeda}"] = ", ".join(
            data_br(d) for d in sorted(set(df.loc[df["data"].duplicated(), "data"])))
        nulos = int(df["venda"].isna().sum())
        fora = int(((df["venda"] <= 0) | (df["venda"] > 20)).sum())
        dias_semana = int((pd.to_datetime(df["data"]).dt.day_of_week >= 5).sum())
        df = df.dropna(subset=["venda"]).drop_duplicates("data", keep="last")
        datas = pd.to_datetime(df["data"]).sort_values()
        maior_buraco = datas.diff().dt.days.max()
        print(f"  {moeda}: {len(df)} dias, de {df['data'].min()} a {df['data'].max()}; "
              f"boletins {sorted(boletins)}; {repetidas} datas repetidas; {nulos} cotações vazias; "
              f"{fora} fora da faixa 0-20; {dias_semana} em fim de semana; "
              f"maior intervalo entre cotações: {maior_buraco} dias")
        df["moeda"] = moeda
        tabelas.append(df[["moeda", "data", "venda"]])
    cot = pd.concat(tabelas)
    so_um = set(cot[cot.moeda == "USD"].data) ^ set(cot[cot.moeda == "EUR"].data)
    print(f"  Datas com só uma das duas moedas: {len(so_um)}")
    sgs = pd.DataFrame(json.loads((DADOS / "sgs1_conferencia.json").read_text(encoding="utf-8")))
    sgs["data"] = pd.to_datetime(sgs["data"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
    junto = sgs.merge(cot[cot.moeda == "USD"], on="data")
    diferentes = int((junto["valor"].astype(float) - junto["venda"]).abs().gt(1e-9).sum())
    print(f"  Conferência com a série 1 do SGS ({sgs['data'].str[:4].iloc[0]}): {len(sgs)} dias no SGS, "
          f"{len(junto)} encontrados na PTAX, {diferentes} com valor diferente")
    CONFERENCIA.update({"conferencia_sgs1_ano": sgs["data"].str[:4].iloc[0],
                        "conferencia_sgs1_dias": len(sgs), "conferencia_sgs1_encontrados": len(junto),
                        "conferencia_sgs1_diferentes": diferentes})
    cot.to_sql("cotacoes", con, index=False)
    con.execute("CREATE INDEX ix_cot ON cotacoes (moeda, data)")

    ipca = pd.DataFrame(json.loads((DADOS / "ipca_433.json").read_text(encoding="utf-8")))
    ipca["mes"] = pd.to_datetime(ipca["data"], format="%d/%m/%Y").dt.strftime("%Y-%m")
    ipca["var_pct"] = pd.to_numeric(ipca["valor"], errors="coerce")
    meses_esperados = pd.period_range(ipca["mes"].min(), ipca["mes"].max(), freq="M").astype(str)
    faltando = sorted(set(meses_esperados) - set(ipca["mes"]))
    print(f"  IPCA: {len(ipca)} meses, de {ipca['mes'].min()} a {ipca['mes'].max()}; "
          f"{int(ipca['var_pct'].isna().sum())} vazios; meses faltando: {faltando or 'nenhum'}; "
          f"variação mensal entre {ipca['var_pct'].min()}% e {ipca['var_pct'].max()}%")
    ipca[["mes", "var_pct"]].to_sql("ipca", con, index=False)
    con.commit()
    return con


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    con.executescript((SQL / "00_views.sql").read_text(encoding="utf-8"))
    resultados = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        if arquivo.stem == "00_views":
            continue
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        resultados[arquivo.stem] = df
        if arquivo.stem != "06_dolar_real_mensal":
            print(f"\n{arquivo.name}\n{df.to_string(index=False)}")
    diario = pd.read_sql_query(
        "SELECT data, MAX(CASE WHEN moeda='USD' THEN venda END) AS usd, "
        "MAX(CASE WHEN moeda='EUR' THEN venda END) AS eur FROM cotacoes GROUP BY data ORDER BY data",
        con)
    return resultados, diario


# ---------- 3. números e conclusões ----------

def calcular_numeros(r):
    geral = r["01_visao_geral"].set_index("moeda")
    anual = r["02_anual"]
    pacote = r["03_pacote_viagem"]
    mov = r["04_movimentos_30_dias"]
    de = r["05_dolar_x_euro"]
    real = r["06_dolar_real_mensal"]

    usd = anual[(anual.moeda == "USD") & (anual.parcial == 0)]
    eur = anual[(anual.moeda == "EUR") & (anual.parcial == 0)]
    pac = pacote[pacote.parcial == 0]
    ano_ini, ano_fim = int(pac.ano.min()), int(pac.ano.max())
    p_ini = pac[pac.ano == ano_ini].iloc[0]
    p_fim = pac[pac.ano == ano_fim].iloc[0]
    p_atual = pacote[pacote.parcial == 1].iloc[0]
    p_max = pac.loc[pac.usd2000_media.idxmax()]

    vol_max = usd.loc[usd.desvio_padrao_diario_pct.idxmax()]
    vol_min = usd.loc[usd.desvio_padrao_diario_pct.idxmin()]
    dias1_max = usd.loc[usd.dias_mais_1pct.idxmax()]
    dias1_min = usd.loc[usd.dias_mais_1pct.idxmin()]
    altas = mov[mov.tipo == "alta"].sort_values("variacao_30d_pct", ascending=False)
    quedas = mov[mov.tipo == "queda"].sort_values("variacao_30d_pct")
    alta, queda = altas.iloc[0], quedas.iloc[0]
    sobe_ano = usd[usd.variacao_ano_pct > 0]
    desce_ano = usd[usd.variacao_ano_pct < 0]
    de_cheio = de[de.parcial == 0]
    real_max = real.loc[real.dolar_reais_de_hoje.idxmax()]
    real_min = real.loc[real.dolar_reais_de_hoje.idxmin()]
    real_ult = real.iloc[-1]
    real_media = real.dolar_reais_de_hoje.mean()
    real_vs_media = 100 * (real_ult.dolar_reais_de_hoje / real_media - 1)
    alta2 = altas.iloc[1]

    t = {
        "periodo": f"{data_br(geral.loc['USD', 'primeira_data'])} a {data_br(geral.loc['USD', 'ultima_data'])}",
        "anos_completos": f"{ano_ini} a {ano_fim}",
        "n_anos_completos": int(len(pac)),
        "dias_uteis_usd": br(geral.loc["USD", "dias_uteis"], 0),
        "usd_primeiro": cotacao(geral.loc["USD", "primeira_cotacao"]),
        "usd_ultimo": cotacao(geral.loc["USD", "ultima_cotacao"]),
        "usd_ultima_data": data_br(geral.loc["USD", "ultima_data"]),
        "usd_max": cotacao(geral.loc["USD", "cotacao_maxima"]),
        "usd_max_data": data_br(geral.loc["USD", "data_maxima"]),
        "usd_min": cotacao(geral.loc["USD", "cotacao_minima"]),
        "usd_min_data": data_br(geral.loc["USD", "data_minima"]),
        "eur_ultimo": cotacao(geral.loc["EUR", "ultima_cotacao"]),
        "eur_max": cotacao(geral.loc["EUR", "cotacao_maxima"]),
        "eur_max_data": data_br(geral.loc["EUR", "data_maxima"]),
        # pacote de viagem
        "pacote_ano_ini": ano_ini,
        "pacote_ini": reais(p_ini.usd2000_media),
        "pacote_ano_fim": ano_fim,
        "pacote_fim": reais(p_fim.usd2000_media),
        "pacote_vezes": br(p_fim.usd2000_media / p_ini.usd2000_media, 1),
        "pacote_ini_reais_hoje": reais(p_ini.usd2000_reais_de_hoje),
        "pacote_fim_reais_hoje": reais(p_fim.usd2000_reais_de_hoje),
        "pacote_real_alta_pct": br(100 * (p_fim.usd2000_reais_de_hoje / p_ini.usd2000_reais_de_hoje - 1)),
        "pacote_max_ano": int(p_max.ano),
        "pacote_max": reais(p_max.usd2000_media),
        "pacote_atual_ano": int(p_atual.ano),
        "pacote_atual": reais(p_atual.usd2000_media),
        "pacote_eur_fim": reais(p_fim.eur2000_media),
        "pacote_eur_ini": reais(p_ini.eur2000_media),
        "diferenca_no_ano_mediana": reais(pac.usd2000_diferenca_no_ano.median()),
        "diferenca_no_ano_max": reais(pac.usd2000_diferenca_no_ano.max()),
        "diferenca_no_ano_max_ano": int(pac.loc[pac.usd2000_diferenca_no_ano.idxmax(), "ano"]),
        "amplitude_mediana_pct": br(usd.amplitude_pct.median()),
        "amplitude_min_pct": br(usd.amplitude_pct.min()),
        "amplitude_max_pct": br(usd.amplitude_pct.max()),
        "amplitude_max_ano": int(usd.loc[usd.amplitude_pct.idxmax(), "ano"]),
        # volatilidade
        "vol_max_ano": int(vol_max.ano),
        "vol_max": br(vol_max.desvio_padrao_diario_pct, 2),
        "vol_min_ano": int(vol_min.ano),
        "vol_min": br(vol_min.desvio_padrao_diario_pct, 2),
        "anos_dolar_subiu": int(len(sobe_ano)),
        "anos_dolar_caiu": int(len(desce_ano)),
        "anos_com_variacao": int(usd.variacao_ano_pct.notna().sum()),
        "maior_alta_ano": int(usd.loc[usd.variacao_ano_pct.idxmax(), "ano"]),
        "maior_alta_ano_pct": br(usd.variacao_ano_pct.max()),
        "maior_queda_ano": int(usd.loc[usd.variacao_ano_pct.idxmin(), "ano"]),
        "maior_queda_ano_pct": br(abs(usd.variacao_ano_pct.min())),
        # dias acima de 1%
        "dias1_total": int(usd.dias_mais_1pct.sum()),
        "dias1_media_ano": br(usd.dias_mais_1pct.mean(), 0),
        "dias1_pct_total": br(100 * usd.dias_mais_1pct.sum() / (usd.dias_uteis.sum() - 1)),
        "dias1_max_ano": int(dias1_max.ano),
        "dias1_max": int(dias1_max.dias_mais_1pct),
        "dias1_min_ano": int(dias1_min.ano),
        "dias1_min": int(dias1_min.dias_mais_1pct),
        "dias1_eur_media_ano": br(eur.dias_mais_1pct.mean(), 0),
        # 30 dias
        "alta30_pct": br(alta.variacao_30d_pct),
        "alta30_de": data_br(alta.de),
        "alta30_ate": data_br(alta.ate),
        "alta30_cot_de": cotacao(alta.cotacao_de),
        "alta30_cot_ate": cotacao(alta.cotacao_ate),
        "alta30_reais": reais(alta.efeito_em_usd2000_reais),
        "queda30_pct": br(abs(queda.variacao_30d_pct)),
        "queda30_de": data_br(queda.de),
        "queda30_ate": data_br(queda.ate),
        "queda30_reais": reais(abs(queda.efeito_em_usd2000_reais)),
        # dólar x euro
        "euro_mais_caro_min": br(de_cheio.euro_mais_caro_pct.min()),
        "euro_mais_caro_min_ano": int(de_cheio.loc[de_cheio.euro_mais_caro_pct.idxmin(), "ano"]),
        "euro_mais_caro_max": br(de_cheio.euro_mais_caro_pct.max()),
        "euro_mais_caro_max_ano": int(de_cheio.loc[de_cheio.euro_mais_caro_pct.idxmax(), "ano"]),
        "correlacao_mediana": br(de_cheio.correlacao_diaria.median(), 2),
        "correlacao_min": br(de_cheio.correlacao_diaria.min(), 2),
        "correlacao_max": br(de_cheio.correlacao_diaria.max(), 2),
        "vol_eur_mediana": br(eur.desvio_padrao_diario_pct.median(), 2),
        "vol_usd_mediana": br(usd.desvio_padrao_diario_pct.median(), 2),
        # dólar real
        "real_ultimo_mes": rotulo_mes(real_ult.mes),
        "real_max_mes": rotulo_mes(real_max.mes),
        "real_max": cotacao(real_max.dolar_reais_de_hoje),
        "real_max_nominal": cotacao(real_max.dolar_medio),
        "real_min_mes": rotulo_mes(real_min.mes),
        "real_min": cotacao(real_min.dolar_reais_de_hoje),
        "real_min_nominal": cotacao(real_min.dolar_medio),
        "real_ultimo": cotacao(real_ult.dolar_reais_de_hoje),
        "real_media": cotacao(real_media),
        "real_ultimo_vs_media_pct": br(abs(real_vs_media)),
        "real_ultimo_vs_media_lado": "abaixo" if real_vs_media < 0 else "acima",
        "meses_ipca_ano_atual": int(p_atual.meses_com_ipca),
        "alta30_2_pct": br(alta2.variacao_30d_pct),
        "alta30_2_de": data_br(alta2.de),
        "alta30_2_ate": data_br(alta2.ate),
        "alta30_2_reais": reais(alta2.efeito_em_usd2000_reais),
        **CONFERENCIA,
    }
    if t["pacote_max_ano"] == ano_fim:
        frase_max = f"{ano_fim} foi o ano mais caro da série."
    else:
        frase_max = f"O ano mais caro foi {t['pacote_max_ano']} ({t['pacote_max']})."

    conclusoes = [
        f"Pacote de US$ {br(PACOTE, 0)}: na cotação média do ano, custou {t['pacote_ini']} em "
        f"{ano_ini} e {t['pacote_fim']} em {ano_fim}, {t['pacote_vezes']} vezes mais. {frase_max} Em {t['pacote_atual_ano']}, até {t['usd_ultima_data']}, "
        f"a média dá {t['pacote_atual']}. O mesmo pacote em euros foi de {t['pacote_eur_ini']} para "
        f"{t['pacote_eur_fim']}.",
        f"Descontada a inflação (IPCA até {t['real_ultimo_mes']}), o pacote de {ano_ini} equivale a "
        f"{t['pacote_ini_reais_hoje']} em reais de hoje e o de {ano_fim} a {t['pacote_fim_reais_hoje']}: "
        f"mesmo assim ficou {t['pacote_real_alta_pct']}% mais caro. O dólar corrigido teve o pico em "
        f"{t['real_max_mes']} ({t['real_max']} em reais de hoje) e o ponto mais baixo em {t['real_min_mes']} "
        f"({t['real_min']}). Em {t['real_ultimo_mes']} estava em {t['real_ultimo']}, "
        f"{t['real_ultimo_vs_media_pct']}% {t['real_ultimo_vs_media_lado']} da média do período "
        f"corrigida ({t['real_media']}).",
        f"Dentro de um mesmo ano, a diferença entre o dia mais barato e o mais caro do dólar teve "
        f"mediana de {t['amplitude_mediana_pct']}% (de {t['amplitude_min_pct']}% a "
        f"{t['amplitude_max_pct']}%, este em {t['amplitude_max_ano']}). Em reais da época, num pacote "
        f"de US$ {br(PACOTE, 0)}, essa distância teve mediana de {t['diferenca_no_ano_mediana']} e "
        f"chegou a {t['diferenca_no_ano_max']} em {t['diferenca_no_ano_max_ano']}. A conta mede a "
        f"oscilação dentro do ano e não olha qual dos dois dias veio primeiro.",
        f"Em 30 dias, a maior alta foi de {t['alta30_pct']}% ({t['alta30_de']} a {t['alta30_ate']}, de "
        f"{t['alta30_cot_de']} para {t['alta30_cot_ate']}): {t['alta30_reais']} a mais no pacote de "
        f"US$ {br(PACOTE, 0)}. A segunda maior é recente: {t['alta30_2_pct']}% de {t['alta30_2_de']} a "
        f"{t['alta30_2_ate']} ({t['alta30_2_reais']} a mais). A maior queda foi de {t['queda30_pct']}% ({t['queda30_de']} a "
        f"{t['queda30_ate']}), {t['queda30_reais']} a menos. De {t['anos_com_variacao']} anos completos "
        f"com comparação, o dólar fechou em alta em {t['anos_dolar_subiu']} e em queda em "
        f"{t['anos_dolar_caiu']}; a maior alta anual foi em {t['maior_alta_ano']} "
        f"(alta de {t['maior_alta_ano_pct']}%) e a maior queda em {t['maior_queda_ano']} "
        f"(queda de {t['maior_queda_ano_pct']}%).",
        f"Volatilidade: o desvio padrão da variação diária do dólar foi maior em {t['vol_max_ano']} "
        f"({t['vol_max']} ponto percentual) e menor em {t['vol_min_ano']} ({t['vol_min']}). O dólar "
        f"variou mais de 1% (para cima ou para baixo) em {t['dias1_total']} dias úteis de {ano_ini} a "
        f"{ano_fim}, {t['dias1_pct_total']}% dos dias, em média {t['dias1_media_ano']} por ano: de "
        f"{t['dias1_min']} em {t['dias1_min_ano']} a {t['dias1_max']} em {t['dias1_max_ano']}.",
        f"Dólar x euro: na média de cada ano, o euro custou de {t['euro_mais_caro_min']}% "
        f"({t['euro_mais_caro_min_ano']}) a {t['euro_mais_caro_max']}% ({t['euro_mais_caro_max_ano']}) a mais "
        f"que o dólar. As duas moedas "
        f"andam juntas contra o real: a correlação das variações diárias teve mediana de "
        f"{t['correlacao_mediana']} por ano (de {t['correlacao_min']} a {t['correlacao_max']}). A "
        f"volatilidade diária mediana foi parecida: {t['vol_usd_mediana']} no dólar e "
        f"{t['vol_eur_mediana']} no euro; o euro passou de 1% em média {t['dias1_eur_media_ano']} dias por ano.",
    ]
    return t, conclusoes


# ---------- 4. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def eixo_limpo(ax):
    ax.grid(axis="y", color=GRADE)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)


def grafico_pacote(pacote, t):
    """Custo de US$ 2.000 na média de cada ano, nominal e em reais de hoje."""
    fig, ax = plt.subplots(figsize=(10, 4.8))
    anos = pacote["ano"].astype(int).tolist()
    x = range(len(anos))
    largura = 0.38
    ax.bar([i - largura / 2 for i in x], pacote["usd2000_media"], width=largura, color=AZUL,
           label="em reais da época (cotação média do ano)")
    ax.bar([i + largura / 2 for i in x], pacote["usd2000_reais_de_hoje"], width=largura,
           color=CINZA, label=f"corrigido pelo IPCA (reais de {t['real_ultimo_mes']})")
    for i, v in zip(x, pacote["usd2000_media"]):
        ax.text(i - largura / 2, v + 150, br(v / 1000, 1), ha="center", fontsize=8.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{a}*" if p else str(a) for a, p in zip(anos, pacote["parcial"])])
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"R$ {br(v / 1000, 0)} mil"))
    ax.set_ylim(0, pacote[["usd2000_media", "usd2000_reais_de_hoje"]].max().max() * 1.12)
    eixo_limpo(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    ax.set_title(f"Quanto custou um pacote de US$ 2.000, ano a ano\n"
                 f"rótulos em mil reais da época; * {t['pacote_atual_ano']} até {t['usd_ultima_data']}")
    salvar(fig, "pacote_viagem.png")


def grafico_cotacao(diario):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    d = pd.to_datetime(diario["data"])
    ax.plot(d, diario["eur"], color=LARANJA, linewidth=1.4, label="euro")
    ax.plot(d, diario["usd"], color=AZUL, linewidth=1.4, label="dólar")
    ax.text(d.iloc[-1], diario["eur"].iloc[-1], "  euro", color=TEXTO, va="center", fontsize=9.5)
    ax.text(d.iloc[-1], diario["usd"].iloc[-1], "  dólar", color=TEXTO, va="center", fontsize=9.5)
    ax.set_ylim(0, diario[["usd", "eur"]].max().max() * 1.1)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"R$ {br(v, 0)}"))
    eixo_limpo(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    ax.set_title("Cotação PTAX de venda, em reais (dia a dia)")
    salvar(fig, "cotacao_diaria.png")


def grafico_dolar_real(real, t):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    d = pd.to_datetime(real["mes"])
    ax.plot(d, real["dolar_reais_de_hoje"], color=CINZA, linewidth=2,
            label=f"corrigido pelo IPCA (reais de {t['real_ultimo_mes']})")
    ax.plot(d, real["dolar_medio"], color=AZUL, linewidth=2, label="em reais da época")
    ax.set_ylim(0, real["dolar_reais_de_hoje"].max() * 1.15)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"R$ {br(v, 0)}"))
    eixo_limpo(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    ax.set_title("Dólar médio do mês, com e sem a inflação brasileira")
    salvar(fig, "dolar_corrigido_ipca.png")


def grafico_volatilidade(anual):
    usd = anual[anual.moeda == "USD"]
    eur = anual[anual.moeda == "EUR"]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    anos = usd["ano"].astype(int).tolist()
    x = range(len(anos))
    largura = 0.38
    ax.bar([i - largura / 2 for i in x], usd["dias_mais_1pct"], width=largura, color=AZUL, label="dólar")
    ax.bar([i + largura / 2 for i in x], eur["dias_mais_1pct"], width=largura, color=LARANJA, label="euro")
    for i, v in zip(x, usd["dias_mais_1pct"]):
        ax.text(i - largura / 2, v + 0.8, str(int(v)), ha="center", fontsize=8.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{a}*" if p else str(a) for a, p in zip(anos, usd["parcial"])])
    eixo_limpo(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    ax.set_ylabel("dias úteis")
    ax.set_title("Dias em que a moeda subiu ou caiu mais de 1% contra o real\n* ano ainda em andamento")
    salvar(fig, "dias_mais_1pct.png")


def grafico_amplitude(pacote):
    """Dia mais barato x mais caro de cada ano para US$ 2.000."""
    fig, ax = plt.subplots(figsize=(10, 4.4))
    anos = pacote["ano"].astype(int).tolist()
    x = list(range(len(anos)))
    ax.vlines(x, pacote["usd2000_dia_mais_barato"], pacote["usd2000_dia_mais_caro"],
              color=AZUL, linewidth=6, alpha=0.35)
    ax.scatter(x, pacote["usd2000_dia_mais_barato"], color=AZUL, s=40, zorder=3, label="dia mais barato")
    ax.scatter(x, pacote["usd2000_dia_mais_caro"], color=TEXTO, s=40, zorder=3, label="dia mais caro")
    for i, (a, b) in enumerate(zip(pacote["usd2000_dia_mais_barato"], pacote["usd2000_dia_mais_caro"])):
        ax.text(i, b + 250, br((b - a) / 1000, 1), ha="center", fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{a}*" if p else str(a) for a, p in zip(anos, pacote["parcial"])])
    ax.set_ylim(0, pacote["usd2000_dia_mais_caro"].max() * 1.15)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"R$ {br(v / 1000, 0)} mil"))
    eixo_limpo(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    ax.set_title("US$ 2.000 no dia mais barato e no mais caro de cada ano\n"
                 "rótulo: diferença em mil reais; * ano ainda em andamento")
    salvar(fig, "faixa_no_ano.png")


def imagem_linkedin(pacote, t):
    """Imagem 1080x1350 para o post: o número principal e o gráfico que prova."""
    fig = plt.figure(figsize=(7.2, 9), dpi=150, facecolor=PAPEL)
    fig.text(0.07, 0.935, f"CÂMBIO · BANCO CENTRAL (PTAX) · {t['anos_completos'].upper()}",
             fontsize=11, color=GRAFITE, fontweight="bold")
    fig.text(0.07, 0.80, t["diferenca_no_ano_mediana"], fontsize=66, fontweight="bold", color=TEXTO)
    fig.text(0.07, 0.725, "de oscilação dentro do ano em US$ 2.000,\n"
             "do dia mais barato ao mais caro (mediana)",
             fontsize=15, color=TEXTO, linespacing=1.35)
    ax = fig.add_axes([0.11, 0.19, 0.83, 0.46], facecolor=PAPEL)
    anos = pacote["ano"].astype(int).tolist()
    x = list(range(len(anos)))
    cores = [CINZA if p else AZUL for p in pacote["parcial"]]
    ax.vlines(x, pacote["usd2000_dia_mais_barato"], pacote["usd2000_dia_mais_caro"], colors=cores, linewidth=11)
    ax.scatter(x, pacote["usd2000_media"], s=55, color=MARCA_TEXTO, edgecolor=TEXTO, linewidth=1.2, zorder=3)
    for i, (a, b) in enumerate(zip(pacote["usd2000_dia_mais_barato"], pacote["usd2000_dia_mais_caro"])):
        ax.text(i, b + 250, br((b - a) / 1000, 1), ha="center", fontsize=9, fontweight="bold", color=TEXTO)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{str(a)[2:]}*" if p else str(a)[2:] for a, p in zip(anos, pacote["parcial"])], fontsize=10.5)
    ax.set_ylim(0, pacote["usd2000_dia_mais_caro"].max() * 1.12)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "R$ 0" if v == 0 else f"R$ {br(v / 1000, 0)} mil"))
    ax.grid(axis="y", color="#D3D8CF")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=10.5)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color("#B9C0B4")
    fig.text(0.07, 0.675, "US$ 2.000 em reais, do dia mais barato ao mais caro de cada ano",
             fontsize=11.5, color=TEXTO, fontweight="bold")
    fig.text(0.07, 0.653, "ponto verde-limão: média do ano · rótulo: diferença em mil reais", fontsize=10, color=GRAFITE)
    fig.text(0.07, 0.135, f"* {t['pacote_atual_ano']} até {t['usd_ultima_data']}. Cotação PTAX de venda, sem IOF.",
             fontsize=9.5, color=GRAFITE)
    fig.text(0.07, 0.075, "Luan Carvalho · github.com/CarvalhoO3/cambio-dolar-ptax", fontsize=11.5,
             color=TEXTO, fontweight="bold")
    fig.text(0.07, 0.05, "SQL com funções de janela (SQLite) · Python · dados abertos do Banco Central",
             fontsize=10, color=GRAFITE)
    fig.savefig(PASTA / "linkedin-imagem.png", dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


# ---------- 5. dados e painel ----------

def registros(df):
    """DataFrame em lista de dicionários, com NaN virando null (JSON válido)."""
    return json.loads(df.to_json(orient="records", force_ascii=False))


def gerar_painel(t, conclusoes, r, diario):
    pacote = r["03_pacote_viagem"]
    dados = {
        "texto": t,
        "conclusoes": conclusoes,
        "pacote": registros(pacote),
        "anual": registros(r["02_anual"]),
        "movimentos_30d": registros(r["04_movimentos_30_dias"]),
        "dolar_x_euro": registros(r["05_dolar_x_euro"]),
        "dolar_real_mensal": registros(r["06_dolar_real_mensal"]),
        # série diária compacta: [data, dólar, euro]
        "diario": [[d, round(u, 4), round(e, 4) if pd.notna(e) else None]
                   for d, u, e in diario[["data", "usd", "eur"]].itertuples(index=False)],
    }
    texto_json = json.dumps(dados, ensure_ascii=False)
    (RESULTADOS / "painel_dados.json").write_text(texto_json, encoding="utf-8")

    # "régua" do topo: o último ano completo, do dia mais barato ao mais caro
    fim = pacote[pacote.ano == t["pacote_ano_fim"]].iloc[0]
    amp = r["02_anual"]
    amp = amp[(amp.moeda == "USD") & (amp.ano == t["pacote_ano_fim"])].iloc[0]
    barato, media, caro = fim.usd2000_dia_mais_barato, fim.usd2000_media, fim.usd2000_dia_mais_caro
    # espaço que não quebra entre "R$" e o número, para o valor não ficar partido em duas linhas
    valores = {k: v.replace("R$ ", "R$\u00a0") if isinstance(v, str) else v for k, v in t.items()}
    valores.update({
        "regua_ano": t["pacote_ano_fim"],
        "regua_barato": reais(barato),
        "regua_media": reais(media),
        "regua_caro": reais(caro),
        "regua_diferenca": reais(caro - barato),
        "regua_amplitude": br(amp.amplitude_pct, 1),
        "regua_media_pos": f"{100 * (media - barato) / (caro - barato):.1f}",
        "dados_json": texto_json.replace("</", "<\\/"),
    })
    # safe_substitute deixa "R$ " do JavaScript como está; depois confere se sobrou algum campo
    html = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8")).safe_substitute(valores)
    sobra = set(re.findall(r"\$([a-z_][a-z_0-9]*)", html))
    if sobra:
        raise SystemExit(f"painel_modelo.html tem campos sem valor: {sorted(sobra)}")
    (PASTA / "painel.html").write_text(html, encoding="utf-8")


def estatistica_euro_dolar(diario, t):
    """Regressão linear da variação diária do euro sobre a do dólar (anos completos).

    Responde: num dia em que o dólar sobe 1%, quanto o euro costuma subir? E quanto do
    da variação diária do euro acompanha a do dólar (R²)? O teste t usa a aproximação normal,
    que vale bem com milhares de dias.
    """
    import math
    import numpy as np
    d = diario.dropna(subset=["usd", "eur"]).copy()
    d["var_usd"] = 100 * d["usd"].pct_change()
    d["var_eur"] = 100 * d["eur"].pct_change()
    ano = d["data"].str[:4].astype(int)
    d = d[(ano >= int(t["pacote_ano_ini"])) & (ano <= int(t["pacote_ano_fim"]))].dropna()
    x, y = d["var_usd"].to_numpy(), d["var_eur"].to_numpy()
    n = len(x)
    inclinacao, intercepto = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    residuo = y - (intercepto + inclinacao * x)
    erro_padrao = math.sqrt((residuo ** 2).sum() / (n - 2) / ((x - x.mean()) ** 2).sum())
    estat_t = inclinacao / erro_padrao
    ic_inf, ic_sup = inclinacao - 1.96 * erro_padrao, inclinacao + 1.96 * erro_padrao
    p_valor = math.erfc(abs(estat_t) / math.sqrt(2))
    return {
        "reg_dias": f"{n:,}".replace(",", "."),
        "reg_periodo": f"{t['pacote_ano_ini']} a {t['pacote_ano_fim']}",
        "reg_inclinacao": br(inclinacao, 2),
        "reg_intercepto": br(intercepto, 3),
        "reg_correlacao": br(r, 2),
        "reg_r2_pct": br(100 * r * r, 0),
        "reg_t": br(estat_t, 1),
        "reg_ic_inf": br(ic_inf, 2),
        "reg_ic_sup": br(ic_sup, 2),
        "reg_p_valor": "menor que 0,001" if p_valor < 0.001 else br(p_valor, 3),
    }


def estatistica_amplitude(pacote):
    """Intervalo de 95% para a mediana da diferença no ano (bootstrap dos anos completos).

    Cada ano completo vira uma observação (14 valores). Sorteio os anos com reposição
    10.000 vezes, com semente fixa para o resultado se repetir, e fico com os percentis
    2,5 e 97,5 das medianas sorteadas.
    """
    import numpy as np
    valores = pacote[pacote.parcial == 0]["usd2000_diferenca_no_ano"].to_numpy()
    gerador = np.random.default_rng(20120101)
    sorteios = gerador.choice(valores, size=(10_000, len(valores)), replace=True)
    medianas = np.median(sorteios, axis=1)
    inf, sup = np.percentile(medianas, [2.5, 97.5])
    return {
        "diferenca_no_ano_ic_inf": reais(inf),
        "diferenca_no_ano_ic_sup": reais(sup),
        "bootstrap_sorteios": "10.000",
    }


def destaques(t):
    """Os 3 números do cartão do portfólio, com texto curto que se entende sozinho."""
    return [
        {"numero": t["diferenca_no_ano_mediana"],
         "texto": f"de oscilação dentro do ano em US$ 2.000, do dia mais barato ao mais caro "
                  f"(mediana em reais da época, {t['anos_completos']})"},
        {"numero": f"{t['pacote_real_alta_pct']}%",
         "texto": f"de alta do pacote de US$ 2.000 de {t['pacote_ano_ini']} a {t['pacote_ano_fim']}, já sem a inflação"},
        {"numero": f"{t['alta30_pct']}%",
         "texto": f"maior alta do dólar em 30 dias, de {t['alta30_de']} a {t['alta30_ate']}"},
    ]


def main():
    baixar()
    GRAFICOS.mkdir(exist_ok=True)
    con = carregar_banco()
    r, diario = rodar_consultas(con)
    con.close()

    t, conclusoes = calcular_numeros(r)
    t.update(estatistica_euro_dolar(diario, t))
    t.update(estatistica_amplitude(r["03_pacote_viagem"]))
    conclusoes.append(
        f"Estatística (regressão linear em Python, {t['reg_dias']} dias úteis de "
        f"{t['reg_periodo']}): num dia em que o dólar subiu 1% contra o real, o euro subiu em "
        f"média {t['reg_inclinacao']}%. A correlação diária no período todo foi "
        f"{t['reg_correlacao']}, e o R² de {t['reg_r2_pct']}% indica que a variação do dólar "
        f"acompanha cerca de {t['reg_r2_pct']}% da variação diária do euro; o restante a regressão "
        f"não explica. Se não houvesse relação nenhuma, uma inclinação assim apareceria com chance "
        f"{t['reg_p_valor']} (teste t da inclinação), e o intervalo de 95% da inclinação vai de {t['reg_ic_inf']} a {t['reg_ic_sup']}.")
    conclusoes.append(
        f"Intervalo da diferença no ano: com {t['bootstrap_sorteios']} sorteios dos "
        f"{t['n_anos_completos']} anos completos (bootstrap), o intervalo de 95% da mediana de "
        f"{t['diferenca_no_ano_mediana']} vai de {t['diferenca_no_ano_ic_inf']} a "
        f"{t['diferenca_no_ano_ic_sup']}. Com só {t['n_anos_completos']} anos, o intervalo é largo.")
    grafico_pacote(r["03_pacote_viagem"], t)
    grafico_cotacao(diario)
    grafico_dolar_real(r["06_dolar_real_mensal"], t)
    grafico_volatilidade(r["02_anual"])
    grafico_amplitude(r["03_pacote_viagem"])

    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"destaques": destaques(t), "texto": t, "conclusoes": conclusoes},
                   ensure_ascii=False, indent=2),
        encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1))
        + "\n\nAnálise de dados históricos. Não é recomendação de investimento.\n",
        encoding="utf-8")
    gerar_painel(t, conclusoes, r, diario)
    imagem_linkedin(r["03_pacote_viagem"], t)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/ e painel.html atualizados.")


if __name__ == "__main__":
    main()
