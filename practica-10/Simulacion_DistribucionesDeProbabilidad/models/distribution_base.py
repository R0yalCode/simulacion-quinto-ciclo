"""Clase base de las nueve distribuciones de probabilidad.

Cada distribución concreta define:
  * sus parámetros y su validación,
  * su método de generación (transformada inversa, generación directa o aceptación-rechazo),
  * sus momentos teóricos (esperanza y varianza) calculados con las fórmulas de la práctica,
  * su objeto equivalente de SciPy, usado para la densidad/masa teórica, la curtosis y las pruebas.

El método `generate` de esta clase es común a todas: valida el tamaño solicitado, llama al
generador concreto, mide el tiempo y comprueba que las muestras tengan el tamaño correcto y
respeten el soporte de la distribución.
"""
from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:  # solo para anotaciones; evita una importación circular
    from .acceptance_rejection import AcceptanceRejectionReport


class DistributionParameterError(ValueError):
    """Se lanza cuando los parámetros de una distribución no son válidos."""


class SampleValidationError(RuntimeError):
    """Se lanza cuando las muestras generadas no cumplen el tamaño o el soporte esperado."""


class GenerationMethod:
    """Categorías de métodos de generación que distingue la práctica."""

    INVERSE = "Transformada inversa"
    DIRECT = "Generación directa"
    ACCEPT_REJECT = "Aceptación-rechazo"


@dataclass(frozen=True)
class GenerationResult:
    """Resultado de generar una muestra: valores, tiempo y, si aplica, el registro de A-R."""

    samples: np.ndarray
    elapsed_seconds: float
    acceptance_report: "AcceptanceRejectionReport | None" = None


def validate_sample_size(n: Any) -> int:
    """Comprueba que el tamaño de muestra sea un entero positivo."""
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)):
        raise ValueError(f"El tamaño de muestra debe ser un entero; se recibió {n!r}.")
    if n <= 0:
        raise ValueError(f"El tamaño de muestra debe ser mayor que 0; se recibió {n}.")
    return int(n)


def require_finite(name: str, value: Any) -> float:
    """Convierte un parámetro a float y comprueba que sea un número finito."""
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise DistributionParameterError(f"El parámetro {name} debe ser numérico.") from error
    if not math.isfinite(number):
        raise DistributionParameterError(f"El parámetro {name} debe ser un número finito.")
    return number


def require_positive(name: str, value: Any) -> float:
    number = require_finite(name, value)
    if number <= 0:
        raise DistributionParameterError(f"El parámetro {name} debe ser mayor que 0 (se recibió {value}).")
    return number


class DistributionModel(ABC):
    """Contrato común de las distribuciones de la práctica."""

    key: str = ""                 # identificador y nombre del gráfico, p. ej. "uniforme"
    name: str = ""                # nombre para mostrar, p. ej. "Uniforme"
    is_discrete: bool = False
    method_category: str = ""     # una de las constantes de GenerationMethod
    method_detail: str = ""       # fórmula o algoritmo concreto que se usa
    pdf_formula: str = ""
    mean_formula: str = ""
    variance_formula: str = ""
    support_text: str = ""

    def __init__(self, **params: Any) -> None:
        self.params: dict[str, float] = self._validate_parameters(dict(params))

    # ------------------------------------------------------------------ contrato de cada modelo
    @abstractmethod
    def _validate_parameters(self, params: dict[str, Any]) -> dict[str, float]:
        """Valida y normaliza los parámetros; lanza DistributionParameterError si no son válidos."""

    @abstractmethod
    def _generate(
        self, rng: np.random.Generator, n: int
    ) -> tuple[np.ndarray, "AcceptanceRejectionReport | None"]:
        """Genera n valores con el método propio de la distribución."""

    @abstractmethod
    def theoretical_mean(self) -> float:
        """Esperanza matemática E[X] calculada con la fórmula de la distribución."""

    @abstractmethod
    def theoretical_variance(self) -> float:
        """Varianza poblacional Var(X) calculada con la fórmula de la distribución."""

    @abstractmethod
    def scipy_distribution(self):
        """Distribución equivalente de scipy.stats (objeto 'congelado')."""

    @abstractmethod
    def support(self) -> tuple[float, float]:
        """Extremos (inferior, superior) del soporte; pueden ser ±inf."""

    # ------------------------------------------------------------------ comportamiento común
    def theoretical_std(self) -> float:
        return math.sqrt(self.theoretical_variance())

    def theoretical_excess_kurtosis(self) -> float:
        """Curtosis en exceso (γ2) de SciPy; se usa para el error estándar de la varianza."""
        return float(self.scipy_distribution().stats(moments="k"))

    def density(self, x: np.ndarray) -> np.ndarray:
        """f(x) para distribuciones continuas o P(X = x) para discretas."""
        dist = self.scipy_distribution()
        return dist.pmf(x) if self.is_discrete else dist.pdf(x)

    def parameters_text(self) -> str:
        return ", ".join(f"{self._symbol(name)} = {value:g}" for name, value in self.params.items())

    @staticmethod
    def _symbol(name: str) -> str:
        symbols = {"alpha": "α", "beta": "β", "lam": "λ", "theta": "θ", "mu": "μ", "sigma": "σ"}
        return symbols.get(name, name)

    def generate(self, rng: np.random.Generator, n: int) -> GenerationResult:
        """Genera n muestras, mide el tiempo y valida tamaño y soporte."""
        n = validate_sample_size(n)
        start = time.perf_counter()
        samples, report = self._generate(rng, n)
        elapsed = time.perf_counter() - start
        samples = np.asarray(samples)
        self.validate_samples(samples, n)
        return GenerationResult(samples=samples, elapsed_seconds=elapsed, acceptance_report=report)

    def validate_samples(self, samples: np.ndarray, expected_size: int) -> None:
        """Comprueba tamaño, valores finitos, soporte y (si es discreta) que sean enteros."""
        if samples.ndim != 1 or samples.size != expected_size:
            raise SampleValidationError(
                f"{self.name}: se esperaban {expected_size} muestras y se obtuvieron {samples.size}."
            )
        if not np.all(np.isfinite(samples)):
            raise SampleValidationError(f"{self.name}: se generaron valores no finitos.")
        low, high = self.support()
        if np.any(samples < low) or np.any(samples > high):
            raise SampleValidationError(
                f"{self.name}: hay valores fuera del soporte [{low}, {high}] "
                f"(mín = {samples.min()}, máx = {samples.max()})."
            )
        if self.is_discrete and not np.all(samples == np.floor(samples)):
            raise SampleValidationError(f"{self.name}: la distribución es discreta y hay valores no enteros.")

    def formulas(self) -> dict[str, str]:
        """Fórmulas para mostrar en el menú y en el informe."""
        label = "Función de masa" if self.is_discrete else "Función de densidad"
        return {
            label: self.pdf_formula,
            "Esperanza": self.mean_formula,
            "Varianza": self.variance_formula,
            "Soporte": self.support_text,
            "Método de generación": f"{self.method_category}: {self.method_detail}",
        }

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.parameters_text()})"
