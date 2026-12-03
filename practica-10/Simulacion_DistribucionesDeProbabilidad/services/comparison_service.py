"""Tablas comparativas, interpretación automática y experimento de tamaños de muestra.

Todas las tablas se construyen como DataFrame de pandas con los valores redondeados a 6 decimales.
Cuando una columna no aplica a una distribución (por ejemplo, la tasa de aceptación de una
distribución que no usa aceptación-rechazo) se escribe "No aplica" en lugar de inventar un valor.
"""
from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from config.settings import DECIMALS
from models import AcceptanceRejectionDistribution, AcceptanceRejectionReport, DistributionModel
from models.statistics_model import StatisticalSummary, StatisticsCalculator
from services.random_service import RandomService

NOT_APPLICABLE = "No aplica"
UNDEFINED_PERCENT = "N/A (valor teórico 0)"
Z_EXPECTED = 2.0     # |z| ≤ 2: diferencia compatible con la fluctuación muestral (≈95 %)
Z_LARGE = 3.0        # |z| > 3: diferencia poco probable por azar (≈0.3 %), conviene revisar

COMPARISON_COLUMNS = [
    "Distribución",
    "Método de generación",
    "Parámetros",
    "n",
    "Media teórica",
    "Media experimental",
    "Varianza teórica",
    "Varianza experimental",
    "Desv. estándar teórica",
    "Desv. estándar experimental",
    "Error absoluto media",
    "Error absoluto varianza",
    "Error % media",
    "Error % varianza",
    "Tasa de aceptación (%)",
    "Eficiencia teórica 1/M (%)",
]


def _int_text(value: int) -> str:
    """Entero con separador de miles por espacio: 100 000."""
    return f"{int(value):,}".replace(",", " ")


def _round(value: float) -> float:
    return round(float(value), DECIMALS)


def _percent_or_label(value: float | None):
    return UNDEFINED_PERCENT if value is None else _round(value)


class ComparisonService:
    """Construye las tablas de resultados y su interpretación."""

    # ------------------------------------------------------------------ tablas
    @staticmethod
    def parameters_table(models: Mapping[str, DistributionModel]) -> pd.DataFrame:
        rows = []
        for model in models.values():
            row = {
                "Distribución": model.name,
                "Parámetros": model.parameters_text(),
                "Tipo": "Discreta" if model.is_discrete else "Continua",
                "Método de generación": model.method_category,
                "Detalle del método": model.method_detail,
                "Esperanza (fórmula)": model.mean_formula,
                "Varianza (fórmula)": model.variance_formula,
                "Media teórica": _round(model.theoretical_mean()),
                "Varianza teórica": _round(model.theoretical_variance()),
                "Desv. estándar teórica": _round(model.theoretical_std()),
            }
            if isinstance(model, AcceptanceRejectionDistribution):
                envelope = model.envelope()
                row["Constante M"] = _round(envelope.constant_m)
                row["Propuesta g(x)"] = envelope.proposal_name
            else:
                row["Constante M"] = NOT_APPLICABLE
                row["Propuesta g(x)"] = NOT_APPLICABLE
            rows.append(row)
        return pd.DataFrame(rows)

    @staticmethod
    def statistics_table(summaries: Sequence[StatisticalSummary]) -> pd.DataFrame:
        """Estadísticos experimentales de cada muestra."""
        return pd.DataFrame(
            [
                {
                    "Distribución": s.name,
                    "n": s.n,
                    "Media experimental": _round(s.mean_exp),
                    "Varianza experimental": _round(s.var_exp),
                    "Desv. estándar experimental": _round(s.std_exp),
                    "Mínimo": _round(s.min_exp),
                    "Máximo": _round(s.max_exp),
                }
                for s in summaries
            ]
        )

    @staticmethod
    def comparison_table(
        models: Mapping[str, DistributionModel],
        summaries: Sequence[StatisticalSummary],
        reports: Mapping[str, AcceptanceRejectionReport],
    ) -> pd.DataFrame:
        """Tabla teórico vs experimental de las distribuciones que tienen resumen."""
        rows = []
        for s in summaries:
            model = models[s.key]
            report = reports.get(s.key)
            rows.append(
                {
                    "Distribución": s.name,
                    "Método de generación": model.method_category,
                    "Parámetros": model.parameters_text(),
                    "n": s.n,
                    "Media teórica": _round(s.mean_theo),
                    "Media experimental": _round(s.mean_exp),
                    "Varianza teórica": _round(s.var_theo),
                    "Varianza experimental": _round(s.var_exp),
                    "Desv. estándar teórica": _round(s.std_theo),
                    "Desv. estándar experimental": _round(s.std_exp),
                    "Error absoluto media": _round(s.abs_error_mean),
                    "Error absoluto varianza": _round(s.abs_error_var),
                    "Error % media": _percent_or_label(s.pct_error_mean),
                    "Error % varianza": _percent_or_label(s.pct_error_var),
                    "Tasa de aceptación (%)": _round(report.acceptance_rate) if report else NOT_APPLICABLE,
                    "Eficiencia teórica 1/M (%)": _round(report.theoretical_efficiency) if report else NOT_APPLICABLE,
                }
            )
        return pd.DataFrame(rows, columns=COMPARISON_COLUMNS)

    @staticmethod
    def acceptance_table(reports: Mapping[str, AcceptanceRejectionReport]) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "Distribución": r.distribution,
                    "Distribución propuesta": r.proposal,
                    "Constante M": _round(r.constant_m),
                    "Candidatos generados": r.candidates,
                    "Aceptados": r.accepted,
                    "Rechazados": r.rejected,
                    "Tasa experimental (%)": _round(r.acceptance_rate),
                    "Eficiencia teórica 1/M (%)": _round(r.theoretical_efficiency),
                    "Diferencia (puntos %)": _round(r.acceptance_rate - r.theoretical_efficiency),
                    "Máx. f/(M·g) observado": _round(r.max_ratio_observed),
                    "Tiempo (s)": _round(r.elapsed_seconds),
                }
                for r in reports.values()
            ]
        )

    # ------------------------------------------------------------------ interpretación
    @staticmethod
    def interpret(summaries: Sequence[StatisticalSummary]) -> list[str]:
        """Interpretación automática basada en errores relativos y errores estándar."""
        if not summaries:
            return ["No hay resultados para interpretar."]
        lines: list[str] = []
        total = len(summaries)

        with_pct = [s for s in summaries if s.pct_error_mean is not None]
        if with_pct:
            worst = max(with_pct, key=lambda s: s.pct_error_mean)
            best = min(with_pct, key=lambda s: s.pct_error_mean)
            lines.append(
                f"Media: la mayor diferencia relativa es la de {worst.name} ({worst.pct_error_mean:.4f} %) "
                f"y la menor la de {best.name} ({best.pct_error_mean:.4f} %)."
            )
        with_pct = [s for s in summaries if s.pct_error_var is not None]
        if with_pct:
            worst = max(with_pct, key=lambda s: s.pct_error_var)
            best = min(with_pct, key=lambda s: s.pct_error_var)
            lines.append(
                f"Varianza: la mayor diferencia relativa es la de {worst.name} ({worst.pct_error_var:.4f} %) "
                f"y la menor la de {best.name} ({best.pct_error_var:.4f} %)."
            )

        for label, attr in (("medias", "z_mean"), ("varianzas", "z_var")):
            inside = [s for s in summaries if abs(getattr(s, attr)) <= Z_EXPECTED]
            moderate = [s for s in summaries if Z_EXPECTED < abs(getattr(s, attr)) <= Z_LARGE]
            large = [s for s in summaries if abs(getattr(s, attr)) > Z_LARGE]
            lines.append(
                f"{len(inside)} de {total} {label} experimentales están a menos de {Z_EXPECTED:g} errores "
                "estándar de su valor teórico: esas diferencias son compatibles con la fluctuación "
                "aleatoria de una muestra finita."
            )
            if moderate:
                names = ", ".join(f"{s.name} (z = {getattr(s, attr):+.2f})" for s in moderate)
                lines.append(
                    f"Entre {Z_EXPECTED:g} y {Z_LARGE:g} errores estándar: {names}. Con {total} comparaciones "
                    "es esperable que alguna quede en este rango solo por azar (≈5 % cada una)."
                )
            if large:
                names = ", ".join(f"{s.name} (z = {getattr(s, attr):+.2f})" for s in large)
                lines.append(
                    f"Más de {Z_LARGE:g} errores estándar: {names}. Una diferencia así es poco probable "
                    "por azar (≈0.3 %); conviene revisar el generador o repetir con otra semilla."
                )

        hardest = max(summaries, key=lambda s: s.se_var / s.var_theo)
        lines.append(
            f"La varianza más difícil de estimar es la de {hardest.name}: su curtosis en exceso "
            f"γ2 = {hardest.excess_kurtosis:.4f} hace que el error estándar de s² sea "
            f"{100 * hardest.se_var / hardest.var_theo:.2f} % de la varianza teórica "
            f"(en una normal sería {100 * np.sqrt(2 / (hardest.n - 1)):.2f} %)."
        )
        lines.append(
            "Ningún valor experimental tiene por qué coincidir exactamente con el teórico: la "
            "diferencia depende del tamaño de la muestra y de la semilla usada."
        )
        return lines

    # ------------------------------------------------------------------ convergencia
    @staticmethod
    def convergence_experiment(
        models: Mapping[str, DistributionModel],
        random_service: RandomService,
        sizes: Sequence[int],
    ) -> pd.DataFrame:
        """Genera cada distribución con varios tamaños de muestra y compara con lo teórico."""
        rows = []
        for key, model in models.items():
            for n in sizes:
                result = model.generate(random_service.generator(key), n)
                s = StatisticsCalculator.summarize(model, result.samples)
                rows.append(
                    {
                        "Distribución": model.name,
                        "Clave": key,
                        "n": n,
                        "Media teórica": _round(s.mean_theo),
                        "Media experimental": _round(s.mean_exp),
                        "Error absoluto media": _round(s.abs_error_mean),
                        "Error % media": s.pct_error_mean if s.pct_error_mean is None else _round(s.pct_error_mean),
                        "EE media (σ/√n)": _round(s.se_mean),
                        "Varianza teórica": _round(s.var_theo),
                        "Varianza experimental": _round(s.var_exp),
                        "Error absoluto varianza": _round(s.abs_error_var),
                        "Error % varianza": s.pct_error_var if s.pct_error_var is None else _round(s.pct_error_var),
                        "EE varianza": _round(s.se_var),
                    }
                )
        return pd.DataFrame(rows)

    @staticmethod
    def interpret_convergence(table: pd.DataFrame) -> list[str]:
        if table.empty:
            return ["No hay resultados del experimento de tamaños de muestra."]
        sizes = sorted(table["n"].unique())
        n_min, n_max = sizes[0], sizes[-1]
        lines = [
            "Ley de los grandes números: cuando n crece, la media muestral x̄ converge a E[X] y la "
            "varianza muestral s² converge a Var(X). El error típico de la media es σ/√n, de modo que "
            f"al pasar de n = {_int_text(n_min)} a n = {_int_text(n_max)} se espera un error unas "
            f"{np.sqrt(n_max / n_min):.0f} veces menor."
        ]
        for column, label in (("Error % media", "media"), ("Error % varianza", "varianza")):
            per_n = table.groupby("n")[column].mean()
            values = ", ".join(f"n = {_int_text(n)}: {per_n[n]:.4f} %" for n in sizes)
            lines.append(f"Error relativo promedio de la {label} (9 distribuciones): {values}.")

        improved_mean = improved_var = 0
        groups = list(table.groupby("Distribución", sort=False))
        for _, group in groups:
            group = group.set_index("n")
            improved_mean += group.loc[n_max, "Error absoluto media"] < group.loc[n_min, "Error absoluto media"]
            improved_var += group.loc[n_max, "Error absoluto varianza"] < group.loc[n_min, "Error absoluto varianza"]
        lines.append(
            f"Con n = {_int_text(n_max)} el error absoluto de la media es menor que con n = {_int_text(n_min)} en "
            f"{improved_mean} de {len(groups)} distribuciones, y el de la varianza en {improved_var} de {len(groups)}."
        )
        lines.append(
            "La disminución es una tendencia, no una garantía en cada paso: cada tamaño es una muestra "
            "aleatoria distinta, por lo que entre dos tamaños consecutivos el error puede subir."
        )
        return lines
