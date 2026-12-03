"""Algoritmo de aceptación-rechazo (módulo independiente y genérico).

Objetivo: generar valores de una densidad (o función de masa) f que es difícil de invertir,
usando una distribución propuesta g fácil de generar y una constante M tal que

        f(x) ≤ M·g(x)   para todo x del soporte de f.

Algoritmo:
    1. Generar un candidato Y ~ g.
    2. Generar U ~ U(0, 1), independiente de Y.
    3. Si U ≤ f(Y)/(M·g(Y)), aceptar X = Y; si no, rechazar Y.
    4. Repetir hasta reunir las n muestras.

Cada candidato se acepta con probabilidad 1/M (eficiencia teórica), por lo que en promedio se
necesitan M candidatos por cada valor aceptado. Si alguna vez f(Y)/(M·g(Y)) > 1, la constante M
no es una envolvente válida y el algoritmo se detiene con un error.

Implementación: los candidatos se procesan por lotes con NumPy (mucho más rápido que un bucle de
Python), pero en el mismo orden en que los procesaría el algoritmo secuencial. Al reunir la
n-ésima aceptación se descartan los candidatos sobrantes del lote y NO se cuentan, de modo que los
contadores son exactamente los del algoritmo uno a uno.
"""
from __future__ import annotations

import time
from abc import abstractmethod
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .distribution_base import DistributionModel, GenerationMethod, validate_sample_size

DensityFunction = Callable[[np.ndarray], np.ndarray]
ProposalSampler = Callable[[np.random.Generator, int], np.ndarray]

RATIO_TOLERANCE = 1e-9   # margen para errores de redondeo cuando f(Y) = M·g(Y) exactamente


class EnvelopeError(ValueError):
    """La constante M no cumple f(x) ≤ M·g(x)."""


@dataclass(frozen=True)
class Envelope:
    """Datos que una distribución entrega para ser generada por aceptación-rechazo."""

    target_density: DensityFunction        # f(x)
    proposal_density: DensityFunction      # g(x)
    proposal_sampler: ProposalSampler      # genera candidatos Y ~ g
    constant_m: float                      # M ≥ sup f(x)/g(x)
    proposal_name: str                     # descripción de g para tablas e informe
    justification: str                     # demostración de que M es válida

    def __post_init__(self) -> None:
        if not np.isfinite(self.constant_m) or self.constant_m < 1.0 - RATIO_TOLERANCE:
            # f y g integran 1, así que sup f/g ≥ 1: un M < 1 nunca puede ser envolvente.
            raise EnvelopeError(f"M = {self.constant_m} no es válida: debe ser finita y M ≥ 1.")

    @property
    def theoretical_efficiency(self) -> float:
        """Probabilidad de aceptar un candidato: 1/M."""
        return 1.0 / self.constant_m

    def acceptance_ratio(self, y: np.ndarray) -> np.ndarray:
        """Calcula f(y)/(M·g(y)) y verifica que no supere 1."""
        f = np.asarray(self.target_density(y), dtype=float)
        g = np.asarray(self.proposal_density(y), dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = f / (self.constant_m * g)
        ratio = np.where((f == 0.0) & (g == 0.0), 0.0, ratio)   # puntos fuera de ambos soportes
        if not np.all(np.isfinite(ratio)) or np.any(ratio > 1.0 + RATIO_TOLERANCE):
            worst = float(np.nanmax(np.where(np.isfinite(ratio), ratio, np.inf)))
            raise EnvelopeError(
                f"La envolvente no es válida: f(x)/(M·g(x)) llega a {worst:.6f} > 1 "
                f"(M = {self.constant_m:.6f}, propuesta {self.proposal_name})."
            )
        return ratio

    def verify_on_grid(self, grid: np.ndarray) -> float:
        """Comprueba numéricamente f ≤ M·g sobre una malla; devuelve el máximo de f/(M·g)."""
        return float(np.max(self.acceptance_ratio(np.asarray(grid))))


@dataclass(frozen=True)
class AcceptanceRejectionReport:
    """Registro de una ejecución del algoritmo."""

    distribution: str
    proposal: str
    constant_m: float
    candidates: int
    accepted: int
    elapsed_seconds: float
    max_ratio_observed: float              # máx f(Y)/(M·g(Y)) entre los candidatos; siempre ≤ 1

    @property
    def rejected(self) -> int:
        return self.candidates - self.accepted

    @property
    def acceptance_rate(self) -> float:
        """Tasa experimental de aceptación en %: (aceptados / candidatos)·100."""
        return 100.0 * self.accepted / self.candidates

    @property
    def theoretical_efficiency(self) -> float:
        """Eficiencia teórica en %: (1/M)·100."""
        return 100.0 / self.constant_m

    def to_dict(self) -> dict:
        return {
            "distribution": self.distribution,
            "proposal": self.proposal,
            "constant_m": self.constant_m,
            "candidates": self.candidates,
            "accepted": self.accepted,
            "elapsed_seconds": self.elapsed_seconds,
            "max_ratio_observed": self.max_ratio_observed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AcceptanceRejectionReport":
        return cls(**data)


class AcceptanceRejectionSampler:
    """Ejecuta el algoritmo de aceptación-rechazo para una envolvente dada."""

    MIN_BATCH = 256

    def __init__(self, envelope: Envelope, distribution_name: str) -> None:
        self.envelope = envelope
        self.distribution_name = distribution_name

    def _batch_size(self, remaining: int) -> int:
        # En promedio hacen falta M candidatos por aceptación; un 10 % extra evita muchos lotes pequeños.
        return max(self.MIN_BATCH, int(np.ceil(remaining * self.envelope.constant_m * 1.10)))

    def sample(self, rng: np.random.Generator, n: int) -> tuple[np.ndarray, AcceptanceRejectionReport]:
        n = validate_sample_size(n)
        start = time.perf_counter()
        accepted_parts: list[np.ndarray] = []
        accepted = 0
        candidates = 0
        max_ratio = 0.0

        while accepted < n:
            remaining = n - accepted
            batch = self._batch_size(remaining)
            y = self.envelope.proposal_sampler(rng, batch)       # paso 1: candidatos Y ~ g
            u = rng.random(batch)                                 # paso 2: U ~ U(0, 1)
            ratio = self.envelope.acceptance_ratio(y)             # f(Y)/(M·g(Y)), verificado ≤ 1
            accepted_idx = np.flatnonzero(u <= ratio)             # paso 3: criterio de aceptación

            if accepted_idx.size >= remaining:
                # La n-ésima aceptación ocurre en este lote: se cuentan solo los candidatos
                # examinados hasta ella, igual que en el algoritmo secuencial.
                last = int(accepted_idx[remaining - 1])
                candidates += last + 1
                accepted_parts.append(y[accepted_idx[:remaining]])
                max_ratio = max(max_ratio, float(ratio[: last + 1].max()))
                accepted = n
            else:
                candidates += batch
                accepted_parts.append(y[accepted_idx])
                max_ratio = max(max_ratio, float(ratio.max()))
                accepted += accepted_idx.size

        samples = np.concatenate(accepted_parts)
        report = AcceptanceRejectionReport(
            distribution=self.distribution_name,
            proposal=self.envelope.proposal_name,
            constant_m=self.envelope.constant_m,
            candidates=candidates,
            accepted=int(samples.size),
            elapsed_seconds=time.perf_counter() - start,
            max_ratio_observed=max_ratio,
        )
        return samples, report


class AcceptanceRejectionDistribution(DistributionModel):
    """Base de las distribuciones que se generan por aceptación-rechazo.

    Cada subclase solo debe aportar su envolvente (f, g, generador de g, M y la demostración)
    y una malla para verificar numéricamente f ≤ M·g; la generación es común.
    """

    method_category = GenerationMethod.ACCEPT_REJECT

    @abstractmethod
    def envelope(self) -> Envelope:
        """Construye la envolvente (propuesta g y constante M) de la distribución."""

    @abstractmethod
    def envelope_check_grid(self) -> np.ndarray:
        """Puntos del soporte donde se verifica numéricamente f(x) ≤ M·g(x)."""

    def _generate(self, rng: np.random.Generator, n: int):
        return AcceptanceRejectionSampler(self.envelope(), self.name).sample(rng, n)

    def formulas(self) -> dict[str, str]:
        env = self.envelope()
        result = super().formulas()
        result["Propuesta g(x)"] = env.proposal_name
        result["Constante M"] = f"{env.constant_m:.6f}  (eficiencia teórica 1/M = {100 / env.constant_m:.4f} %)"
        result["Validez de M"] = env.justification
        return result
