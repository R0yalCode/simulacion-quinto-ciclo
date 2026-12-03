"""Pruebas de las medidas estadísticas y de la comparación teórico-experimental.

Criterio de tolerancia: no se exige igualdad exacta. Se acepta que
    |x̄ − E[X]|   ≤ 4·EE(x̄),   EE(x̄)  = σ/√n
    |s² − Var(X)| ≤ 5·EE(s²),  EE(s²) = σ²·√(γ2/n + 2/(n − 1))
Con n = 10 000, x̄ y s² son aproximadamente normales; superar 4 errores estándar por azar tiene
probabilidad ≈ 6·10⁻⁵. Para s² se deja un margen mayor (5 EE) porque en distribuciones de colas
pesadas (Johnson SU, γ2 ≈ 16.9) su distribución converge más despacio a la normal.
"""
import math
import unittest

import numpy as np

from config.settings import DISTRIBUTION_PARAMETERS, SEED, SimulationSettings
from controllers.simulation_controller import SimulationController
from controllers.statistics_controller import StatisticsController
from models import NormalModel, create_models
from models.statistics_model import StatisticsCalculator
from services.comparison_service import (
    COMPARISON_COLUMNS,
    NOT_APPLICABLE,
    UNDEFINED_PERCENT,
    ComparisonService,
)
from services.random_service import RandomService

N = 10_000


class TestFormulas(unittest.TestCase):
    data = [2, 4, 4, 4, 5, 5, 7, 9]

    def test_media_experimental(self):
        self.assertEqual(StatisticsCalculator.sample_mean(self.data), 5.0)

    def test_varianza_muestral_insesgada_usa_n_menos_1(self):
        # Σ(xi − x̄)² = 32  →  s² = 32/7 (con n − 1); la poblacional sería 32/8 = 4.
        self.assertAlmostEqual(StatisticsCalculator.sample_variance(self.data), 32 / 7, places=12)
        self.assertAlmostEqual(StatisticsCalculator.sample_std(self.data), math.sqrt(32 / 7), places=12)

    def test_se_necesitan_dos_observaciones(self):
        with self.assertRaises(ValueError):
            StatisticsCalculator.sample_variance([3.0])

    def test_errores_absoluto_y_porcentual(self):
        self.assertAlmostEqual(StatisticsCalculator.absolute_error(5.1, 5.0), 0.1, places=12)
        self.assertAlmostEqual(StatisticsCalculator.percentage_error(5.1, 5.0), 2.0, places=10)
        self.assertAlmostEqual(StatisticsCalculator.absolute_error(-0.2, 0.0), 0.2, places=12)

    def test_error_porcentual_con_valor_teorico_cero_no_divide(self):
        self.assertIsNone(StatisticsCalculator.percentage_error(0.03, 0.0))

    def test_errores_estandar(self):
        self.assertAlmostEqual(StatisticsCalculator.standard_error_mean(8.0, 100), 0.8)
        # Normal: γ2 = 0  →  EE(s²) = σ²·√(2/(n − 1))
        self.assertAlmostEqual(
            StatisticsCalculator.standard_error_variance(64.0, 0.0, 101), 64.0 * math.sqrt(2 / 100), places=12
        )


class TestExperimentalVsTheoretical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        models = create_models(DISTRIBUTION_PARAMETERS)
        service = RandomService(SEED)
        cls.summaries = {
            key: StatisticsCalculator.summarize(model, model.generate(service.generator(key), N).samples)
            for key, model in models.items()
        }

    def test_medias_se_aproximan_a_las_teoricas(self):
        for key, summary in self.summaries.items():
            with self.subTest(distribucion=key, z=summary.z_mean):
                self.assertLessEqual(abs(summary.z_mean), 4.0)

    def test_varianzas_se_aproximan_a_las_teoricas(self):
        for key, summary in self.summaries.items():
            with self.subTest(distribucion=key, z=summary.z_var):
                self.assertLessEqual(abs(summary.z_var), 5.0)

    def test_desviacion_es_raiz_de_la_varianza(self):
        for key, summary in self.summaries.items():
            with self.subTest(distribucion=key):
                self.assertAlmostEqual(summary.std_exp, math.sqrt(summary.var_exp), places=12)
                self.assertAlmostEqual(summary.std_theo, math.sqrt(summary.var_theo), places=12)

    def test_no_hay_coincidencia_exacta(self):
        # Con datos aleatorios es prácticamente imposible obtener exactamente el valor teórico.
        for key, summary in self.summaries.items():
            with self.subTest(distribucion=key):
                self.assertNotEqual(summary.mean_exp, summary.mean_theo)


class TestComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings = SimulationSettings()
        cls.simulation = SimulationController(settings, persist=False)
        cls.simulation.generate_all()
        cls.statistics = StatisticsController(cls.simulation)
        cls.table = cls.statistics.comparison_table()

    def test_tabla_tiene_nueve_filas_y_las_columnas_pedidas(self):
        self.assertEqual(len(self.table), 9)
        self.assertEqual(list(self.table.columns), COMPARISON_COLUMNS)

    def test_tasa_de_aceptacion_solo_cuando_corresponde(self):
        rows = self.table.set_index("Distribución")
        for name in ("Uniforme", "Erlang", "Triangular", "Exponencial", "Johnson SU", "Normal"):
            self.assertEqual(rows.loc[name, "Tasa de aceptación (%)"], NOT_APPLICABLE)
            self.assertEqual(rows.loc[name, "Eficiencia teórica 1/M (%)"], NOT_APPLICABLE)
        for name in ("Beta", "Gamma", "Poisson"):
            self.assertIsInstance(rows.loc[name, "Tasa de aceptación (%)"], float)

    def test_valores_con_seis_decimales(self):
        value = self.table.loc[0, "Media experimental"]
        self.assertEqual(value, round(value, 6))

    def test_error_porcentual_con_media_teorica_cero(self):
        model = NormalModel(mu=0, sigma=1)
        samples = model.generate(np.random.default_rng(SEED), 1_000).samples
        summary = StatisticsCalculator.summarize(model, samples)
        table = ComparisonService.comparison_table({"normal": model}, [summary], {})
        self.assertEqual(table.loc[0, "Error % media"], UNDEFINED_PERCENT)

    def test_interpretacion_no_afirma_coincidencia_exacta(self):
        text = " ".join(self.statistics.interpretation()).lower()
        self.assertIn("mayor diferencia relativa", text)
        self.assertNotIn("coinciden exactamente", text)
        self.assertIn("ningún valor experimental tiene por qué coincidir exactamente", text)


class TestSampleSizes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.simulation = SimulationController(SimulationSettings(), persist=False)
        cls.statistics = StatisticsController(cls.simulation)
        cls.table = cls.statistics.convergence_table()

    def test_incluye_los_cuatro_tamanos_para_las_nueve(self):
        self.assertEqual(sorted(self.table["n"].unique()), [100, 1_000, 10_000, 100_000])
        self.assertEqual(len(self.table), 36)

    def test_fila_10000_coincide_con_la_muestra_principal(self):
        record = self.simulation.generate("normal", 10_000)
        row = self.table[(self.table["Clave"] == "normal") & (self.table["n"] == 10_000)].iloc[0]
        self.assertAlmostEqual(row["Media experimental"], round(float(np.mean(record.samples)), 6), places=6)

    def test_el_error_promedio_disminuye_con_n(self):
        per_n = self.table.groupby("n")["Error % media"].mean()
        self.assertLess(per_n[100_000], per_n[100])
        per_n = self.table.groupby("n")["Error % varianza"].mean()
        self.assertLess(per_n[100_000], per_n[100])

    def test_resultados_reutilizados_si_no_cambia_la_configuracion(self):
        self.assertIs(self.statistics.convergence_table(), self.table)


if __name__ == "__main__":
    unittest.main()
