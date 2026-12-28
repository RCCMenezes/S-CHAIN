"""Chamada ao modelo Chronos-2 (previsão de séries temporais), comum à previsão e à avaliação."""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import torch
from chronos import BaseChronosPipeline

from dados import CHAVE

LOCAL = Path(__file__).resolve().parent / "modelos" / "chronos-2"
QUANTIS = [0.1, 0.5, 0.9]
SEP = "|"


def origem_do_modelo() -> str:
    """Pasta local do modelo. O GitHub não aceita ficheiros acima de 100 MB, por isso os
    pesos vêm em partes, que se juntam na primeira utilização. Sem elas, usa o Hugging Face."""
    pesos = LOCAL / "model.safetensors"
    partes = sorted((LOCAL / "partes").glob("model.safetensors.*"))
    if not pesos.exists():
        if not partes:
            return "amazon/chronos-2"
        temporario = LOCAL / "model.safetensors.tmp"
        with open(temporario, "wb") as destino:
            for parte in partes:
                with open(parte, "rb") as origem:
                    shutil.copyfileobj(origem, destino)
        temporario.replace(pesos)
    return str(LOCAL)


def carregar():
    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    print("Dispositivo:", dispositivo, flush=True)
    return BaseChronosPipeline.from_pretrained(origem_do_modelo(), device_map=dispositivo)


def prever(modelo, series: pd.DataFrame, meses: int) -> pd.DataFrame:
    """Devolve p10, p50 e p90 por série e mês. Valores negativos passam a zero."""
    ctx = pd.DataFrame({
        "item_id": series[CHAVE].agg(SEP.join, axis=1),
        "timestamp": series["mes"], "target": series["valor"].astype("float32"),
    }).sort_values(["item_id", "timestamp"])
    p = modelo.predict_df(ctx, prediction_length=meses, quantile_levels=QUANTIS,
                          id_column="item_id", timestamp_column="timestamp", target="target")
    p = p.rename(columns={"timestamp": "mes", "0.1": "p10", "0.5": "p50", "0.9": "p90"})
    p[CHAVE] = p["item_id"].str.split(SEP, expand=True, regex=False).to_numpy()
    p[["p10", "p50", "p90"]] = p[["p10", "p50", "p90"]].astype("float64").clip(lower=0)
    p = p.sort_values(CHAVE + ["mes"])
    p["horizonte"] = p.groupby(CHAVE).cumcount() + 1
    return p[CHAVE + ["mes", "horizonte", "p10", "p50", "p90"]].reset_index(drop=True)
