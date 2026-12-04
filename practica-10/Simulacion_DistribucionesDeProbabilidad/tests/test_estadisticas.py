"""
Archivo: tests/test_estadisticas.py

Descripción:
Pruebas del análisis estadístico y del estado de la simulación (Bloque 4 – Estadísticas):
fórmulas de media, varianza (n − 1) y desviación, errores porcentuales y estándar,
comparación teórica vs experimental, experimento de convergencia, reutilización de
muestras y validación de la configuración (semilla y tamaño de muestra).

Entradas:
- Muestras pequeñas calculadas a mano y las simulaciones de controllers/simulation_controller.py.

Salidas:
- Resultado de cada prueba.

Relación con otros módulos:
- Prueba models/statistics_model.py y controllers/simulation_controller.py.
"""
import math

import numpy as np
import pytest

from controllers.simulation_controller import SimulationController
from models.distributions import NormalModel
from models.statistics_model import average_errors, percent_error, summarize


@pytest.fixture
def sim(tmp_path):
    return SimulationController(graphs_dir=tmp_path)


def test_formulas_calculadas_a_mano():
    s = summarize(NormalModel(mu=3.0, sigma=2.0), [1.0, 2.0, 4.0, 7.0])
    assert s["mean"] == pytest.approx(3.5)                 # (1 + 2 + 4 + 7)/4
    assert s["var"] == pytest.approx(7.0)                  # (6.25 + 2.25 + 0.25 + 12.25)/3
    assert s["std"] == pytest.approx(math.sqrt(7.0))
    assert (s["min"], s["max"], s["n"]) == (1.0, 7.0, 4)
    assert s["abs_err_mean"] == pytest.approx(0.5)
    assert s["pct_err_mean"] == pytest.approx(0.5 / 3.0 * 100)
    assert s["abs_err_var"] == pytest.approx(3.0)


def test_errores_estandar_y_z_en_la_normal():
    s = summarize(NormalModel(mu=3.0, sigma=2.0), [1.0, 2.0, 4.0, 7.0])
    # Normal: curtosis en exceso 0, EE(x̄) = σ/√n y EE(s²) = σ²·√(2/(n − 1)).
    assert s["z_mean"] == pytest.approx(0.5 / (2.0 / math.sqrt(4)))
    assert s["z_var"] == pytest.approx(3.0 / (4.0 * math.sqrt(2 / 3)))


def test_error_porcentual_con_valor_teorico_cero():
    assert percent_error(0.1, 0.0) is None
    assert summarize(NormalModel(mu=0.0, sigma=1.0), [-1.0, 0.5, 1.0])["pct_err_mean"] is None


@pytest.mark.parametrize("samples", [[1.0], [], [1.0, float("nan")], [[1.0, 2.0], [3.0, 4.0]]])
def test_muestras_invalidas_se_rechazan(samples):
    with pytest.raises(ValueError):
        summarize(NormalModel(mu=0.0, sigma=1.0), samples)


def test_comparacion_teorica_vs_experimental_semilla_42(sim):
    sim.generate_all()
    for key in sim.keys:
        s = sim.summary(key)
        # Las diferencias deben ser compatibles con el azar (a menos de 4 errores estándar).
        assert abs(s["z_mean"]) < 4 and abs(s["z_var"]) < 4
    assert sim.summary("normal")["mean"] == pytest.approx(50.071436, abs=1e-6)   # tabla del README


def test_convergencia_el_error_disminuye(sim):
    results = sim.convergence()
    assert len(results) == 9 * 4
    averages = average_errors(results)
    assert averages[100_000][0] < averages[100][0]       # error % medio de la media
    assert averages[100_000][1] < averages[100][1]       # error % medio de la varianza
    # El caso n = 10 000 coincide con la muestra principal (mismo flujo aleatorio).
    sim.generate("normal")
    row = next(s for name, n, s in results if name == "Normal" and n == 10_000)
    assert row["mean"] == sim.summary("normal")["mean"]


def test_reutiliza_muestras_validas(sim):
    sim.generate_all()
    before = dict(sim.samples)
    assert sim.ensure_samples() == []                     # no regenera nada
    assert all(sim.samples[k] is before[k] for k in sim.keys)
    sim.generate("beta", 500)                             # n distinto al configurado
    assert sim.missing_keys() == ["beta"]


def test_misma_semilla_mismos_resultados(sim, tmp_path):
    one = SimulationController(graphs_dir=tmp_path)
    one.generate("gamma")                                 # una sola distribución
    sim.generate_all()                                    # las nueve
    assert np.array_equal(one.samples["gamma"], sim.samples["gamma"])
    one.set_seed(7)
    assert not np.array_equal(one.generate("gamma"), sim.samples["gamma"])


@pytest.mark.parametrize("value", [5, 2_000_000, 100.5, True, "100"])
def test_tamano_de_muestra_invalido(sim, value):
    with pytest.raises(ValueError):
        sim.set_sample_size(value)


@pytest.mark.parametrize("value", [-1, 2**32, 4.2, False])
def test_semilla_invalida(sim, value):
    with pytest.raises(ValueError):
        sim.set_seed(value)


def test_cambiar_configuracion_descarta_muestras(sim):
    sim.generate("uniforme")
    sim.set_sample_size(2000)
    assert sim.samples == {} and sim.reports == {}
    sim.generate("beta")
    sim.set_seed(99)
    assert sim.samples == {} and (sim.seed, sim.sample_size) == (99, 2000)
