"""Leitura das vendas e construção das séries mensais por armazém.

As notas de crédito (tipo_documento = NC) ficam de fora. A faturação é a soma de
valor_liquido_eur das linhas: sem IVA (imposto) e sem portes, que só existem por fatura.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
FATURAS = BASE / "dados" / "vendas_faturas.parquet"
LINHAS = BASE / "dados" / "vendas_linhas.parquet"
AMBOS = "Ambos"
FATURACAO = "faturacao"
QUANTIDADE = "quantidade"
TODOS = "TODOS"
CHAVE = ["medida", "armazem", "produto"]


def ler_vendas() -> pd.DataFrame:
    faturas = pd.read_parquet(FATURAS, columns=["fatura_id", "tipo_documento", "data"])
    linhas = pd.read_parquet(
        LINHAS, columns=["fatura_id", "produto_id", "armazem_id", "quantidade", "valor_liquido_eur"])
    v = linhas.merge(faturas, on="fatura_id", how="left", validate="m:1")
    if v["data"].isna().any():
        raise ValueError("Há linhas de venda sem fatura correspondente.")
    v = v[v["tipo_documento"] != "NC"].copy()
    v["data"] = pd.to_datetime(v["data"], format="%Y-%m-%d")
    v["mes"] = v["data"].dt.to_period("M").dt.to_timestamp()
    return v


def ultimo_mes_completo(data_max: pd.Timestamp) -> pd.Timestamp:
    """O mês da última data só conta como completo se os dados chegarem ao último dia."""
    inicio = data_max.to_period("M").to_timestamp()
    return inicio if data_max.normalize() == inicio + pd.offsets.MonthEnd(0) else inicio - pd.offsets.MonthBegin(1)


def series_mensais(v: pd.DataFrame) -> pd.DataFrame:
    """Séries: faturação total e quantidade por produto, para cada armazém e para ambos.

    Os meses sem venda ficam a zero. Cada produto começa no mês da sua primeira venda
    (em qualquer armazém), para um produto novo não ter zeros anteriores ao lançamento.
    """
    fim = ultimo_mes_completo(v["data"].max())
    v = v[v["mes"] <= fim]
    v = pd.concat([v, v.assign(armazem_id=AMBOS)], ignore_index=True)
    meses = pd.date_range(v["mes"].min(), fim, freq="MS")

    fat = (v.groupby(["armazem_id", "mes"])["valor_liquido_eur"].sum()
           .unstack("mes").reindex(columns=meses).fillna(0.0).stack().rename("valor").reset_index())
    fat.columns = ["armazem", "mes", "valor"]
    fat["medida"], fat["produto"] = FATURACAO, TODOS

    tabela = v.groupby(["armazem_id", "produto_id", "mes"])["quantidade"].sum().unstack("mes")
    todos = pd.MultiIndex.from_product([sorted(v["armazem_id"].unique()), sorted(v["produto_id"].unique())])
    qtd = tabela.reindex(index=todos, columns=meses).fillna(0.0).stack().rename("valor").reset_index()
    qtd.columns = ["armazem", "produto", "mes", "valor"]
    inicio = v.groupby("produto_id")["mes"].min()
    qtd = qtd[qtd["mes"] >= qtd["produto"].map(inicio)].copy()
    qtd["medida"] = QUANTIDADE

    return pd.concat([fat, qtd], ignore_index=True)[CHAVE + ["mes", "valor"]]
