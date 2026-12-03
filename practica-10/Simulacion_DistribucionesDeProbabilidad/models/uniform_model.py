"""Distribución Uniforme continua U(a, b)."""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, DistributionParameterError, GenerationMethod, require_finite


class UniformModel(DistributionModel):
    key = "uniforme"
    name = "Uniforme"
    method_category = GenerationMethod.INVERSE
    method_detail = "F(x) = (x − a)/(b − a)  ⇒  X = a + (b − a)·U,  U ~ U(0, 1)"
    pdf_formula = "f(x) = 1/(b − a),  a ≤ x ≤ b"
    mean_formula = "E[X] = (a + b)/2"
    variance_formula = "Var(X) = (b − a)²/12"
    support_text = "[a, b]"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        a = require_finite("a", params.get("a"))
        b = require_finite("b", params.get("b"))
        if a >= b:
            raise DistributionParameterError(f"Uniforme: se requiere a < b (a = {a}, b = {b}).")
        return {"a": a, "b": b}

    def _generate(self, rng: np.random.Generator, n: int):
        a, b = self.params["a"], self.params["b"]
        u = rng.random(n)                      # U ∈ [0, 1)
        return a + (b - a) * u, None           # inversa de la función de distribución

    def theoretical_mean(self) -> float:
        return (self.params["a"] + self.params["b"]) / 2

    def theoretical_variance(self) -> float:
        return (self.params["b"] - self.params["a"]) ** 2 / 12

    def scipy_distribution(self):
        a, b = self.params["a"], self.params["b"]
        return stats.uniform(loc=a, scale=b - a)

    def support(self) -> tuple[float, float]:
        return self.params["a"], self.params["b"]
