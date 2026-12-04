"""
Archivo: tests/test_graficos.py

Descripción:
Pruebas de la visualización (Bloque 5 – Gráficos): se generan los nueve PNG, el
histograma está normalizado (área ≈ 1), la Poisson se dibuja con barras discretas,
las medias quedan dentro del gráfico, título y leyenda son correctos y no se abren
ventanas sin entorno gráfico.

Entradas:
- Muestras generadas por controllers/simulation_controller.py (semilla 42).

Salidas:
- Resultado de cada prueba; los PNG se escriben en una carpeta temporal.

Relación con otros módulos:
- Prueba views/graph_view.py.
"""
import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")    # sin ventanas durante las pruebas
import matplotlib.pyplot as plt

from controllers.simulation_controller import SimulationController
from views import graph_view

KEYS = ["uniforme", "beta", "erlang", "triangular", "exponencial", "gamma", "poisson", "johnson_su", "normal"]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    simulation = SimulationController(graphs_dir=tmp_path_factory.mktemp("graficos"))
    simulation.generate_all()
    return simulation


def figure(sim, key):
    return graph_view.build_figure(sim.models[key], sim.samples[key], sim.summary(key))


def test_se_guardan_los_nueve_graficos(sim):
    paths = [sim.save_graph(key) for key in KEYS]
    assert sorted(p.name for p in sim.graphs_dir.glob("*.png")) == sorted(f"{k}.png" for k in KEYS)
    for path in paths:
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and path.stat().st_size > 20_000
    assert plt.get_fignums() == []                        # las figuras se cierran tras guardarse


@pytest.mark.parametrize("key", [k for k in KEYS if k != "poisson"])
def test_histograma_normalizado_y_curva_teorica(sim, key):
    fig, ax = figure(sim, key)
    area = sum(bar.get_height() * bar.get_width() for bar in ax.patches)
    assert area == pytest.approx(1.0, abs=1e-6)          # density=True con las n muestras
    curve = next(line for line in ax.lines if line.get_label() == "Densidad teórica f(x)")
    x, y = curve.get_data()
    assert np.allclose(y, sim.models[key].density(x))
    plt.close(fig)


def test_poisson_barras_discretas(sim):
    fig, ax = figure(sim, "poisson")
    heights = [bar.get_height() for bar in ax.patches]
    assert len(heights) == int(sim.samples["poisson"].max()) + 1     # una barra por cada k
    assert sum(heights) == pytest.approx(1.0)                         # frecuencias relativas
    assert ax.get_xlabel() == "k (número de eventos)"
    plt.close(fig)


@pytest.mark.parametrize("key", KEYS)
def test_medias_dentro_del_grafico_y_textos(sim, key):
    fig, ax = figure(sim, key)
    s, (left, right) = sim.summary(key), ax.get_xlim()
    assert left <= s["mean"] <= right and left <= s["mean_theo"] <= right
    assert sim.models[key].name in ax.get_title()
    labels = [t.get_text() for t in ax.get_legend().get_texts()]
    assert f"Media experimental = {s['mean']:.6f}" in labels
    assert f"Media teórica = {s['mean_theo']:.6f}" in labels
    plt.close(fig)


def test_visualizar_sin_entorno_grafico_no_bloquea(sim):
    assert not graph_view.can_show()                      # backend Agg
    path = sim.save_graph("normal", show=True)            # no debe abrir ventana ni bloquear
    assert path.exists()
