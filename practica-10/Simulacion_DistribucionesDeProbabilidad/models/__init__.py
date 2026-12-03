"""MODELO: distribuciones, aceptación-rechazo y cálculos estadísticos."""
from __future__ import annotations

from typing import Mapping

from .acceptance_rejection import (
    AcceptanceRejectionDistribution,
    AcceptanceRejectionReport,
    AcceptanceRejectionSampler,
    Envelope,
    EnvelopeError,
)
from .beta_model import BetaModel
from .distribution_base import (
    DistributionModel,
    DistributionParameterError,
    GenerationMethod,
    GenerationResult,
    SampleValidationError,
)
from .erlang_model import ErlangModel
from .exponential_model import ExponentialModel
from .gamma_model import GammaModel
from .johnson_model import JohnsonSUModel
from .normal_model import NormalModel
from .poisson_model import PoissonModel
from .statistics_model import StatisticalSummary, StatisticsCalculator
from .triangular_model import TriangularModel
from .uniform_model import UniformModel

# Registro: clave de la distribución → clase del modelo (en el orden de la práctica).
MODEL_CLASSES: dict[str, type[DistributionModel]] = {
    "uniforme": UniformModel,
    "beta": BetaModel,
    "erlang": ErlangModel,
    "triangular": TriangularModel,
    "exponencial": ExponentialModel,
    "gamma": GammaModel,
    "poisson": PoissonModel,
    "johnson_su": JohnsonSUModel,
    "normal": NormalModel,
}


def create_models(parameters: Mapping[str, Mapping[str, float]]) -> dict[str, DistributionModel]:
    """Crea (y valida) los nueve modelos a partir de un diccionario de parámetros."""
    missing = set(MODEL_CLASSES) - set(parameters)
    if missing:
        raise DistributionParameterError(f"Faltan parámetros para: {', '.join(sorted(missing))}.")
    return {key: cls(**parameters[key]) for key, cls in MODEL_CLASSES.items()}


__all__ = [
    "AcceptanceRejectionDistribution",
    "AcceptanceRejectionReport",
    "AcceptanceRejectionSampler",
    "BetaModel",
    "DistributionModel",
    "DistributionParameterError",
    "Envelope",
    "EnvelopeError",
    "ErlangModel",
    "ExponentialModel",
    "GammaModel",
    "GenerationMethod",
    "GenerationResult",
    "JohnsonSUModel",
    "MODEL_CLASSES",
    "NormalModel",
    "PoissonModel",
    "SampleValidationError",
    "StatisticalSummary",
    "StatisticsCalculator",
    "TriangularModel",
    "UniformModel",
    "create_models",
]
