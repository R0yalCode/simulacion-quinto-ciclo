"""Configuración central de la Práctica 10.

Aquí se definen la semilla, el tamaño de muestra, los parámetros de las nueve distribuciones
y las rutas de salida. Para cambiar un parámetro basta con editar DISTRIBUTION_PARAMETERS;
los modelos validan los valores al crearse y rechazan combinaciones inválidas.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path

# ----------------------------------------------------------------------------------------------
# Rutas del proyecto
# ----------------------------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RESULTS_DIR = BASE_DIR / "data" / "results"
OUTPUTS_DIR = BASE_DIR / "outputs"

# ----------------------------------------------------------------------------------------------
# Parámetros de la simulación
# ----------------------------------------------------------------------------------------------
SEED = 42                                       # semilla fija para reproducir los experimentos
SAMPLE_SIZE = 10_000                            # muestras por distribución (9 × 10 000 = 90 000)
MIN_SAMPLE_SIZE = 10                            # la varianza muestral necesita al menos 2 datos
MAX_SAMPLE_SIZE = 1_000_000
MAX_SEED = 2**32 - 1
CONVERGENCE_SIZES = (100, 1_000, 10_000, 100_000)  # experimento de tamaños de muestra
DECIMALS = 6                                    # precisión de las tablas

# Orden de presentación y parámetros iniciales de la práctica.
# La clave de cada distribución también es el nombre de su gráfico (uniforme.png, beta.png, ...).
DISTRIBUTION_PARAMETERS: dict[str, dict[str, float]] = {
    "uniforme": {"a": 2.0, "b": 8.0},
    "beta": {"alpha": 2.0, "beta": 5.0},
    "erlang": {"k": 4, "lam": 2.0},
    "triangular": {"a": 1.0, "c": 4.0, "b": 9.0},
    "exponencial": {"lam": 0.5},
    "gamma": {"alpha": 3.5, "theta": 1.2},
    "poisson": {"lam": 4.0},
    "johnson_su": {"a": -0.5, "b": 1.2, "loc": 0.0, "scale": 1.0},
    "normal": {"mu": 50.0, "sigma": 8.0},
}
DISTRIBUTION_ORDER: tuple[str, ...] = tuple(DISTRIBUTION_PARAMETERS)


@dataclass
class SimulationSettings:
    """Configuración modificable en tiempo de ejecución (desde el menú o desde las pruebas)."""

    seed: int = SEED
    sample_size: int = SAMPLE_SIZE
    parameters: dict[str, dict[str, float]] = field(
        default_factory=lambda: copy.deepcopy(DISTRIBUTION_PARAMETERS)
    )
    convergence_sizes: tuple[int, ...] = CONVERGENCE_SIZES
    outputs_dir: Path = OUTPUTS_DIR
    data_dir: Path = DATA_RESULTS_DIR

    @property
    def graphs_dir(self) -> Path:
        return self.outputs_dir / "graphs"

    @property
    def tables_dir(self) -> Path:
        return self.outputs_dir / "tables"

    @property
    def reports_dir(self) -> Path:
        return self.outputs_dir / "reports"

    def ensure_directories(self) -> None:
        """Crea las carpetas de salida si no existen."""
        for folder in (self.graphs_dir, self.tables_dir, self.reports_dir, self.data_dir):
            folder.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def validate_sample_size(value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("El tamaño de muestra debe ser un número entero.")
        if not MIN_SAMPLE_SIZE <= value <= MAX_SAMPLE_SIZE:
            raise ValueError(
                f"El tamaño de muestra debe estar entre {MIN_SAMPLE_SIZE} y {MAX_SAMPLE_SIZE:,}."
            )
        return value

    @staticmethod
    def validate_seed(value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("La semilla debe ser un número entero.")
        if not 0 <= value <= MAX_SEED:
            raise ValueError(f"La semilla debe estar entre 0 y {MAX_SEED}.")
        return value
