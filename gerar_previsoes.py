"""Prevê os próximos 6 meses de faturação e de quantidade por produto, por armazém."""
from __future__ import annotations

import pandas as pd

import formatos as f
from dados import BASE, CHAVE, FATURACAO, ler_vendas, series_mensais
from previsor import carregar, prever

MESES = 6
SAIDA = BASE / "resultados"


def main():
    vendas = ler_vendas()
    series = series_mensais(vendas)
    fim = series["mes"].max()
    print(f"Vendas de {f.data(vendas['data'].min())} a {f.data(vendas['data'].max())}; último mês completo {f.mes(fim)}")

    prev = prever(carregar(), series, MESES)
    real = series.loc[series["mes"] == fim].set_index(CHAVE)["valor"].rename("ultimo_mes_real")
    prev = prev.join(real, on=CHAVE)
    base = prev.groupby(CHAVE)["p50"].shift().fillna(prev["ultimo_mes_real"])
    prev["tendencia_mensal_pct"] = ((prev["p50"] / base - 1) * 100).where(base > 0)
    prev["face_ultimo_real_pct"] = ((prev["p50"] / prev["ultimo_mes_real"] - 1) * 100).where(prev["ultimo_mes_real"] > 0)

    SAIDA.mkdir(exist_ok=True)
    prev.to_parquet(SAIDA / "previsoes.parquet", index=False)  # precisão completa, lido pelo painel

    csv = pd.DataFrame({
        "Medida": prev["medida"].map({FATURACAO: "Faturação (€)"}).fillna("Quantidade (unidades)"),
        "Armazém": prev["armazem"], "Produto": prev["produto"], "Mês": prev["mes"].map(f.data),
        "P10": prev["p10"].map(f.numero), "P50": prev["p50"].map(f.numero), "P90": prev["p90"].map(f.numero),
        "Último mês real": prev["ultimo_mes_real"].map(f.numero),
    })
    csv.to_csv(SAIDA / "previsoes.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"{len(prev)} previsões gravadas em {SAIDA}")


if __name__ == "__main__":
    main()
