"""
Archivo: tests/test_menu.py

Descripción:
Pruebas del menú principal (Bloque 1 – Integración): recorre las diez opciones con
entradas simuladas, comprueba la validación de entradas incorrectas, la opción 0 de
los submenús, la salida con Ctrl+D y que las rutas mostradas sean relativas.

Entradas:
- Respuestas simuladas del usuario (se reemplaza la función input).

Salidas:
- Resultado de cada prueba.

Relación con otros módulos:
- Prueba controllers/menu_controller.py y views/terminal_view.py.
"""
import builtins
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")    # sin ventanas durante las pruebas

from controllers.menu_controller import PROJECT_DIR, MenuController, short_path
from controllers.simulation_controller import SimulationController


@pytest.fixture
def sim(tmp_path):
    simulation = SimulationController(graphs_dir=tmp_path)
    simulation.sample_size = 1000            # muestras pequeñas para que las pruebas sean rápidas
    return simulation


def run_menu(sim, monkeypatch, answers):
    """Ejecuta el menú respondiendo con la lista `answers`; Ctrl+D al terminarse."""
    answers = iter(answers)

    def fake_input(prompt=""):
        try:
            return next(answers)
        except StopIteration:
            raise EOFError
    monkeypatch.setattr(builtins, "input", fake_input)
    MenuController(sim).run()


def test_menu_recorre_las_diez_opciones(sim, monkeypatch, capsys):
    run_menu(sim, monkeypatch, [
        "1", "",                     # 1. nueve distribuciones
        "2", "1", "500", "",         # 2. Uniforme con n = 500
        "3", "5", "",                # 3. aceptación-rechazo: todas + control
        "4", "1", "",                # 4. medidas de las muestras actuales
        "4", "2", "",                # 4. experimento de tamaños de muestra
        "5", "",                     # 5. comparación
        "6", "",                     # 6. nueve gráficos
        "7", "9", "",                # 7. gráfico de la Normal
        "8", "",                     # 8. simulación completa
        "9", "1", "2000", "",        # 9. n = 2000
        "9", "2", "123", "",         # 9. semilla = 123
        "10",                        # 10. salir
    ])
    out = capsys.readouterr().out
    for text in ("Muestras generadas", "Registro de aceptación-rechazo", "Verificación numérica de la envolvente", "Medidas experimentales",
                 "Convergencia de las estimaciones", "Comparación de medias", "Simulación completa finalizada"):
        assert text in out
    assert "Programa finalizado" in out
    assert len(list(sim.graphs_dir.glob("*.png"))) == 9
    assert (sim.sample_size, sim.seed) == (2000, 123)


def test_entradas_invalidas_se_rechazan(sim, monkeypatch, capsys):
    # Texto, número fuera de rango y semilla negativa: el menú vuelve a preguntar.
    run_menu(sim, monkeypatch, ["abc", "11", "9", "2", "-5", "7", "", "10"])
    out = capsys.readouterr().out
    assert out.count("[ERROR]") == 3
    assert sim.seed == 7


def test_opcion_cero_vuelve_al_menu(sim, monkeypatch, capsys):
    run_menu(sim, monkeypatch, ["2", "0", "3", "0", "7", "0", "9", "0", "10"])
    assert sim.samples == {}                 # no se generó nada
    assert "Programa finalizado" in capsys.readouterr().out


def test_ctrl_d_termina_el_programa(sim, monkeypatch, capsys):
    run_menu(sim, monkeypatch, [])
    assert "Programa finalizado" in capsys.readouterr().out


def test_rutas_relativas_al_proyecto():
    assert short_path(PROJECT_DIR / "outputs" / "graphs" / "beta.png") == str(Path("outputs/graphs/beta.png"))
