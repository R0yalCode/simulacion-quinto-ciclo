"""Distribución Erlang(k, λ): suma de k exponenciales independientes de tasa λ.

Es un caso particular de la Gamma cuyo parámetro de forma k es ENTERO (Gamma(k, θ = 1/λ)).
Justamente porque k es entero, se puede generar por convolución:

    X = E1 + E2 + ... + Ek,   Ei = −ln(1 − Ui)/λ   ⇒   X = −(1/λ)·Σ ln(1 − Ui)

La Gamma de la práctica tiene forma 3.5 (no entera) y no admite esta construcción; por eso se
genera con aceptación-rechazo (ver gamma_model.py).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from .distribution_base import DistributionModel, DistributionParameterError, GenerationMethod, require_positive


def erlang_by_convolution(rng: np.random.Generator, k: int, scale: float, size: int) -> np.ndarray:
    """Suma k exponenciales de media `scale` generadas por transformada inversa.

    Se suman logaritmos (en lugar de multiplicar las k uniformes y aplicar un único logaritmo)
    para evitar que el producto se haga 0 por subdesbordamiento cuando k es grande.
    """
    u = rng.random((size, k))
    return -scale * np.log1p(-u).sum(axis=1)


class ErlangModel(DistributionModel):
    key = "erlang"
    name = "Erlang"
    method_category = GenerationMethod.DIRECT
    method_detail = "Convolución de k exponenciales: X = −(1/λ)·Σ ln(1 − Uᵢ), i = 1…k"
    pdf_formula = "f(x) = λᵏ·x^(k−1)·e^(−λx)/(k − 1)!,  x ≥ 0,  k entero"
    mean_formula = "E[X] = k/λ"
    variance_formula = "Var(X) = k/λ²"
    support_text = "[0, ∞)"

    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        k = params.get("k")
        message = f"Erlang: k debe ser un entero positivo (se recibió {k!r})."
        try:
            k_value = float(k)
        except (TypeError, ValueError) as error:
            raise DistributionParameterError(message) from error
        if isinstance(k, bool) or not k_value.is_integer() or k_value < 1:
            raise DistributionParameterError(message)
        return {"k": int(k_value), "lam": require_positive("λ", params.get("lam"))}

    def _generate(self, rng: np.random.Generator, n: int):
        return erlang_by_convolution(rng, self.params["k"], 1.0 / self.params["lam"], n), None

    def theoretical_mean(self) -> float:
        return self.params["k"] / self.params["lam"]

    def theoretical_variance(self) -> float:
        return self.params["k"] / self.params["lam"] ** 2

    def scipy_distribution(self):
        return stats.erlang(self.params["k"], scale=1.0 / self.params["lam"])

    def support(self) -> tuple[float, float]:
        return 0.0, np.inf
