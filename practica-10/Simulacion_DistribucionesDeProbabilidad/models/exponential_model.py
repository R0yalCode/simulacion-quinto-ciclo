"""Distribución Exponencial con tasa λ."""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, GenerationMethod, require_positive


class ExponentialModel(DistributionModel):
    key = "exponencial"
    name = "Exponencial"
    method_category = GenerationMethod.INVERSE
    method_detail = "F(x) = 1 − e^(−λx)  ⇒  X = −ln(1 − U)/λ,  U ~ U(0, 1)"
    pdf_formula = "f(x) = λ·e^(−λx),  x ≥ 0"
    mean_formula = "E[X] = 1/λ"
    variance_formula = "Var(X) = 1/λ²"
    support_text = "[0, ∞)"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        return {"lam": require_positive("λ", params.get("lam"))}

    def _generate(self, rng: np.random.Generator, n: int):
        lam = self.params["lam"]
        u = rng.random(n)                      # U ∈ [0, 1)  ⇒  1 − U ∈ (0, 1]: el logaritmo es finito
        return -np.log1p(-u) / lam, None       # log1p(−u) = ln(1 − u) con mejor precisión numérica

    def theoretical_mean(self) -> float:
        return 1.0 / self.params["lam"]

    def theoretical_variance(self) -> float:
        return 1.0 / self.params["lam"] ** 2

    def scipy_distribution(self):
        return stats.expon(scale=1.0 / self.params["lam"])

    def support(self) -> tuple[float, float]:
        return 0.0, np.inf
