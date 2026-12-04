"""
Archivo: models/statistics_model.py

Descripción:
Calcula las medidas estadísticas experimentales de una muestra y las compara con los
valores teóricos de su distribución.

    Media:                x̄  = Σxᵢ / n
    Varianza insesgada:   s² = Σ(xᵢ − x̄)² / (n − 1)
    Desviación estándar:  s  = √s²

Para saber si una diferencia es grande se usa el error estándar (EE) del estimador:
    EE(x̄)  = σ/√n
    EE(s²) = σ²·√(γ2/n + 2/(n − 1))      (γ2 = curtosis en exceso de la distribución)
y z = (experimental − teórico)/EE. Si |z| ≤ 2 la diferencia se explica por el azar.

Entradas:
- Un modelo de models/distributions.py y su arreglo de muestras.

Salidas:
- Un diccionario con media, varianza, desviación, mínimo, máximo, valores teóricos,
  errores absolutos y porcentuales, errores estándar y valores z.
- average_errors: error porcentual medio de la media y de la varianza para cada n
  del experimento de convergencia.

Relación con otros módulos:
- Lo usa controllers/simulation_controller.py; views/graph_view.py dibuja sus medias.
"""
import math

import numpy as np


def percent_error(experimental, theoretical):
    """|exp − teo|/|teo|·100; None si el valor teórico es 0."""
    if abs(theoretical) < 1e-12:
        return None
    return abs(experimental - theoretical) / abs(theoretical) * 100


def summarize(model, samples):
    x = np.asarray(samples, dtype=float)
    n = x.size
    # La varianza muestral divide entre n − 1: se necesitan al menos 2 valores finitos.
    if x.ndim != 1 or n < 2:
        raise ValueError("Se necesitan al menos 2 observaciones para calcular la varianza muestral.")
    if not np.all(np.isfinite(x)):
        raise ValueError(f"{model.name}: la muestra contiene valores no finitos.")

    # Calcula el promedio de los valores generados: x̄ = Σxᵢ / n.
    mean = float(np.sum(x) / n)
    # Varianza muestral insesgada (divide entre n − 1, ddof = 1).
    var = float(np.var(x, ddof=1))
    std = math.sqrt(var)

    # Valores teóricos de la distribución (fórmulas del modelo).
    mean_theo, var_theo = model.mean(), model.variance()
    std_theo = math.sqrt(var_theo)

    # Errores estándar: miden cuánto se espera que varíe el estimador solo por azar.
    kurtosis = float(model.scipy_dist().stats(moments="k"))
    se_mean = std_theo / math.sqrt(n)
    se_var = var_theo * math.sqrt(kurtosis / n + 2 / (n - 1))

    return {
        "n": n, "min": float(x.min()), "max": float(x.max()),
        "mean": mean, "var": var, "std": std,
        "mean_theo": mean_theo, "var_theo": var_theo, "std_theo": std_theo,
        "abs_err_mean": abs(mean - mean_theo), "abs_err_var": abs(var - var_theo),
        "pct_err_mean": percent_error(mean, mean_theo), "pct_err_var": percent_error(var, var_theo),
        # z = diferencia expresada en errores estándar.
        "z_mean": (mean - mean_theo) / se_mean, "z_var": (var - var_theo) / se_var,
    }


def average_errors(rows):
    """Error % medio de la media y de la varianza por cada n; rows = [(nombre, n, resumen), ...]."""
    result = {}
    for n in sorted({n for _, n, _ in rows}):
        group = [s for _, size, s in rows if size == n and s["pct_err_mean"] is not None]
        result[n] = (sum(s["pct_err_mean"] for s in group) / len(group),
                     sum(s["pct_err_var"] for s in group) / len(group))
    return result
