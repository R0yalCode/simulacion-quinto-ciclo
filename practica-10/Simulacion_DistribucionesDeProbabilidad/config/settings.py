"""
Archivo: config/settings.py

Descripción:
Reúne la configuración inicial de la práctica: semilla, tamaño de muestra, límites
permitidos, tamaños del experimento de convergencia, parámetros de las nueve
distribuciones y carpeta donde se guardan los gráficos.

Entradas:
- Ninguna: son constantes. Para cambiar un parámetro de una distribución se edita
  DISTRIBUTION_PARAMETERS; la semilla y n también se cambian desde la opción 9 del menú.

Salidas:
- Constantes que leen los demás módulos.

Relación con otros módulos:
- Lo usan controllers/simulation_controller.py y controllers/menu_controller.py.
"""
from pathlib import Path

SEED = 42                          # semilla fija para reproducir los experimentos
SAMPLE_SIZE = 10_000               # muestras por distribución (9 × 10 000 = 90 000)
MIN_SAMPLE_SIZE = 10
MAX_SAMPLE_SIZE = 1_000_000
MAX_SEED = 2**32 - 1
CONVERGENCE_SIZES = (100, 1_000, 10_000, 100_000)   # experimento de tamaños de muestra

# Parámetros de las nueve distribuciones (la clave es también el nombre del gráfico).
DISTRIBUTION_PARAMETERS = {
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

# Caso de control de la guía (eficiencia teórica del 50 %): Beta(2, 1), f(x) = 2x en [0, 1].
# Con propuesta U(0, 1), M = máx f = 2 y la eficiencia teórica es 1/M = 50 %.
CONTROL_CASE_PARAMETERS = {"alpha": 2.0, "beta": 1.0}
GUIDE_EFFICIENCY = 50.0

GRAPHS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "graphs"
