"""Distribución Beta(α, β) generada por aceptación-rechazo con propuesta Uniforme(0, 1).

Envolvente:
    g(x) = 1 en [0, 1]  (Uniforme(0, 1))
    M = máx f(x) = f(x*),  x* = (α − 1)/(α + β − 2)  (moda)

Validez: con α ≥ 1 y β ≥ 1 la densidad es continua y acotada en [0, 1] y unimodal, de modo que
f(x)/g(x) = f(x) ≤ f(x*) = M en todo el soporte. Con α = 2, β = 5:
    B(2, 5) = Γ(2)Γ(5)/Γ(7) = 1/30,  x* = 1/5,  M = 30·0.2·0.8⁴ = 2.4576,  1/M ≈ 40.69 %.

Si α < 1 o β < 1 la densidad tiende a infinito en un extremo y NINGUNA constante M sirve con una
propuesta uniforme; por eso esos parámetros se rechazan con un error controlado.
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .acceptance_rejection import AcceptanceRejectionDistribution, Envelope
from .distribution_base import DistributionParameterError, require_positive


def _uniform_density(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return np.where((x >= 0.0) & (x <= 1.0), 1.0, 0.0)


def _uniform_sampler(rng: np.random.Generator, size: int) -> np.ndarray:
    return rng.random(size)


class BetaModel(AcceptanceRejectionDistribution):
    key = "beta"
    name = "Beta"
    method_detail = "propuesta Uniforme(0, 1); aceptar Y si U ≤ f(Y)/M"
    pdf_formula = "f(x) = x^(α−1)·(1 − x)^(β−1)/B(α, β),  0 ≤ x ≤ 1"
    mean_formula = "E[X] = α/(α + β)"
    variance_formula = "Var(X) = αβ/[(α + β)²(α + β + 1)]"
    support_text = "[0, 1]"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        alpha = require_positive("α", params.get("alpha"))
        beta = require_positive("β", params.get("beta"))
        if alpha < 1 or beta < 1:
            raise DistributionParameterError(
                "Beta: con α < 1 o β < 1 la densidad no es acotada y la propuesta uniforme no tiene "
                f"una constante M finita (α = {alpha}, β = {beta}). Use α ≥ 1 y β ≥ 1."
            )
        return {"alpha": alpha, "beta": beta}

    def mode(self) -> float:
        alpha, beta = self.params["alpha"], self.params["beta"]
        if alpha + beta == 2:          # α = β = 1: Beta(1, 1) es la uniforme; cualquier punto es moda
            return 0.5
        return (alpha - 1) / (alpha + beta - 2)

    def envelope(self) -> Envelope:
        dist = self.scipy_distribution()
        mode = self.mode()
        constant_m = float(dist.pdf(mode))
        justification = (
            f"g(x) = 1, así que f(x)/g(x) = f(x). Con α, β ≥ 1, f es continua y unimodal en [0, 1]; "
            f"su único máximo está en la moda x* = (α − 1)/(α + β − 2) = {mode:.6f}. "
            f"Por lo tanto f(x) ≤ f(x*) = M = {constant_m:.6f} para todo x ∈ [0, 1]."
        )
        return Envelope(
            target_density=dist.pdf,
            proposal_density=_uniform_density,
            proposal_sampler=_uniform_sampler,
            constant_m=constant_m,
            proposal_name="Uniforme(0, 1), g(x) = 1",
            justification=justification,
        )

    def envelope_check_grid(self) -> np.ndarray:
        return np.linspace(0.0, 1.0, 100_001)

    def theoretical_mean(self) -> float:
        alpha, beta = self.params["alpha"], self.params["beta"]
        return alpha / (alpha + beta)

    def theoretical_variance(self) -> float:
        alpha, beta = self.params["alpha"], self.params["beta"]
        return alpha * beta / ((alpha + beta) ** 2 * (alpha + beta + 1))

    def scipy_distribution(self):
        return stats.beta(self.params["alpha"], self.params["beta"])

    def support(self) -> tuple[float, float]:
        return 0.0, 1.0
