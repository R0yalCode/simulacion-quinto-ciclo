"""Distribución Normal N(μ, σ²) generada con la transformación de Box-Muller."""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, GenerationMethod, require_finite, require_positive


def box_muller(rng: np.random.Generator, n: int) -> np.ndarray:
    """Devuelve n valores N(0, 1) independientes.

    Con U1, U2 ~ U(0, 1) independientes:
        R = √(−2 ln U1),  Θ = 2πU2,  Z1 = R·cos Θ,  Z2 = R·sin Θ
    Z1 y Z2 son normales estándar independientes; por eso cada par de uniformes da dos normales.
    """
    pairs = (n + 1) // 2
    u1 = 1.0 - rng.random(pairs)           # U1 ∈ (0, 1]: evita ln(0)
    u2 = rng.random(pairs)
    radius = np.sqrt(-2.0 * np.log(u1))
    angle = 2.0 * np.pi * u2
    return np.concatenate((radius * np.cos(angle), radius * np.sin(angle)))[:n]


class NormalModel(DistributionModel):
    key = "normal"
    name = "Normal"
    method_category = GenerationMethod.DIRECT
    method_detail = "Box-Muller: Z = √(−2 ln U1)·cos(2πU2),  X = μ + σZ"
    pdf_formula = "f(x) = [1/(σ√(2π))]·exp[−(x − μ)²/(2σ²)]"
    mean_formula = "E[X] = μ"
    variance_formula = "Var(X) = σ²"
    support_text = "(−∞, ∞)"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        return {"mu": require_finite("μ", params.get("mu")), "sigma": require_positive("σ", params.get("sigma"))}

    def _generate(self, rng: np.random.Generator, n: int):
        return self.params["mu"] + self.params["sigma"] * box_muller(rng, n), None

    def theoretical_mean(self) -> float:
        return self.params["mu"]

    def theoretical_variance(self) -> float:
        return self.params["sigma"] ** 2

    def scipy_distribution(self):
        return stats.norm(loc=self.params["mu"], scale=self.params["sigma"])

    def support(self) -> tuple[float, float]:
        return -np.inf, np.inf
