"""VISTA: gráficos con Matplotlib.

Para GUARDAR se usa matplotlib.figure.Figure directamente (sin pyplot), así no se abre ninguna
ventana ni se necesita entorno gráfico. Para MOSTRAR se crea la figura con pyplot y se llama a
plt.show(), que bloquea hasta que el usuario cierra la ventana.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Mapping, Sequence

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from models import DistributionModel
from models.statistics_model import StatisticalSummary

COLOR_HIST = "#4C72B0"
COLOR_THEORY = "#C44E52"
COLOR_MEAN_EXP = "#DD8452"
COLOR_MEAN_THEO = "#2CA02C"
COLOR_BAND = "#9ECAE1"
TARGET_BINS = 60          # barras dentro de la zona visible del histograma
MAX_BINS = 20_000
VISIBLE_MASS = 0.9995     # se muestra el 99.9 % central de las distribuciones no acotadas
NON_INTERACTIVE_BACKENDS = {"agg", "pdf", "ps", "svg", "cairo", "template"}


def _thousands(value: int) -> str:
    return f"{value:,}".replace(",", " ")


class GraphView:
    """Dibuja histogramas, densidades, funciones de masa y curvas de convergencia."""

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def can_show() -> bool:
        """True si Matplotlib puede abrir ventanas (hay un backend gráfico disponible)."""
        from matplotlib import pyplot as plt  # importación diferida: solo al mostrar

        return plt.get_backend().lower() not in NON_INTERACTIVE_BACKENDS

    @staticmethod
    def _new_figure(figsize: tuple[float, float], interactive: bool) -> Figure:
        if interactive:
            from matplotlib import pyplot as plt

            return plt.figure(figsize=figsize)
        return Figure(figsize=figsize)

    @staticmethod
    def save(figure: Figure, path: Path, dpi: int = 130) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(path, dpi=dpi, bbox_inches="tight")
        return path

    @staticmethod
    def show() -> None:
        from matplotlib import pyplot as plt

        plt.show()
        plt.close("all")

    # ------------------------------------------------------------------ distribuciones
    @staticmethod
    def _visible_window(model: DistributionModel, samples: np.ndarray) -> tuple[float, float]:
        """Intervalo del eje X: el soporte si es finito, si no el 99.9 % central teórico."""
        dist = model.scipy_distribution()
        low, high = model.support()
        tail = (1.0 - VISIBLE_MASS)
        lo = low if np.isfinite(low) else float(dist.ppf(tail))
        hi = high if np.isfinite(high) else float(dist.ppf(VISIBLE_MASS))
        # Las líneas de las medias siempre deben quedar dentro del gráfico.
        lo = min(lo, float(np.mean(samples)), model.theoretical_mean())
        hi = max(hi, float(np.mean(samples)), model.theoretical_mean())
        return lo, hi

    @staticmethod
    def _histogram_edges(samples: np.ndarray, lo: float, hi: float) -> np.ndarray:
        """Bordes de barras alineados con `lo` y con el mismo ancho en todo el rango de datos.

        Se calculan sobre TODOS los datos (no solo la zona visible) para que density=True
        normalice con las n muestras; luego el eje X se recorta a la zona visible.
        """
        width = (hi - lo) / TARGET_BINS
        left = lo - math.ceil(max(0.0, lo - samples.min()) / width) * width
        count = math.ceil((samples.max() - left) / width) + 1
        count = min(max(count, 2), MAX_BINS)   # protección ante colas extremadamente largas
        return left + width * np.arange(count + 1)

    def _draw_continuous(self, ax, model, samples, summary, compact) -> None:
        lo, hi = self._visible_window(model, samples)
        edges = self._histogram_edges(samples, lo, hi)
        heights, _, _ = ax.hist(
            samples, bins=edges, density=True, color=COLOR_HIST, alpha=0.55,
            edgecolor="white", linewidth=0.4, label=f"Histograma (n = {_thousands(summary.n)})",
        )
        x = np.linspace(lo, hi, 600)
        pdf = model.density(x)
        ax.plot(x, pdf, color=COLOR_THEORY, linewidth=2.0, label="Densidad teórica f(x)")
        ax.set_xlim(lo, hi)
        top = max(float(np.max(heights)), float(np.nanmax(pdf)))
        ax.set_ylim(0, top * (1.25 if compact else 1.55))
        ax.set_ylabel("Densidad de probabilidad")
        hidden = int(np.sum((samples < lo) | (samples > hi)))
        if hidden and not compact:
            ax.text(
                0.99, 0.02, f"{hidden} muestras fuera del rango graficado ({100 * hidden / summary.n:.2f} %)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color="dimgray",
            )

    def _draw_discrete(self, ax, model, samples, summary, compact) -> None:
        dist = model.scipy_distribution()
        k_max = int(max(samples.max(), dist.ppf(VISIBLE_MASS)))
        ks = np.arange(0, k_max + 1)
        observed = np.bincount(samples.astype(np.int64), minlength=ks.size)[: ks.size] / summary.n
        theoretical = model.density(ks)
        ax.bar(ks, observed, width=0.6, color=COLOR_HIST, alpha=0.6,
               label=f"Frecuencia relativa observada (n = {_thousands(summary.n)})")
        ax.vlines(ks, 0, theoretical, color=COLOR_THEORY, linewidth=1.2)
        ax.plot(ks, theoretical, "o", color=COLOR_THEORY, markersize=5, label="P(X = k) teórica")
        ax.set_xticks(ks if ks.size <= 20 else ks[:: math.ceil(ks.size / 20)])
        top = max(float(observed.max()), float(theoretical.max()))
        ax.set_ylim(0, top * (1.25 if compact else 1.55))
        ax.set_xlim(-0.6, k_max + 0.6)
        ax.set_ylabel("Probabilidad P(X = k)")

    def draw_distribution(
        self, ax, model: DistributionModel, samples: np.ndarray, summary: StatisticalSummary, compact: bool = False
    ) -> None:
        """Histograma (o barras) + curva teórica (o masa) + líneas de las medias."""
        samples = np.asarray(samples)
        if model.is_discrete:
            self._draw_discrete(ax, model, samples, summary, compact)
        else:
            self._draw_continuous(ax, model, samples, summary, compact)

        ax.axvline(summary.mean_exp, color=COLOR_MEAN_EXP, linestyle="--", linewidth=1.8,
                   label=f"Media experimental = {summary.mean_exp:.6f}")
        ax.axvline(summary.mean_theo, color=COLOR_MEAN_THEO, linestyle=":", linewidth=2.2,
                   label=f"Media teórica = {summary.mean_theo:.6f}")
        ax.grid(True, alpha=0.3)
        ax.set_xlabel("k (número de eventos)" if model.is_discrete else "x (valor de la variable aleatoria)")

        # Leyenda: primero los datos observados (barras), luego las curvas y las medias.
        handles, _ = ax.get_legend_handles_labels()
        handles.sort(key=lambda handle: isinstance(handle, Line2D))
        if compact:
            ax.set_title(f"{model.name} ({model.parameters_text()})", fontsize=10)
            ax.tick_params(labelsize=8)
            ax.xaxis.label.set_size(8)
            ax.yaxis.label.set_size(8)
            ax.legend(handles=handles, fontsize=6.5, loc="upper right")
        else:
            ax.set_title(
                f"Distribución {model.name} ({model.parameters_text()})\n"
                f"Método: {model.method_category} · n = {_thousands(summary.n)}",
                fontsize=12,
            )
            extra = [
                Line2D([], [], linestyle="none", label=f"Varianza experimental = {summary.var_exp:.6f}"),
                Line2D([], [], linestyle="none", label=f"Varianza teórica = {summary.var_theo:.6f}"),
            ]
            ax.legend(handles=handles + extra, fontsize=8.5, loc="upper right", framealpha=0.92)

    def distribution_figure(
        self, model: DistributionModel, samples: np.ndarray, summary: StatisticalSummary, interactive: bool = False
    ) -> Figure:
        figure = self._new_figure((10, 6), interactive)
        ax = figure.add_subplot(1, 1, 1)
        self.draw_distribution(ax, model, samples, summary)
        figure.tight_layout()
        return figure

    def panel_figure(
        self, items: Sequence[tuple[DistributionModel, np.ndarray, StatisticalSummary]], interactive: bool = False
    ) -> Figure:
        """Presentación conjunta: los nueve gráficos en una cuadrícula de 3 × 3."""
        columns = 3
        rows = math.ceil(len(items) / columns)
        figure = self._new_figure((17, 4.6 * rows), interactive)
        for index, (model, samples, summary) in enumerate(items, start=1):
            ax = figure.add_subplot(rows, columns, index)
            self.draw_distribution(ax, model, samples, summary, compact=True)
        figure.suptitle(
            "Práctica 10 — Histogramas experimentales frente a las distribuciones teóricas",
            fontsize=15, fontweight="bold",
        )
        figure.tight_layout(rect=(0, 0, 1, 0.97))
        return figure

    # ------------------------------------------------------------------ convergencia
    def convergence_figure(
        self,
        table: pd.DataFrame,
        models: Mapping[str, DistributionModel],
        measure: str,
        interactive: bool = False,
    ) -> Figure:
        """Media o varianza experimental frente a n, con el valor teórico y una banda de ±2 EE.

        measure: "media" o "varianza".
        """
        if measure not in ("media", "varianza"):
            raise ValueError("measure debe ser 'media' o 'varianza'.")
        label = "Media" if measure == "media" else "Varianza"
        se_column = "EE media (σ/√n)" if measure == "media" else "EE varianza"
        keys = list(dict.fromkeys(table["Clave"]))
        rows = math.ceil(len(keys) / 3)
        figure = self._new_figure((16, 4.2 * rows), interactive)
        for index, key in enumerate(keys, start=1):
            data = table[table["Clave"] == key].sort_values("n")
            n = data["n"].to_numpy(dtype=float)
            experimental = data[f"{label} experimental"].to_numpy(dtype=float)
            theoretical = float(data[f"{label} teórica"].iloc[0])
            se = data[se_column].to_numpy(dtype=float)
            ax = figure.add_subplot(rows, 3, index)
            ax.fill_between(n, theoretical - 2 * se, theoretical + 2 * se, color=COLOR_BAND, alpha=0.5,
                            label="Teórica ± 2 errores estándar")
            ax.axhline(theoretical, color=COLOR_MEAN_THEO, linestyle=":", linewidth=2, label=f"{label} teórica")
            ax.plot(n, experimental, "o-", color=COLOR_MEAN_EXP, linewidth=1.8, label=f"{label} experimental")
            ax.set_xscale("log")
            ax.set_xticks(n)
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: _thousands(int(v))))
            ax.set_title(models[key].name, fontsize=11)
            ax.set_xlabel("Tamaño de muestra n (escala log)", fontsize=9)
            ax.set_ylabel(label, fontsize=9)
            ax.tick_params(labelsize=8)
            ax.grid(True, alpha=0.3)
            if index == 1:
                ax.legend(fontsize=7.5)
        figure.suptitle(
            f"Convergencia de la {measure} experimental hacia el valor teórico (ley de los grandes números)",
            fontsize=14, fontweight="bold",
        )
        figure.tight_layout(rect=(0, 0, 1, 0.96))
        return figure

    def relative_error_figure(self, table: pd.DataFrame, interactive: bool = False) -> Figure:
        """Error relativo (%) de la media y de la varianza frente a n, en escala log-log."""
        figure = self._new_figure((14, 5.5), interactive)
        sizes = np.array(sorted(table["n"].unique()), dtype=float)
        colors = matplotlib.colormaps["tab10"]
        for position, (column, title) in enumerate(
            (("Error % media", "Error relativo de la media"), ("Error % varianza", "Error relativo de la varianza")),
            start=1,
        ):
            ax = figure.add_subplot(1, 2, position)
            for index, (name, data) in enumerate(table.groupby("Distribución", sort=False)):
                data = data.sort_values("n")
                values = data[column].to_numpy(dtype=float)
                ax.plot(data["n"], np.maximum(values, 1e-6), "o-", color=colors(index % 10), linewidth=1.4,
                        markersize=4, label=name)
            first = float(table[table["n"] == sizes[0]][column].mean())
            ax.plot(sizes, first * np.sqrt(sizes[0] / sizes), "k--", linewidth=2,
                    label="Referencia ∝ 1/√n")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xticks(sizes)
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: _thousands(int(v))))
            ax.set_title(title, fontsize=12)
            ax.set_xlabel("Tamaño de muestra n (escala log)")
            ax.set_ylabel("Error relativo (%) (escala log)")
            ax.grid(True, which="both", alpha=0.3)
            ax.legend(fontsize=7.5, ncol=2)
        figure.suptitle("El error disminuye en tendencia al aumentar n", fontsize=14, fontweight="bold")
        figure.tight_layout(rect=(0, 0, 1, 0.94))
        return figure
