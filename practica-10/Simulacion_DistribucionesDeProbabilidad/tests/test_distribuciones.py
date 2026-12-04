"""
Archivo: tests/test_distribuciones.py

Descripción:
Pruebas de las seis distribuciones de transformada inversa y generación directa
(Bloque 2 – Distribuciones): fórmulas teóricas frente a SciPy, tamaño, soporte,
reproducibilidad con la semilla, ajuste a la distribución teórica (prueba de
Kolmogorov-Smirnov) y validación de parámetros.

Entradas:
- Parámetros de config/settings.py y parámetros inválidos construidos en las pruebas.

Salidas:
- Resultado de cada prueba.

Relación con otros módulos:
- Prueba models/distributions.py y config/settings.py.
"""
import numpy as np
import pytest
from scipy import stats

from config.settings import DISTRIBUTION_PARAMETERS
from models.distributions import (ErlangModel, ExponentialModel, JohnsonSUModel, NormalModel, TriangularModel,
                                  UniformModel, create_models)

DIRECT_KEYS = ["uniforme", "erlang", "triangular", "exponencial", "johnson_su", "normal"]
MODELS = create_models(DISTRIBUTION_PARAMETERS)


def rng():
    return np.random.default_rng(2024)


@pytest.mark.parametrize("key", DIRECT_KEYS)
def test_media_y_varianza_teoricas_coinciden_con_scipy(key):
    model = MODELS[key]
    mean, var = model.scipy_dist().stats(moments="mv")
    assert model.mean() == pytest.approx(float(mean))
    assert model.variance() == pytest.approx(float(var))


def test_valores_teoricos_de_la_practica():
    assert (MODELS["uniforme"].mean(), MODELS["uniforme"].variance()) == (5.0, 3.0)
    assert (MODELS["erlang"].mean(), MODELS["erlang"].variance()) == (2.0, 1.0)
    assert MODELS["triangular"].variance() == pytest.approx(49 / 18)     # no 26/9 como indica el enunciado
    assert (MODELS["exponencial"].mean(), MODELS["exponencial"].variance()) == (2.0, 4.0)
    assert MODELS["johnson_su"].mean() == pytest.approx(0.606848, abs=1e-6)
    assert (MODELS["normal"].mean(), MODELS["normal"].variance()) == (50.0, 64.0)


@pytest.mark.parametrize("key", DIRECT_KEYS)
def test_tamano_soporte_y_reproducibilidad(key):
    model = MODELS[key]
    samples, report = model.generate(rng(), 5000)
    assert samples.shape == (5000,) and report is None
    low, high = model.scipy_dist().support()
    assert np.all((samples >= low) & (samples <= high))
    # La misma semilla produce exactamente los mismos valores.
    assert np.array_equal(samples, model.generate(rng(), 5000)[0])


def test_normal_con_n_impar():
    # Box-Muller produce pares de valores; con n impar debe devolver exactamente n.
    assert MODELS["normal"].generate(rng(), 7)[0].size == 7


@pytest.mark.parametrize("key", DIRECT_KEYS)
def test_ajuste_kolmogorov_smirnov(key):
    model = MODELS[key]
    samples, _ = model.generate(rng(), 20_000)
    # Si las muestras siguen la distribución teórica, el p-valor no debe ser extremadamente bajo.
    assert stats.kstest(samples, model.scipy_dist().cdf).pvalue > 0.001


@pytest.mark.parametrize("cls, params", [
    (UniformModel, {"a": 8.0, "b": 2.0}),
    (ExponentialModel, {"lam": 0.0}),
    (TriangularModel, {"a": 1.0, "c": 10.0, "b": 9.0}),
    (ErlangModel, {"k": 2.5, "lam": 1.0}),
    (ErlangModel, {"k": 0, "lam": 1.0}),
    (NormalModel, {"mu": 0.0, "sigma": -1.0}),
    (JohnsonSUModel, {"a": 0.0, "b": 0.0, "loc": 0.0, "scale": 1.0}),
    (NormalModel, {"mu": float("nan"), "sigma": 1.0}),
    (NormalModel, {"mu": "50", "sigma": 1.0}),
    (UniformModel, {"a": 2.0}),
])
def test_parametros_invalidos_lanzan_error(cls, params):
    with pytest.raises(ValueError):
        cls(**params)


def test_faltan_parametros_de_una_distribucion():
    params = dict(DISTRIBUTION_PARAMETERS)
    del params["normal"]
    with pytest.raises(ValueError, match="normal"):
        create_models(params)
