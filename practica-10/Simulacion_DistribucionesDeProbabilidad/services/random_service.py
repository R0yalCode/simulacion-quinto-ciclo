"""Servicio de generación aleatoria reproducible.

Se usa numpy.random.default_rng (generador PCG64). Cada distribución recibe su PROPIO flujo,
derivado de la semilla y de un identificador fijo de la distribución:

    rng = default_rng([semilla, id_distribución])

NumPy convierte esa lista en una SeedSequence que produce flujos estadísticamente independientes.
Ventajas:
  * La misma semilla reproduce exactamente los mismos resultados.
  * Generar una sola distribución (opción 2 del menú) da los mismos valores que generarlas todas
    (opción 1): el resultado no depende del orden en que se ejecuten.
  * En el experimento de tamaños de muestra, el caso n = 10 000 coincide con la muestra principal.
"""
from __future__ import annotations

import numpy as np

from config.settings import DISTRIBUTION_ORDER, SimulationSettings


class RandomService:
    def __init__(self, seed: int) -> None:
        self.seed = SimulationSettings.validate_seed(seed)

    @staticmethod
    def stream_id(key: str) -> int:
        try:
            return DISTRIBUTION_ORDER.index(key)
        except ValueError as error:
            raise KeyError(f"Distribución desconocida: {key!r}.") from error

    def generator(self, key: str) -> np.random.Generator:
        """Nuevo generador, siempre en el mismo estado inicial para (semilla, distribución)."""
        return np.random.default_rng([self.seed, self.stream_id(key)])
