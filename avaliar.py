"""Mede o erro da previsão no passado, comparando com duas regras simples.

Para cada corte, o modelo só vê as vendas até esse mês e prevê os 6 seguintes, já conhecidos.
Erro = soma dos desvios absolutos a dividir pela soma das vendas reais.
"""
from __future__ import annotations

import pandas as pd

import formatos as f
from dados import BASE, CHAVE, ler_vendas, series_mensais
from previsor import carregar, prever

CORTES = ["2024-09-01", "2025-03-01", "2025-09-01", "2026-03-01"]
MESES = 6


def main():
    series = series_mensais(ler_vendas())
    modelo = carregar()
    partes = []
    for corte in map(pd.Timestamp, CORTES):
        passado = series[series["mes"] <= corte]
        passado = passado[passado.groupby(CHAVE)["mes"].transform("size") >= 12]
        p = prever(modelo, passado, MESES).merge(series, on=CHAVE + ["mes"], validate="1:1")
        media3 = passado[passado["mes"] > corte - pd.DateOffset(months=3)].groupby(CHAVE)["valor"].mean().rename("media3")
        anterior = passado.assign(mes=passado["mes"] + pd.DateOffset(years=1)).rename(columns={"valor": "ano_anterior"})
        p = p.join(media3, on=CHAVE).merge(anterior, on=CHAVE + ["mes"], how="left")
        partes.append(p.assign(corte=corte))
    t = pd.concat(partes, ignore_index=True).dropna(subset=["ano_anterior"])

    def resumo(g):
        total = g["valor"].sum()
        erro = lambda c: (g[c] - g["valor"]).abs().sum() / total * 100
        return pd.Series({
            "Erro Chronos (%)": erro("p50"), "Erro média 3 meses (%)": erro("media3"),
            "Erro mesmo mês ano anterior (%)": erro("ano_anterior"),
            "Desvio do total P50 (%)": (g["p50"].sum() / total - 1) * 100,
            "Real dentro de P10-P90 (%)": g["valor"].between(g["p10"], g["p90"]).mean() * 100,
        })

    chave = ["medida", "armazem"]
    geral = t.groupby(chave)[list(t.columns)].apply(resumo).reset_index()
    geral.insert(0, "corte", "Todos")
    corte = t.groupby(["corte"] + chave)[list(t.columns)].apply(resumo).reset_index()
    corte["corte"] = corte["corte"].map(f.mes)
    r = pd.concat([geral, corte], ignore_index=True)
    for c in r.columns[3:]:
        r[c] = r[c].map(f.numero)
    r.to_csv(BASE / "resultados" / "avaliacao.csv", sep=";", index=False, encoding="utf-8-sig")
    print(r.to_string(index=False))


if __name__ == "__main__":
    main()
