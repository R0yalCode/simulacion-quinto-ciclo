"""VISTA: presentación de tablas en la terminal y en Markdown."""
from __future__ import annotations

import numbers
from typing import Sequence

import pandas as pd

from config.settings import DECIMALS


def format_cell(value, decimals: int = DECIMALS) -> str:
    """Números reales con `decimals` decimales; enteros y textos tal cual."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, numbers.Integral):          # int y enteros de NumPy
        return f"{int(value):,}".replace(",", " ")
    if isinstance(value, numbers.Real):              # float y reales de NumPy
        if value != value:                           # NaN
            return "—"
        return f"{float(value):.{decimals}f}"
    return str(value)


class TableView:
    """Imprime DataFrames con formato uniforme."""

    def __init__(self, decimals: int = DECIMALS) -> None:
        self.decimals = decimals

    def render(self, table: pd.DataFrame, columns: Sequence[str] | None = None) -> str:
        data = table if columns is None else table[list(columns)]
        text = data.astype(object).map(lambda v: format_cell(v, self.decimals))
        return text.to_string(index=False)

    def show(self, title: str, table: pd.DataFrame, columns: Sequence[str] | None = None) -> None:
        print(f"\n  {title}")
        print("  " + "-" * len(title))
        for line in self.render(table, columns).splitlines():
            print("  " + line)

    def show_comparison(self, table: pd.DataFrame) -> None:
        """La tabla comparativa tiene 16 columnas: se muestra en tres bloques legibles."""
        self.show(
            "Comparación de medias",
            table,
            ["Distribución", "Método de generación", "n", "Media teórica", "Media experimental",
             "Error absoluto media", "Error % media"],
        )
        self.show(
            "Comparación de varianzas",
            table,
            ["Distribución", "Varianza teórica", "Varianza experimental", "Error absoluto varianza",
             "Error % varianza"],
        )
        self.show(
            "Desviación estándar y aceptación-rechazo",
            table,
            ["Distribución", "Desv. estándar teórica", "Desv. estándar experimental",
             "Tasa de aceptación (%)", "Eficiencia teórica 1/M (%)"],
        )

    def to_markdown(self, table: pd.DataFrame, columns: Sequence[str] | None = None) -> str:
        data = table if columns is None else table[list(columns)]
        header = "| " + " | ".join(str(c) for c in data.columns) + " |"
        separator = "|" + "|".join("---" for _ in data.columns) + "|"
        body = [
            "| " + " | ".join(format_cell(v, self.decimals).replace("|", "\\|") for v in row) + " |"
            for row in data.astype(object).itertuples(index=False)
        ]
        return "\n".join([header, separator, *body])
