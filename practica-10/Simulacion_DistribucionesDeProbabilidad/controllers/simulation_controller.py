"""
Archivo: controllers/simulation_controller.py

Descripción:
Guarda el estado de la simulación (semilla, tamaño de muestra, muestras generadas y
registros de aceptación-rechazo) y coordina el modelo con la vista de gráficos:
genera muestras, calcula estadísticas, ejecuta el experimento de convergencia y el
caso de control del 50 %, y guarda o muestra los gráficos.

Generación de números aleatorios: cada distribución usa su propio generador
numpy.random.default_rng([semilla, índice]). Así la misma semilla reproduce exactamente
los mismos valores, y generar una distribución sola da el mismo resultado que generarlas todas.

Entradas:
- Semilla, tamaño de muestra y carpeta de gráficos (valores iniciales en config/settings.py).
- Claves de las distribuciones ("uniforme", "beta", ...).

Salidas:
- Muestras (arreglos de NumPy), resúmenes estadísticos (diccionarios), registros de
  aceptación-rechazo y rutas de los gráficos PNG.

Relación con otros módulos:
- Usa models/distributions.py, models/acceptance_rejection.py, models/statistics_model.py
  y views/graph_view.py. Lo usa controllers/menu_controller.py.
"""
import time

import numpy as np

from config.settings import (CONTROL_CASE_PARAMETERS, CONVERGENCE_SIZES, DISTRIBUTION_PARAMETERS,
                             GRAPHS_DIR, MAX_SAMPLE_SIZE, MAX_SEED, MIN_SAMPLE_SIZE, SAMPLE_SIZE, SEED)
from models.acceptance_rejection import acceptance_rejection
from models.distributions import BetaModel, create_models
from models.statistics_model import summarize
from views import graph_view

CONTROL_CASE_NAME = "Control 50 %: Beta(2, 1)"


class SimulationController:
    def __init__(self, seed=SEED, sample_size=SAMPLE_SIZE, graphs_dir=GRAPHS_DIR):
        self.seed = seed
        self.sample_size = sample_size
        self.graphs_dir = graphs_dir
        self.models = create_models(DISTRIBUTION_PARAMETERS)
        self.keys = list(self.models)
        self.samples = {}      # clave → muestras generadas en esta ejecución
        self.reports = {}      # clave → registro de aceptación-rechazo (Beta, Gamma, Poisson)
        self.times = {}        # clave → tiempo de generación en segundos

    def rng(self, index):
        # Generador pseudoaleatorio propio de cada distribución, derivado de la semilla.
        return np.random.default_rng([self.seed, index])

    # ------------------------------------------------------------ generación de muestras
    def generate(self, key, n=None):
        """Genera las muestras de una distribución y las guarda en memoria."""
        start = time.perf_counter()
        samples, report = self.models[key].generate(self.rng(self.keys.index(key)), n or self.sample_size)
        self.times[key] = time.perf_counter() - start
        self.samples[key] = samples
        if report:
            self.reports[key] = report
        return samples

    def generate_all(self):
        for key in self.keys:
            self.generate(key)

    def missing_keys(self):
        """Distribuciones sin muestras válidas para el tamaño de muestra actual."""
        return [k for k in self.keys if k not in self.samples or self.samples[k].size != self.sample_size]

    def ensure_samples(self):
        """Genera solo las muestras que faltan (evita repetir cálculos); devuelve las claves generadas."""
        missing = self.missing_keys()
        for key in missing:
            self.generate(key)
        return missing

    def control_case(self):
        """Aceptación-rechazo del caso de control Beta(2, 1), con M = 2 (eficiencia teórica 50 %)."""
        f, g, sample_g, m, proposal = BetaModel(**CONTROL_CASE_PARAMETERS).envelope()
        _, report = acceptance_rejection(self.rng(len(self.keys)), self.sample_size, f, g, sample_g, m, proposal)
        return report

    # ------------------------------------------------------------ estadísticas
    def summary(self, key):
        return summarize(self.models[key], self.samples[key])

    def convergence(self):
        """Repite cada distribución con n = 100, 1 000, 10 000 y 100 000 (ley de los grandes números)."""
        rows = []
        for index, (key, model) in enumerate(self.models.items()):
            for n in CONVERGENCE_SIZES:
                samples, _ = model.generate(self.rng(index), n)
                rows.append((model.name, n, summarize(model, samples)))
        return rows

    # ------------------------------------------------------------ gráficos
    def save_graph(self, key, show=False):
        """Guarda (y opcionalmente muestra) el gráfico de una distribución; devuelve la ruta."""
        path = self.graphs_dir / f"{key}.png"
        graph_view.plot_distribution(self.models[key], self.samples[key], self.summary(key), path, show)
        return path

    # ------------------------------------------------------------ configuración
    def set_sample_size(self, n):
        if isinstance(n, bool) or not isinstance(n, int) or not MIN_SAMPLE_SIZE <= n <= MAX_SAMPLE_SIZE:
            raise ValueError(f"El tamaño de muestra debe ser un entero entre {MIN_SAMPLE_SIZE} y {MAX_SAMPLE_SIZE}.")
        self.sample_size = n
        self.clear()

    def set_seed(self, seed):
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED:
            raise ValueError(f"La semilla debe ser un entero entre 0 y {MAX_SEED}.")
        self.seed = seed
        self.clear()

    def clear(self):
        """Descarta las muestras: ya no corresponden a la configuración actual."""
        self.samples.clear()
        self.reports.clear()
        self.times.clear()
