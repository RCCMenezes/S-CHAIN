"""Painel das previsões: faturação e quantidade por produto, por armazém."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html
from dash.dash_table.Format import Format, Group, Scheme

import formatos as f
from dados import AMBOS, BASE, FATURACAO, QUANTIDADE, TODOS, ler_vendas, series_mensais

PORTA = 8067

VENDAS = ler_vendas()
HIST = series_mensais(VENDAS)
PREV = pd.read_parquet(BASE / "resultados" / "previsoes.parquet")
DATA_MAX = VENDAS["data"].max()
FIM = HIST["mes"].max()
if PREV["mes"].min() != FIM + pd.DateOffset(months=1):
    raise SystemExit("As previsões não correspondem aos dados atuais. Corra gerar_previsoes.py.")
PRIMEIRO, ULTIMO = PREV["mes"].min(), PREV["mes"].max()
N_MESES = PREV["horizonte"].max()
PRODUTOS = sorted(PREV.loc[PREV["medida"] == QUANTIDADE, "produto"].unique())
ARMAZENS = sorted(set(PREV["armazem"]) - {AMBOS})
OPCOES_ARMAZEM = [{"label": "Os dois armazéns", "value": AMBOS}] + [
    {"label": f"Armazém {a}", "value": a} for a in ARMAZENS]
PRODUTO_INICIAL = (PREV[(PREV["medida"] == QUANTIDADE) & (PREV["armazem"] == AMBOS)]
                   .groupby("produto")["p50"].sum().idxmax())

ACCENT, TEXT, MUTED, FAINT = "#6FE7C0", "#F5F4EE", "#B9BAB0", "#84867B"
BLUE, LARANJA, GRID = "#7AA2FF", "#FF9166", "rgba(255,255,255,0.07)"
FONTS = ("https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700"
         "&family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap")
CELL = {"padding": "10px 12px", "fontFamily": "IBM Plex Sans, sans-serif", "fontSize": 13,
        "textAlign": "right", "backgroundColor": "#0E110C", "color": TEXT,
        "border": "1px solid rgba(255,255,255,0.06)"}
HEADER = {"fontWeight": "600", "backgroundColor": "#12150F", "color": MUTED,
          "border": "1px solid rgba(255,255,255,0.08)", "fontSize": 12}
FORMATO = Format(group=Group.yes, groups=3, group_delimiter=".", decimal_delimiter=",",
                 precision=2, scheme=Scheme.fixed)


def cortar(x):
    """Valor cortado (não arredondado) a 2 casas, numérico para a tabela ordenar bem."""
    return None if pd.isna(x) else float(f.numero(x).replace(".", "").replace(",", "."))


def filtrar(df, medida, armazem, produto):
    return df[(df["medida"] == medida) & (df["armazem"] == armazem) & (df["produto"] == produto)].sort_values("mes")


def estilo(fig, titulo, altura, eixo_y):
    fig.update_layout(
        template="plotly_dark", height=altura, title=titulo, separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "IBM Plex Sans, sans-serif", "size": 12, "color": MUTED},
        title_font={"family": "Space Grotesk, sans-serif", "size": 16, "color": TEXT},
        title_x=0.01, margin=dict(l=60, r=30, t=64, b=50),
        legend={"orientation": "h", "y": -0.18, "x": 0},
        hoverlabel={"bgcolor": "#12150F", "font": {"color": TEXT}},
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=GRID, automargin=True)
    fig.update_yaxes(gridcolor=GRID, linecolor=GRID, automargin=True, title=eixo_y, tickformat=",")
    return fig


def cartao(titulo, valor, nota=None):
    return html.Div([html.Div(titulo, className="metric-title"), html.Div(valor, className="metric-value"),
                     html.Div(nota, className="metric-subtitle") if nota else None], className="metric-card")


def tabela(id_, colunas, dados, **extra):
    return dash_table.DataTable(
        id=id_, data=dados,
        columns=[{"name": n, "id": i} if texto else
                 {"name": n, "id": i, "type": "numeric", "format": FORMATO} for n, i, texto in colunas],
        style_table={"overflowX": "auto"}, style_cell=CELL, style_header=HEADER, **extra)


def grafico(id_, fig):
    return html.Div(dcc.Graph(id=id_, figure=fig, config={"displaylogo": False}), className="panel")


def detalhe(medida, armazem, produto):
    h, p = filtrar(HIST, medida, armazem, produto), filtrar(PREV, medida, armazem, produto)
    fmt = f.euros if medida == FATURACAO else f.numero
    unidade = "Euros" if medida == FATURACAO else "Unidades"
    um = p.iloc[0]

    fig = go.Figure()
    fig.add_scatter(x=h["mes"], y=h["valor"], mode="lines+markers", name="Real", marker={"size": 5},
                    line={"color": BLUE, "width": 2}, customdata=h["valor"].map(fmt),
                    hovertemplate="%{x|%m/%Y}<br>Real: %{customdata}<extra></extra>")
    fig.add_scatter(x=p["mes"], y=p["p90"], mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=p["mes"], y=p["p10"], mode="lines", line={"width": 0}, fill="tonexty", name="P10–P90",
                    fillcolor="rgba(111,231,192,0.18)", hoverinfo="skip")
    fig.add_scatter(x=p["mes"], y=p["p50"], mode="lines+markers", name="Previsão P50", marker={"size": 8},
                    line={"color": ACCENT, "width": 3},
                    customdata=list(zip(p["p10"].map(fmt), p["p50"].map(fmt), p["p90"].map(fmt))),
                    hovertemplate="%{x|%m/%Y}<br>P50: %{customdata[1]}<br>P10: %{customdata[0]}"
                                  "<br>P90: %{customdata[2]}<extra></extra>")
    estilo(fig, "Histórico e previsão", 460, unidade).update_xaxes(tickformat="%m/%Y")

    tend = go.Figure(go.Bar(
        x=p["mes"], y=p["tendencia_mensal_pct"], customdata=p["tendencia_mensal_pct"].map(f.percentagem),
        marker_color=[ACCENT if v >= 0 else LARANJA for v in p["tendencia_mensal_pct"]],
        hovertemplate="%{x|%m/%Y}<br>%{customdata}<extra></extra>"))
    estilo(tend, "Variação prevista face ao mês anterior", 360, "%").update_xaxes(tickformat="%m/%Y", dtick="M1")

    linhas = [{"mes": f.mes(r.mes), "p10": cortar(r.p10), "p50": cortar(r.p50), "p90": cortar(r.p90),
               "tend": cortar(r.tendencia_mensal_pct), "real": cortar(r.face_ultimo_real_pct)}
              for r in p.itertuples()]
    return [
        html.Div([
            cartao("Vendas últimos 3 meses", fmt(h["valor"].tail(3).sum())),
            cartao("Último mês real", fmt(h["valor"].iloc[-1]), f.mes(FIM)),
            cartao("Previsão próximo mês", fmt(um["p50"]), f"P50 de {f.mes(um['mes'])}"),
            cartao("Intervalo P10–P90", [fmt(um["p10"]), " –", html.Br(), fmt(um["p90"])], f.mes(um["mes"])),
        ], className="metric-grid"),
        grafico("g-prev", fig), grafico("g-tend", tend),
        html.Div([html.H3("Previsão mês a mês"),
                  tabela("t-det", [("Mês", "mes", True), ("P10", "p10", False), ("P50", "p50", False),
                                   ("P90", "p90", False), ("Face ao mês anterior (%)", "tend", False),
                                   ("Face ao último mês real (%)", "real", False)], linhas)], className="panel"),
    ]


def carteira(armazem):
    q = PREV[(PREV["medida"] == QUANTIDADE) & (PREV["armazem"] == armazem)]
    h1 = q[q["horizonte"] == 1].set_index("produto")
    t = h1[["ultimo_mes_real", "p10", "p50", "p90", "tendencia_mensal_pct"]].join(
        q.groupby("produto")["p50"].sum().rename("soma")).sort_values("p50", ascending=False)
    top = t.head(20)
    fig = go.Figure(go.Bar(x=top["p50"], y=top.index, orientation="h", marker_color=ACCENT,
                           customdata=top["p50"].map(f.numero),
                           hovertemplate="%{y}<br>P50: %{customdata}<extra></extra>"))
    estilo(fig, f"20 produtos com maior previsão em {f.mes(PRIMEIRO)}", 560, None)
    fig.update_yaxes(autorange="reversed", tickformat=None)
    fig.update_xaxes(tickformat=",", title="Unidades (P50)")
    linhas = [{"produto": r.Index, "real": cortar(r.ultimo_mes_real), "p10": cortar(r.p10), "p50": cortar(r.p50),
               "p90": cortar(r.p90), "tend": cortar(r.tendencia_mensal_pct), "soma": cortar(r.soma)}
              for r in t.itertuples()]
    return [
        html.Div([
            cartao("Produtos com previsão", f.numero(len(t), 0)),
            cartao("Vendas do último mês real", f.numero(t["ultimo_mes_real"].sum()), f"Unidades, {f.mes(FIM)}"),
            cartao("Soma dos P50", f.numero(t["p50"].sum()), f"Unidades, {f.mes(PRIMEIRO)}"),
            cartao("Produtos em alta", f.numero((t["tendencia_mensal_pct"] > 0).sum(), 0), "P50 acima do último mês real"),
        ], className="metric-grid"),
        grafico("g-top", fig),
        html.Div([html.H3("Todos os produtos"),
                  tabela("t-cart", [("Produto", "produto", True), (f"Real {f.mes(FIM)}", "real", False),
                                    ("P10", "p10", False), ("P50", "p50", False), ("P90", "p90", False),
                                    ("Face ao último mês (%)", "tend", False),
                                    (f"Soma P50 {N_MESES} meses", "soma", False)], linhas,
                         sort_action="native", filter_action="native", page_size=20,
                         filter_options={"placeholder_text": "filtrar"},
                         style_filter={"backgroundColor": "#0A0D0B", "color": TEXT})], className="panel"),
    ]


def lateral(com_produto, nota):
    return html.Div([
        html.Label("Armazém"),
        dcc.Dropdown(id="armazem", options=OPCOES_ARMAZEM, value=AMBOS, clearable=False, searchable=False),
        html.Div([html.Label("Produto", style={"marginTop": "18px"}),
                  dcc.Dropdown(id="produto", options=PRODUTOS, value=PRODUTO_INICIAL, clearable=False)],
                 style={} if com_produto else {"display": "none"}),
        html.Div([html.B("Vendas: "), f"{f.data(VENDAS['data'].min())} a {f.data(DATA_MAX)}", html.Br(),
                  html.B("Previsão: "), f"{f.mes(PRIMEIRO)} a {f.mes(ULTIMO)}", html.Br(), nota], className="side-note"),
    ], className="sidebar")


FAIXA = "P50 é o valor central. Entre P10 e P90 espera-se 80 % dos casos. "
SEPARADAS = "Os dois armazéns têm previsão própria, que pode não ser igual à soma de A1 e A2."
NOTAS = {
    FATURACAO: FAIXA + "Valores sem imposto (IVA), portes e notas de crédito. " + SEPARADAS,
    QUANTIDADE: FAIXA + "Unidades vendidas, sem notas de crédito. " + SEPARADAS,
    "carteira": "Unidades vendidas por produto, sem notas de crédito. Somar os P50 dos produtos tende a dar um total abaixo do real.",
}

app = Dash(__name__, suppress_callback_exceptions=True, external_stylesheets=[FONTS])
app.title = "Chronos — previsão de vendas"
app.layout = html.Div([
    html.Header([
        html.Div([html.Span(className="brand-mark"), "CHRONOS"], className="brand"),
        html.Div([html.Span(f"Dados até {f.data(DATA_MAX)}"), html.Span(f"{len(PRODUTOS)} produtos"),
                  html.Span(f"{len(ARMAZENS)} armazéns")], className="header-meta"),
    ], className="header"),
    html.Section([
        html.Span([html.Span(className="dot"), "Amazon Chronos-2 · previsão probabilística"], className="pill"),
        html.H1("Previsão de Vendas"),
        html.P(f"Previsão mensal de {f.mes(PRIMEIRO)} a {f.mes(ULTIMO)}: faturação e quantidade por produto, "
               "em cada armazém, com intervalo P10–P90.", className="lead"),
    ], className="hero"),
    html.Div(dcc.Tabs(id="tabs", value=FATURACAO, className="tabs", children=[
        dcc.Tab(label=n, value=v, className="tab", selected_className="tab--selected")
        for n, v in [("Faturação", FATURACAO), ("Produto", QUANTIDADE), ("Carteira", "carteira")]]),
        className="tabs-wrap"),
    html.Div(id="pagina", className="page-body"),
    html.Footer([html.Div("CHRONOS FORECAST", className="footer-brand"),
                 html.Div("Amazon Chronos-2 · P10 / P50 / P90 · execução local")], className="footer"),
], className="app")


@app.callback(Output("pagina", "children"), Input("tabs", "value"))
def pagina(tab):
    return html.Div([lateral(tab == QUANTIDADE, NOTAS[tab]), html.Div(id="conteudo", className="content")],
                    className="layout")


@app.callback(Output("conteudo", "children"), Input("tabs", "value"), Input("armazem", "value"), Input("produto", "value"))
def conteudo(tab, armazem, produto):
    if tab == "carteira":
        return carteira(armazem)
    return detalhe(tab, armazem, TODOS if tab == FATURACAO else produto)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=PORTA, debug=False)
