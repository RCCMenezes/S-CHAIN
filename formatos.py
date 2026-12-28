"""Formatação única do projeto: números 28.462,93 sem arredondar, datas dd/mm/aaaa."""
from __future__ import annotations

from decimal import ROUND_DOWN, Decimal

import pandas as pd


def numero(x, decimais: int = 2) -> str:
    if x is None or pd.isna(x):
        return "—"
    # round(x, 6) só elimina o ruído binário das somas (2112054.2299999); o corte é ROUND_DOWN.
    d = Decimal(repr(round(float(x), 6))).quantize(Decimal(1).scaleb(-decimais), rounding=ROUND_DOWN)
    if d == 0:
        d = abs(d)
    return f"{d:,f}".replace(",", "X").replace(".", ",").replace("X", ".")


def euros(x) -> str:
    return "—" if x is None or pd.isna(x) else f"{numero(x)}\u00a0€"


def percentagem(x) -> str:
    return "—" if x is None or pd.isna(x) else f"{numero(x)}\u00a0%"


def data(x) -> str:
    return "—" if x is None or pd.isna(x) else pd.Timestamp(x).strftime("%d/%m/%Y")


def mes(x) -> str:
    return "—" if x is None or pd.isna(x) else pd.Timestamp(x).strftime("%m/%Y")
