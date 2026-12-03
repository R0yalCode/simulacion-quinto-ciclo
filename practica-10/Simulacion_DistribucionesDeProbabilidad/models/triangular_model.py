"""Distribución Triangular con mínimo a, moda c y máximo b.

Nota sobre la varianza: con a = 1, c = 4, b = 9 la fórmula
    Var(X) = (a² + b² + c² − ab − ac − bc)/18 = (1 + 81 + 16 − 9 − 4 − 36)/18 = 49/18 ≈ 2.722222.
El enunciado de la práctica indica 26/9 ≈ 2.888889, pero ese valor no corresponde a la fórmula;
el programa usa 49/18, que también coincide con scipy.stats.triang.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, DistributionParameterError, GenerationMethod, require_finite


class TriangularModel(DistributionModel):
    key = "triangular"
    name = "Triangular"
    method_category = GenerationMethod.INVERSE
    method_detail = (
        "Fc = (c − a)/(b − a); si U < Fc: X = a + √(U(b − a)(c − a)), "
        "si no: X = b − √((1 − U)(b − a)(b − c))"
    )
    pdf_formula = "f(x) = 2(x − a)/[(b − a)(c − a)] si a ≤ x ≤ c;  2(b − x)/[(b − a)(b − c)] si c < x ≤ b"
    mean_formula = "E[X] = (a + b + c)/3"
    variance_formula = "Var(X) = (a² + b² + c² − ab − ac − bc)/18"
    support_text = "[a, b]"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        a = require_finite("a", params.get("a"))
        c = require_finite("c", params.get("c"))
        b = require_finite("b", params.get("b"))
        if not a < b:
            raise DistributionParameterError(f"Triangular: se requiere a < b (a = {a}, b = {b}).")
        if not a <= c <= b:
            raise DistributionParameterError(f"Triangular: la moda c = {c} debe cumplir a ≤ c ≤ b.")
        return {"a": a, "c": c, "b": b}

    def _generate(self, rng: np.random.Generator, n: int):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        fc = (c - a) / (b - a)                 # F(c): probabilidad acumulada hasta la moda
        u = rng.random(n)
        left = a + np.sqrt(u * (b - a) * (c - a))              # inversa del tramo creciente
        right = b - np.sqrt((1.0 - u) * (b - a) * (b - c))     # inversa del tramo decreciente
        return np.where(u < fc, left, right), None

    def theoretical_mean(self) -> float:
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return (a + b + c) / 3

    def theoretical_variance(self) -> float:
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return (a**2 + b**2 + c**2 - a * b - a * c - b * c) / 18

    def scipy_distribution(self):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return stats.triang(c=(c - a) / (b - a), loc=a, scale=b - a)

    def support(self) -> tuple[float, float]:
        return self.params["a"], self.params["b"]
