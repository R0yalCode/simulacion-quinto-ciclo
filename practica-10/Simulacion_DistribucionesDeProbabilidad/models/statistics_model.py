"""Medidas estadísticas experimentales y su comparación con los valores teóricos.

Fórmulas experimentales (muestra x1, ..., xn):
    Media:               x̄  = Σxi / n
    Varianza insesgada:  s² = Σ(xi − x̄)² / (n − 1)      → numpy con ddof = 1
    Desviación estándar: s  = √s²

Las teóricas (E[X], Var(X)) son propiedades POBLACIONALES de la distribución y vienen del modelo.

Para saber si una diferencia es "grande" se compara con el error estándar del estimador:
    EE(x̄)  = σ/√n
    EE(s²) = σ²·√(γ2/n + 2/(n − 1))     (γ2 = curtosis en exceso; fórmula exacta para datos i.i.d.)
y se calcula z = (experimental − teórico)/EE. Con n grande, |z| ≤ 2 ocurre aproximadamente el 95 %
de las veces solo por azar, así que esas diferencias se explican por la fluctuación muestral.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .distribution_base import DistributionModel

ZERO_TOLERANCE = 1e-12


@dataclass(frozen=True)
class StatisticalSummary:
    """Estadísticos experimentales y teóricos de una distribución."""

    key: str
    name: str
    n: int
    mean_exp: float
    var_exp: float
    std_exp: float
    mean_theo: float
    var_theo: float
    std_theo: float
    min_exp: float
    max_exp: float
    se_mean: float          # error estándar teórico de la media
    se_var: float           # error estándar teórico de la varianza muestral
    excess_kurtosis: float  # γ2 teórica: valores altos = colas pesadas = s² más variable

    @property
    def abs_error_mean(self) -> float:
        return StatisticsCalculator.absolute_error(self.mean_exp, self.mean_theo)

    @property
    def abs_error_var(self) -> float:
        return StatisticsCalculator.absolute_error(self.var_exp, self.var_theo)

    @property
    def abs_error_std(self) -> float:
        return StatisticsCalculator.absolute_error(self.std_exp, self.std_theo)

    @property
    def pct_error_mean(self) -> float | None:
        return StatisticsCalculator.percentage_error(self.mean_exp, self.mean_theo)

    @property
    def pct_error_var(self) -> float | None:
        return StatisticsCalculator.percentage_error(self.var_exp, self.var_theo)

    @property
    def pct_error_std(self) -> float | None:
        return StatisticsCalculator.percentage_error(self.std_exp, self.std_theo)

    @property
    def z_mean(self) -> float:
        """Diferencia de la media expresada en errores estándar."""
        return (self.mean_exp - self.mean_theo) / self.se_mean

    @property
    def z_var(self) -> float:
        """Diferencia de la varianza expresada en errores estándar."""
        return (self.var_exp - self.var_theo) / self.se_var


class StatisticsCalculator:
    """Cálculos estadísticos usados en toda la aplicación."""

    @staticmethod
    def _as_array(samples) -> np.ndarray:
        x = np.asarray(samples, dtype=float)
        if x.ndim != 1 or x.size < 2:
            raise ValueError("Se necesitan al menos 2 observaciones para calcular la varianza muestral.")
        return x

    @staticmethod
    def sample_mean(samples) -> float:
        x = StatisticsCalculator._as_array(samples)
        return float(np.sum(x) / x.size)                    # x̄ = Σxi / n

    @staticmethod
    def sample_variance(samples) -> float:
        x = StatisticsCalculator._as_array(samples)
        return float(np.var(x, ddof=1))                     # s² = Σ(xi − x̄)² / (n − 1)

    @staticmethod
    def sample_std(samples) -> float:
        return math.sqrt(StatisticsCalculator.sample_variance(samples))

    @staticmethod
    def absolute_error(experimental: float, theoretical: float) -> float:
        return abs(experimental - theoretical)

    @staticmethod
    def percentage_error(experimental: float, theoretical: float) -> float | None:
        """|exp − teo|/|teo|·100; devuelve None si el valor teórico es 0 (no tiene sentido dividir)."""
        if abs(theoretical) < ZERO_TOLERANCE:
            return None
        return abs(experimental - theoretical) / abs(theoretical) * 100.0

    @staticmethod
    def standard_error_mean(std_theo: float, n: int) -> float:
        return std_theo / math.sqrt(n)

    @staticmethod
    def standard_error_variance(var_theo: float, excess_kurtosis: float, n: int) -> float:
        """EE(s²) = σ²·√(γ2/n + 2/(n − 1)).

        Se obtiene de Var(s²) = μ4/n − σ⁴(n − 3)/(n(n − 1)) con μ4 = σ⁴(γ2 + 3).
        Para la normal (γ2 = 0) se reduce a σ²·√(2/(n − 1)).
        """
        if n < 2:
            raise ValueError("Se necesitan al menos 2 observaciones.")
        return var_theo * math.sqrt(excess_kurtosis / n + 2.0 / (n - 1))

    @classmethod
    def summarize(cls, model: DistributionModel, samples) -> StatisticalSummary:
        """Calcula todos los estadísticos de una muestra frente a su modelo teórico."""
        x = cls._as_array(samples)
        n = int(x.size)
        mean_theo = model.theoretical_mean()
        var_theo = model.theoretical_variance()
        std_theo = math.sqrt(var_theo)
        kurtosis = model.theoretical_excess_kurtosis()
        return StatisticalSummary(
            key=model.key,
            name=model.name,
            n=n,
            mean_exp=cls.sample_mean(x),
            var_exp=cls.sample_variance(x),
            std_exp=cls.sample_std(x),
            mean_theo=mean_theo,
            var_theo=var_theo,
            std_theo=std_theo,
            min_exp=float(x.min()),
            max_exp=float(x.max()),
            se_mean=cls.standard_error_mean(std_theo, n),
            se_var=cls.standard_error_variance(var_theo, kurtosis, n),
            excess_kurtosis=kurtosis,
        )
