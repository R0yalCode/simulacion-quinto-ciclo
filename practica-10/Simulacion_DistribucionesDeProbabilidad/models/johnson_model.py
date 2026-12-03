"""Distribución Johnson SU (familia "unbounded" de Johnson).

Parametrización de scipy.stats.johnsonsu(a, b, loc, scale) — orden de argumentos: a, b, loc, scale:

    Z = a + b·asinh((X − loc)/scale),   Z ~ N(0, 1),   b > 0,  scale > 0
    ⇒  X = loc + scale·sinh((Z − a)/b)

En la notación clásica de Johnson: a = γ, b = δ, loc = ξ, scale = λ. La familia SU tiene soporte
en toda la recta real (a diferencia de SB, acotada, y SL, lognormal). Con a < 0 la distribución
tiene asimetría positiva y colas más pesadas que la normal.

Momentos teóricos:
    E[X]   = loc − scale·exp(1/(2b²))·sinh(a/b)
    Var(X) = (scale²/2)·(exp(1/b²) − 1)·(exp(1/b²)·cosh(2a/b) + 1)
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, GenerationMethod, require_finite, require_positive


class JohnsonSUModel(DistributionModel):
    key = "johnson_su"
    name = "Johnson SU"
    method_category = GenerationMethod.DIRECT
    method_detail = (
        "scipy.stats.johnsonsu.rvs(a, b, loc, scale); equivale a X = loc + scale·sinh((Z − a)/b), Z ~ N(0, 1)"
    )
    pdf_formula = (
        "f(x) = b/(scale·√(2π)·√(1 + y²))·exp[−(a + b·asinh y)²/2],  y = (x − loc)/scale"
    )
    mean_formula = "E[X] = loc − scale·e^(1/(2b²))·sinh(a/b)"
    variance_formula = "Var(X) = (scale²/2)·(e^(1/b²) − 1)·(e^(1/b²)·cosh(2a/b) + 1)"
    support_text = "(−∞, ∞)"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        return {
            "a": require_finite("a", params.get("a")),
            "b": require_positive("b", params.get("b")),
            "loc": require_finite("loc", params.get("loc", 0.0)),
            "scale": require_positive("scale", params.get("scale", 1.0)),
        }

    def _generate(self, rng: np.random.Generator, n: int):
        # random_state=rng: SciPy usa el mismo generador de NumPy, así la semilla controla el resultado.
        return self.scipy_distribution().rvs(size=n, random_state=rng), None

    def to_standard_normal(self, x: np.ndarray) -> np.ndarray:
        """Aplica Z = a + b·asinh((X − loc)/scale); si X es Johnson SU, Z es N(0, 1)."""
        p = self.params
        return p["a"] + p["b"] * np.arcsinh((np.asarray(x) - p["loc"]) / p["scale"])

    def theoretical_mean(self) -> float:
        p = self.params
        return p["loc"] - p["scale"] * math.exp(1.0 / (2.0 * p["b"] ** 2)) * math.sinh(p["a"] / p["b"])

    def theoretical_variance(self) -> float:
        p = self.params
        omega = math.exp(1.0 / p["b"] ** 2)
        return (p["scale"] ** 2 / 2.0) * (omega - 1.0) * (omega * math.cosh(2.0 * p["a"] / p["b"]) + 1.0)

    def scipy_distribution(self):
        p = self.params
        return stats.johnsonsu(p["a"], p["b"], loc=p["loc"], scale=p["scale"])

    def support(self) -> tuple[float, float]:
        return -np.inf, np.inf
