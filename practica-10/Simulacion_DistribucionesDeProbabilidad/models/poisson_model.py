"""Distribución de Poisson(λ) generada por aceptación-rechazo DISCRETO con propuesta geométrica.

El algoritmo es el mismo que en el caso continuo, cambiando densidades por funciones de masa:

    Objetivo:  P(X = k) = e^(−λ)·λ^k/k!,                 k = 0, 1, 2, ...
    Propuesta: g(k) = p·(1 − p)^k  (geométrica que cuenta fracasos antes del primer éxito),
               con p = 1/(1 + λ) para que su media (1 − p)/p sea igual a λ.
               Se genera por transformada inversa: Y = ⌊ln(1 − U)/ln(1 − p)⌋.

Demostración de que M es válida:
    r(k) = P(X = k)/g(k) = (e^(−λ)/p)·c^k/k!,   c = λ/(1 − p) = λ + 1
    r(k + 1)/r(k) = c/(k + 1): r crece mientras k + 1 < c y decrece cuando k + 1 > c.
    ⇒ el máximo global está en k* = ⌊c⌋ (si c es entero, k = c − 1 y k = c empatan).
    Con λ = 4: c = 5, k* = 5, M = r(5) ≈ 2.384849, eficiencia 1/M ≈ 41.93 %.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats
from scipy.special import gammaln

from .acceptance_rejection import AcceptanceRejectionDistribution, Envelope
from .distribution_base import require_positive


class PoissonModel(AcceptanceRejectionDistribution):
    key = "poisson"
    name = "Poisson"
    is_discrete = True
    method_detail = "propuesta Geométrica(p = 1/(1 + λ)) en {0, 1, 2, ...}; aceptar Y si U ≤ P(X=Y)/(M·g(Y))"
    pdf_formula = "P(X = k) = e^(−λ)·λ^k/k!,  k = 0, 1, 2, ..."
    mean_formula = "E[X] = λ"
    variance_formula = "Var(X) = λ"
    support_text = "{0, 1, 2, ...}"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        return {"lam": require_positive("λ", params.get("lam"))}

    def geometric_p(self) -> float:
        return 1.0 / (1.0 + self.params["lam"])

    def _log_ratio(self, k: np.ndarray) -> np.ndarray:
        """ln r(k) = ln P(X = k) − ln g(k), calculado con logaritmos para evitar desbordes."""
        lam, p = self.params["lam"], self.geometric_p()
        k = np.asarray(k, dtype=float)
        return (-lam + k * math.log(lam) - gammaln(k + 1)) - (math.log(p) + k * math.log1p(-p))

    def envelope(self) -> Envelope:
        lam, p = self.params["lam"], self.geometric_p()
        c = lam / (1.0 - p)
        k_star = int(math.floor(c))
        candidates = np.array([k for k in (k_star - 1, k_star) if k >= 0])
        constant_m = float(np.exp(self._log_ratio(candidates).max()))
        log_q = math.log1p(-p)

        def proposal_pmf(k: np.ndarray) -> np.ndarray:
            k = np.asarray(k, dtype=float)
            valid = (k >= 0) & (k == np.floor(k))
            return np.where(valid, p * np.exp(np.where(valid, k, 0.0) * log_q), 0.0)

        def sampler(rng: np.random.Generator, size: int) -> np.ndarray:
            u = rng.random(size)                               # 1 − U ∈ (0, 1]
            return np.floor(np.log1p(-u) / log_q).astype(np.int64)

        justification = (
            f"r(k) = P(X=k)/g(k) = (e^(−λ)/p)·c^k/k! con c = λ/(1 − p) = {c:.6f}. Como r(k+1)/r(k) = c/(k+1), "
            f"r crece mientras k + 1 < c y decrece después; el máximo global está en k* = ⌊c⌋ = {k_star}. "
            f"Por lo tanto P(X = k) ≤ M·g(k) para todo k ≥ 0 con M = {constant_m:.6f}."
        )
        return Envelope(
            target_density=self.scipy_distribution().pmf,
            proposal_density=proposal_pmf,
            proposal_sampler=sampler,
            constant_m=constant_m,
            proposal_name=f"Geométrica(p = {p:.6g}) en {{0, 1, 2, ...}}",
            justification=justification,
        )

    def envelope_check_grid(self) -> np.ndarray:
        lam = self.params["lam"]
        return np.arange(0, int(lam + 40 * math.sqrt(lam) + 50))

    def theoretical_mean(self) -> float:
        return self.params["lam"]

    def theoretical_variance(self) -> float:
        return self.params["lam"]

    def scipy_distribution(self):
        return stats.poisson(self.params["lam"])

    def support(self) -> tuple[float, float]:
        return 0.0, np.inf
