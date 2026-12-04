"""
Archivo: tests/test_aceptacion_rechazo.py

Descripción:
Pruebas del algoritmo de aceptación-rechazo y de sus tres distribuciones
(Bloque 3 – Aceptación-rechazo): constantes M analíticas, verificación de la
envolvente, contadores, tasa experimental frente a 1/M, caso de control del 50 %,
ajuste de las muestras aceptadas, detección de una M inválida y validación de parámetros.

Entradas:
- Parámetros de config/settings.py y casos construidos en las pruebas.

Salidas:
- Resultado de cada prueba.

Relación con otros módulos:
- Prueba models/acceptance_rejection.py y BetaModel, GammaModel y PoissonModel
  de models/distributions.py.
"""
import numpy as np
import pytest
from scipy import stats

from config.settings import CONTROL_CASE_PARAMETERS, DISTRIBUTION_PARAMETERS
from models.acceptance_rejection import acceptance_rejection, verify_envelope
from models.distributions import BetaModel, GammaModel, PoissonModel, create_models

AR_KEYS = ["beta", "gamma", "poisson"]
MODELS = create_models(DISTRIBUTION_PARAMETERS)
EXPECTED_M = {"beta": 2.4576, "gamma": 1.0843785977, "poisson": 2.3848488136}


def rng():
    return np.random.default_rng(2024)


@pytest.mark.parametrize("key", AR_KEYS)
def test_constante_m_analitica(key):
    _, _, _, m, _ = MODELS[key].envelope()
    assert m == pytest.approx(EXPECTED_M[key], rel=1e-9)


@pytest.mark.parametrize("key", AR_KEYS)
def test_envolvente_valida_en_todo_el_soporte(key):
    f, g, _, m, _ = MODELS[key].envelope()
    # El máximo de f/(M·g) es 1: M es la menor constante válida (envolvente ajustada).
    assert verify_envelope(f, g, m, MODELS[key].grid()) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize("key", AR_KEYS)
def test_contadores_tasa_y_soporte(key):
    model = MODELS[key]
    samples, r = model.generate(rng(), 20_000)
    assert samples.size == r["accepted"] == 20_000
    assert r["accepted"] + r["rejected"] == r["candidates"]
    assert r["rate"] == pytest.approx(100 * r["accepted"] / r["candidates"])
    assert r["efficiency"] == pytest.approx(100 / r["M"])
    assert r["rate"] == pytest.approx(r["efficiency"], abs=1.5)   # tasa experimental ≈ 1/M
    low, high = model.scipy_dist().support()
    assert np.all((samples >= low) & (samples <= high))
    assert np.array_equal(samples, model.generate(rng(), 20_000)[0])   # reproducible


@pytest.mark.parametrize("key", ["beta", "gamma"])
def test_muestras_aceptadas_siguen_la_distribucion(key):
    samples, _ = MODELS[key].generate(rng(), 20_000)
    assert stats.kstest(samples, MODELS[key].scipy_dist().cdf).pvalue > 0.001


def test_poisson_frecuencias_frente_a_la_masa_teorica():
    samples, _ = MODELS["poisson"].generate(rng(), 20_000)
    assert np.all(samples == np.floor(samples))
    observed = np.bincount(samples.astype(int), minlength=13)[:13]
    expected = 20_000 * MODELS["poisson"].density(np.arange(13))
    # Prueba chi-cuadrado sobre k = 0..12 (frecuencias esperadas suficientemente grandes).
    chi2 = np.sum((observed - expected) ** 2 / expected)
    assert chi2 < stats.chi2.ppf(0.999, df=12)


def test_caso_de_control_con_eficiencia_del_50():
    model = BetaModel(**CONTROL_CASE_PARAMETERS)
    f, g, sample_g, m, proposal = model.envelope()
    assert m == pytest.approx(2.0)
    _, r = acceptance_rejection(rng(), 20_000, f, g, sample_g, m, proposal)
    assert r["efficiency"] == pytest.approx(50.0)
    assert r["rate"] == pytest.approx(50.0, abs=1.5)


def test_m_demasiado_pequena_se_detecta():
    f, g, sample_g, _, proposal = MODELS["beta"].envelope()
    with pytest.raises(ValueError):
        acceptance_rejection(rng(), 1000, f, g, sample_g, 1.5, proposal)      # f/(M·g) > 1
    with pytest.raises(ValueError):
        acceptance_rejection(rng(), 1000, f, g, sample_g, 0.5, proposal)      # M < 1
    with pytest.raises(ValueError):
        verify_envelope(f, g, 1.5, MODELS["beta"].grid())


@pytest.mark.parametrize("cls, params", [
    (BetaModel, {"alpha": 0.5, "beta": 2.0}),
    (BetaModel, {"alpha": 2.0, "beta": 0.9}),
    (GammaModel, {"alpha": 0.5, "theta": 1.0}),
    (GammaModel, {"alpha": 2.0, "theta": 0.0}),
    (PoissonModel, {"lam": -1.0}),
])
def test_parametros_sin_envolvente_valida_se_rechazan(cls, params):
    with pytest.raises(ValueError):
        cls(**params)


def test_gamma_con_forma_entera_usa_m_igual_a_1():
    _, _, _, m, _ = GammaModel(alpha=3.0, theta=1.2).envelope()
    assert m == 1.0
