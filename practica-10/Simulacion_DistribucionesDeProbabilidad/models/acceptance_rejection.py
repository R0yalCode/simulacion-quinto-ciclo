"""
Archivo: models/acceptance_rejection.py

Descripción:
Implementa el algoritmo genérico de aceptación-rechazo. Sirve para generar valores
de una densidad f difícil de invertir usando una propuesta g fácil de generar y una
constante M que cumple f(x) ≤ M·g(x) en todo el soporte:

    1. Generar un candidato Y ~ g.
    2. Generar U ~ U(0, 1).
    3. Si U ≤ f(Y)/(M·g(Y)) se acepta Y; si no, se rechaza.
    4. Repetir hasta reunir n valores aceptados.

Cada candidato se acepta con probabilidad 1/M (eficiencia teórica).
Por rapidez, los candidatos se procesan por lotes con NumPy, pero se cuentan en el mismo
orden que el algoritmo uno a uno: al llegar a la n-ésima aceptación se descartan los
candidatos sobrantes del lote y no se cuentan.

Entradas:
- rng: generador pseudoaleatorio de NumPy; n: cantidad de valores a aceptar.
- f, g: funciones de densidad objetivo y propuesta; sample_g: generador de candidatos.
- M: constante de la envolvente; proposal: nombre de la propuesta (para mostrarlo).

Salidas:
- Arreglo con los n valores aceptados.
- Diccionario con el registro: M, candidatos, aceptados, rechazados, tasa y eficiencia.
- verify_envelope: el máximo de f(x)/(M·g(x)) sobre una malla de puntos (debe ser ≤ 1).

Relación con otros módulos:
- Lo usan BetaModel, GammaModel y PoissonModel (models/distributions.py) y el caso
  de control Beta(2, 1) de controllers/simulation_controller.py.
"""
import numpy as np


def verify_envelope(f, g, m, grid):
    """Comprueba numéricamente que f(x) ≤ M·g(x) en todos los puntos de la malla.

    Devuelve el máximo de f(x)/(M·g(x)); lanza ValueError si supera 1 (M no es válida).
    """
    ratio = f(grid) / (m * g(grid))
    worst = float(np.max(ratio))
    if worst > 1 + 1e-9:
        raise ValueError(f"M = {m} no es una envolvente válida: f(x)/(M·g(x)) llega a {worst:.6f} > 1.")
    return worst


def acceptance_rejection(rng, n, f, g, sample_g, m, proposal):
    # f y g integran 1, así que M debe ser finita y M ≥ 1 para poder cumplir f ≤ M·g.
    if not np.isfinite(m) or m < 1 - 1e-9:
        raise ValueError(f"M = {m} no es válida: debe ser finita y M ≥ 1.")
    accepted_parts = []
    accepted = candidates = 0

    while accepted < n:
        remaining = n - accepted
        # En promedio se necesitan M candidatos por aceptación; se pide un 10 % extra.
        batch = max(256, int(np.ceil(remaining * m * 1.10)))

        # Paso 1: genera los candidatos Y ~ g.
        y = sample_g(rng, batch)
        # Paso 2: genera un segundo número aleatorio U ~ U(0, 1) por cada candidato.
        u = rng.random(batch)
        # Criterio de aceptación: f(Y)/(M·g(Y)); nunca debe superar 1 si M es válida.
        ratio = f(y) / (m * g(y))
        if np.any(ratio > 1 + 1e-9):
            raise ValueError(f"M = {m} no es una envolvente válida: f(x)/(M·g(x)) > 1.")

        # Paso 3: se aceptan los candidatos con U ≤ f(Y)/(M·g(Y)).
        accepted_idx = np.flatnonzero(u <= ratio)
        if accepted_idx.size >= remaining:
            # La n-ésima aceptación ocurre en este lote: solo se cuentan los candidatos
            # examinados hasta ella, igual que en el algoritmo secuencial.
            candidates += int(accepted_idx[remaining - 1]) + 1
            accepted_parts.append(y[accepted_idx[:remaining]])
            accepted = n
        else:
            candidates += batch
            accepted_parts.append(y[accepted_idx])
            accepted += accepted_idx.size

    report = {
        "proposal": proposal,
        "M": m,
        "candidates": candidates,
        "accepted": n,
        "rejected": candidates - n,
        # Porcentaje de candidatos aceptados (tasa experimental).
        "rate": 100 * n / candidates,
        # Eficiencia teórica: probabilidad de aceptar un candidato = 1/M.
        "efficiency": 100 / m,
    }
    return np.concatenate(accepted_parts), report
