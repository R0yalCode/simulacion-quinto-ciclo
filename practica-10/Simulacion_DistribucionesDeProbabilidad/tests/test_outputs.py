"""Pruebas de las salidas: gráficos, CSV, Excel, informe, persistencia y menú.

Todo se escribe en una carpeta temporal, así las pruebas no modifican outputs/ ni data/results/.
"""
import builtins
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("MPLBACKEND", "Agg")   # sin ventanas durante las pruebas

import pandas as pd
from openpyxl import load_workbook

from config.settings import DISTRIBUTION_ORDER, SimulationSettings
from controllers.graph_controller import GraphController
from controllers.menu_controller import MenuController
from controllers.report_controller import CSV_FILES, EXCEL_FILE, ReportController
from controllers.simulation_controller import SimulationController
from controllers.statistics_controller import StatisticsController

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
N = 2_000


def temporary_settings(folder: Path) -> SimulationSettings:
    settings = SimulationSettings(
        sample_size=N, convergence_sizes=(100, 1_000),
        outputs_dir=folder / "outputs", data_dir=folder / "data" / "results",
    )
    settings.ensure_directories()
    return settings


class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.settings = temporary_settings(Path(cls.tmp.name))
        cls.simulation = SimulationController(cls.settings, persist=True)
        cls.simulation.generate_all()
        cls.statistics = StatisticsController(cls.simulation)
        cls.graphs = GraphController(cls.simulation, cls.statistics)
        cls.reports = ReportController(cls.simulation, cls.statistics, cls.graphs)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def assert_png(self, path: Path):
        self.assertTrue(path.exists(), path)
        self.assertGreater(path.stat().st_size, 10_000, path)
        self.assertEqual(path.read_bytes()[:8], PNG_SIGNATURE, path)

    def test_se_generan_los_nueve_graficos_y_el_panel(self):
        paths = self.graphs.save_all()
        names = {path.name for path in paths}
        expected = {f"{key}.png" for key in DISTRIBUTION_ORDER} | {"panel_distribuciones.png"}
        self.assertEqual(names, expected)
        self.assertIn("johnson_su.png", names)
        for path in paths:
            self.assert_png(path)

    def test_graficos_de_convergencia(self):
        paths = self.graphs.save_convergence()
        self.assertEqual(len(paths), 3)
        for path in paths:
            self.assert_png(path)

    def test_exportacion_csv_y_excel(self):
        paths = self.reports.export_tables()
        for path in paths:
            self.assertTrue(path.exists(), path)
        folder = self.settings.tables_dir
        samples = pd.read_csv(folder / CSV_FILES["muestras"])
        self.assertEqual(samples.shape, (N, 9))
        comparison = pd.read_csv(folder / CSV_FILES["comparacion"])
        self.assertEqual(len(comparison), 9)
        self.assertIn("Media experimental", comparison.columns)
        convergence = pd.read_csv(folder / CSV_FILES["convergencia"])
        self.assertEqual(len(convergence), 9 * 2)

        workbook = load_workbook(folder / EXCEL_FILE, read_only=True)
        for sheet in ("Resumen estadístico", "Resultados experimentales", "Parámetros",
                      "Aceptación-rechazo", "Comparación tamaños de muestra"):
            self.assertIn(sheet, workbook.sheetnames)
        self.assertEqual(workbook["Aceptación-rechazo"].max_row, 1 + 3)     # encabezado + 3 distribuciones
        workbook.close()

    def test_informe_markdown_con_todas_las_secciones(self):
        self.graphs.save_all()
        self.graphs.save_convergence()
        path = self.reports.generate_report()
        text = path.read_text(encoding="utf-8")
        for heading in ("## 1. Introducción", "## 2. Objetivos", "## 3. Modelos matemáticos",
                        "## 4. Parámetros utilizados", "## 5. Metodología", "## 6. Resultados",
                        "## 7. Interpretación", "## 8. Aplicaciones en Computación", "## 9. Conclusiones",
                        "Preguntas de control"):
            self.assertIn(heading, text)
        for image in ("../graphs/beta.png", "../graphs/poisson.png", "../graphs/panel_distribuciones.png"):
            self.assertIn(image, text)
            self.assertTrue((path.parent / image).resolve().exists(), image)

    def test_la_sesion_se_recupera_solo_con_la_misma_semilla(self):
        same = SimulationController(temporary_settings(Path(self.tmp.name)), persist=True)
        self.assertEqual(same.load_previous_session(), 9)
        for key in DISTRIBUTION_ORDER:
            self.assertTrue((same.record(key).samples == self.simulation.record(key).samples).all())
        self.assertIsNotNone(same.record("beta").acceptance_report)

        other_settings = temporary_settings(Path(self.tmp.name))
        other_settings.seed = 7
        other = SimulationController(other_settings, persist=True)
        self.assertEqual(other.load_previous_session(), 0)


class TestMenu(unittest.TestCase):
    def run_menu(self, answers):
        """Ejecuta el menú con respuestas simuladas y devuelve lo que imprimió."""
        with tempfile.TemporaryDirectory() as folder:
            app = MenuController(temporary_settings(Path(folder)), persist=False)
            output = io.StringIO()
            with mock.patch.object(builtins, "input", side_effect=answers), contextlib.redirect_stdout(output):
                app.run()
            return app, output.getvalue()

    def test_opciones_invalidas_no_cierran_el_programa(self):
        _, text = self.run_menu(["abc", "99", "-1", "", "15"])
        self.assertEqual(text.count("Opción no válida"), 4)
        self.assertIn("Programa finalizado", text)

    def test_flujo_generar_comparar_y_reutilizar(self):
        answers = ["1", "",           # generar las nueve y volver
                   "1", "n", "",      # ya existen: no regenerar
                   "5", "",           # comparación sin volver a generar
                   "15"]
        app, text = self.run_menu(answers)
        self.assertIn("Se generaron 18 000 observaciones", text)
        self.assertIn("Ya existen muestras válidas", text)
        self.assertIn("Se conservan las muestras existentes", text)
        self.assertIn("INTERPRETACIÓN AUTOMÁTICA", text)

    def test_cambiar_semilla_invalida_las_muestras(self):
        answers = ["1", "", "14", "2", "123", "", "15"]
        app, text = self.run_menu(answers)
        self.assertEqual(app.settings.seed, 123)
        self.assertEqual(app.simulation.valid_records(), {})
        self.assertIn("Nueva configuración", text)

    def test_preguntas_de_control_y_aplicaciones(self):
        answers = ["13", "11", "", "8", "7", "", "12", "", "15"]
        _, text = self.run_menu(answers)
        self.assertIn("10. ¿Por qué no todas las distribuciones", text)
        self.assertIn("Cantidad de solicitudes", text)          # aplicación de Poisson
        self.assertIn("49/18", text)

    def test_fin_de_entrada_cierra_ordenadamente(self):
        _, text = self.run_menu(EOFError())
        self.assertIn("Programa finalizado", text)


if __name__ == "__main__":
    unittest.main()
