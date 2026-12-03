"""Distribución Gamma(α, θ) generada por aceptación-rechazo con propuesta Erlang.

Diferencia con la Erlang: la Gamma admite una forma α REAL (aquí α = 3.5); la Erlang es el caso
de forma entera. Una Gamma de forma no entera no es una suma de exponenciales, así que no se puede
generar por convolución. Sí se puede usar una Erlang como propuesta en aceptación-rechazo:

    Objetivo:  f(x) = x^(α−1)·e^(−x/θ)/(Γ(α)θ^α)
    Propuesta: g(x) = Erlang(k, s) con k = ⌊α⌋ = 3 y escala s = αθ/k = 1.4
               (misma media que la objetivo: k·s = αθ = 4.2), generada por convolución.

Demostración de que M es válida:
    h(x) = f(x)/g(x) = C·x^(α−k)·e^(−x(1/θ − 1/s)),   C = Γ(k)s^k/(Γ(α)θ^α)
    * α − k = 0.5 > 0  y  1/θ − 1/s > 0 porque s = αθ/k > θ.
    * h(0) = 0, h(x) → 0 cuando x → ∞ (domina la exponencial).
    * h'(x) = 0 solo en x* = (α − k)/(1/θ − 1/s) = 0.5/(1/1.2 − 1/1.4) = 4.2.
    ⇒ M = h(x*) ≈ 1.084379 es el máximo global de h y f(x) ≤ M·g(x) para todo x > 0.
    Eficiencia teórica 1/M ≈ 92.22 %.

Si α es entero, la propuesta coincide con la objetivo (s = θ) y M = 1. Si α < 1 la densidad
tiende a infinito en 0 y la propuesta Erlang no sirve; esos parámetros se rechazan.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats

from .acceptance_rejection import AcceptanceRejectionDistribution, Envelope
from .distribution_base import DistributionParameterError, require_positive
from .erlang_model import erlang_by_convolution


class GammaModel(AcceptanceRejectionDistribution):
    key = "gamma"
    name = "Gamma"
    pdf_formula = "f(x) = x^(α−1)·e^(−x/θ)/[Γ(α)·θ^α],  x > 0,  α real"
    mean_formula = "E[X] = αθ"
    variance_formula = "Var(X) = αθ²"
    support_text = "(0, ∞)"

    @property
    def method_detail(self) -> str:  # depende de los parámetros (k y s de la propuesta)
        k, s = self.proposal_parameters()
        return f"propuesta Erlang(k = {k}, escala s = {s:g}); aceptar Y si U ≤ f(Y)/(M·g(Y))"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        alpha = require_positive("α", params.get("alpha"))
        theta = require_positive("θ", params.get("theta"))
        if alpha < 1:
            raise DistributionParameterError(
                f"Gamma: con α < 1 (α = {alpha}) la densidad no es acotada en 0 y la propuesta Erlang "
                "no tiene una constante M finita. Use α ≥ 1."
            )
        return {"alpha": alpha, "theta": theta}

    def proposal_parameters(self) -> tuple[int, float]:
        """k = ⌊α⌋ y escala s = αθ/k (la propuesta tiene la misma media que la Gamma)."""
        alpha, theta = self.params["alpha"], self.params["theta"]
        k = int(math.floor(alpha))
        return k, alpha * theta / k

    def mode_of_ratio(self) -> float | None:
        """Punto x* donde f/g alcanza su máximo (None si α es entero y f/g es constante)."""
        alpha, theta = self.params["alpha"], self.params["theta"]
        k, s = self.proposal_parameters()
        if alpha == k:
            return None
        return (alpha - k) / (1.0 / theta - 1.0 / s)

    def envelope(self) -> Envelope:
        alpha, theta = self.params["alpha"], self.params["theta"]
        k, s = self.proposal_parameters()
        target = self.scipy_distribution()
        proposal = stats.erlang(k, scale=s)
        x_star = self.mode_of_ratio()
        if x_star is None:
            constant_m = 1.0
            justification = "α es entero: la propuesta Erlang(k = α, s = θ) es idéntica a la objetivo y M = 1."
        else:
            # M = f(x*)/g(x*) calculado con logaritmos para mayor precisión.
            constant_m = float(np.exp(target.logpdf(x_star) - proposal.logpdf(x_star)))
            justification = (
                f"h(x) = f(x)/g(x) = C·x^(α−k)·e^(−x(1/θ − 1/s)) con α − k = {alpha - k:g} > 0 y "
                f"1/θ − 1/s = {1 / theta - 1 / s:.6f} > 0. h(0) = 0, h(x) → 0 si x → ∞ y h'(x) = 0 solo en "
                f"x* = (α − k)/(1/θ − 1/s) = {x_star:.6f}; por lo tanto M = h(x*) = {constant_m:.6f} es el "
                "máximo global y f(x) ≤ M·g(x) para todo x > 0."
            )

        def sampler(rng: np.random.Generator, size: int) -> np.ndarray:
            return erlang_by_convolution(rng, k, s, size)

        return Envelope(
            target_density=target.pdf,
            proposal_density=proposal.pdf,
            proposal_sampler=sampler,
            constant_m=constant_m,
            proposal_name=f"Erlang(k = {k}, escala s = {s:g}) por convolución",
            justification=justification,
        )

    def envelope_check_grid(self) -> np.ndarray:
        upper = self.theoretical_mean() + 40.0 * self.theoretical_std()
        return np.linspace(1e-9, upper, 200_001)

    def theoretical_mean(self) -> float:
        return self.params["alpha"] * self.params["theta"]

    def theoretical_variance(self) -> float:
        return self.params["alpha"] * self.params["theta"] ** 2

    def scipy_distribution(self):
        return stats.gamma(self.params["alpha"], scale=self.params["theta"])

    def support(self) -> tuple[float, float]:
        return 0.0, np.inf
