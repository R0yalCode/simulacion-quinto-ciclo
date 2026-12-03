"""Pruebas de las nueve distribuciones: tamaño, soporte, reproducibilidad, parámetros y ajuste.

Criterio estadístico: con la semilla fija las pruebas son deterministas. El ajuste de la forma se
comprueba con Kolmogorov-Smirnov (continuas) y Chi-cuadrado (Poisson) con α = 0.001: un generador
correcto solo fallaría por azar con probabilidad 0.1 %, mientras que un error de implementación
(por ejemplo, parámetros en otro orden) da p-valores prácticamente nulos con n = 10 000.
"""
import math
import unittest

import numpy as np
from scipy import stats

from config.settings import DISTRIBUTION_ORDER, DISTRIBUTION_PARAMETERS, SEED
from models import (
    BetaModel,
    DistributionParameterError,
    ErlangModel,
    ExponentialModel,
    GammaModel,
    GenerationMethod,
    JohnsonSUModel,
    NormalModel,
    PoissonModel,
    SampleValidationError,
    TriangularModel,
    UniformModel,
    create_models,
)
from services.random_service import RandomService

N = 10_000
ALPHA = 1e-3


def generate_all(seed: int = SEED, n: int = N) -> dict[str, np.ndarray]:
    models = create_models(DISTRIBUTION_PARAMETERS)
    service = RandomService(seed)
    return {key: model.generate(service.generator(key), n).samples for key, model in models.items()}


class TestSizeAndSupport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = create_models(DISTRIBUTION_PARAMETERS)
        cls.samples = generate_all()

    def test_son_exactamente_nueve_distribuciones(self):
        self.assertEqual(list(self.models), list(DISTRIBUTION_ORDER))
        self.assertEqual(len(self.models), 9)

    def test_genera_exactamente_la_cantidad_solicitada(self):
        service = RandomService(SEED)
        for key, model in self.models.items():
            for n in (1, 2, 17, 1_000, N):
                with self.subTest(distribucion=key, n=n):
                    self.assertEqual(model.generate(service.generator(key), n).samples.size, n)

    def test_total_de_observaciones_es_90000(self):
        self.assertEqual(sum(values.size for values in self.samples.values()), 90_000)

    def test_muestras_dentro_del_soporte(self):
        expected = {
            "uniforme": (2.0, 8.0), "beta": (0.0, 1.0), "triangular": (1.0, 9.0),
            "erlang": (0.0, np.inf), "exponencial": (0.0, np.inf), "gamma": (0.0, np.inf),
            "poisson": (0.0, np.inf), "johnson_su": (-np.inf, np.inf), "normal": (-np.inf, np.inf),
        }
        for key, (low, high) in expected.items():
            with self.subTest(distribucion=key):
                values = self.samples[key]
                self.assertTrue(np.all(np.isfinite(values)))
                self.assertGreaterEqual(values.min(), low)
                self.assertLessEqual(values.max(), high)

    def test_poisson_genera_enteros_no_negativos(self):
        values = self.samples["poisson"]
        self.assertTrue(np.issubdtype(values.dtype, np.integer))
        self.assertGreaterEqual(values.min(), 0)

    def test_validacion_detecta_valores_fuera_del_soporte(self):
        model = self.models["beta"]
        with self.assertRaises(SampleValidationError):
            model.validate_samples(np.array([0.2, 1.5]), 2)
        with self.assertRaises(SampleValidationError):
            self.models["poisson"].validate_samples(np.array([1.0, 2.5]), 2)
        with self.assertRaises(SampleValidationError):
            model.validate_samples(np.array([0.2, 0.3]), 3)


class TestReproducibility(unittest.TestCase):
    def test_misma_semilla_mismos_resultados(self):
        first, second = generate_all(seed=42, n=2_000), generate_all(seed=42, n=2_000)
        for key in first:
            with self.subTest(distribucion=key):
                np.testing.assert_array_equal(first[key], second[key])

    def test_otra_semilla_otros_resultados(self):
        first, second = generate_all(seed=42, n=2_000), generate_all(seed=7, n=2_000)
        for key in first:
            with self.subTest(distribucion=key):
                self.assertFalse(np.array_equal(first[key], second[key]))

    def test_el_orden_de_generacion_no_cambia_los_resultados(self):
        models = create_models(DISTRIBUTION_PARAMETERS)
        service = RandomService(SEED)
        alone = models["gamma"].generate(service.generator("gamma"), 1_000).samples
        for key in reversed(DISTRIBUTION_ORDER):     # otra distribución antes no debe afectar
            models[key].generate(service.generator(key), 1_000)
        again = models["gamma"].generate(service.generator("gamma"), 1_000).samples
        np.testing.assert_array_equal(alone, again)


class TestInvalidParameters(unittest.TestCase):
    def test_parametros_invalidos_generan_error_controlado(self):
        cases = [
            (UniformModel, {"a": 8, "b": 2}),
            (UniformModel, {"a": 1, "b": float("inf")}),
            (BetaModel, {"alpha": 0, "beta": 5}),
            (BetaModel, {"alpha": 0.5, "beta": 5}),        # densidad no acotada: sin M finita
            (ErlangModel, {"k": 3.5, "lam": 2}),          # k no entero: eso es Gamma, no Erlang
            (ErlangModel, {"k": 0, "lam": 2}),
            (ErlangModel, {"k": "cuatro", "lam": 2}),
            (ErlangModel, {"k": 4, "lam": -1}),
            (TriangularModel, {"a": 1, "c": 10, "b": 9}),
            (TriangularModel, {"a": 9, "c": 4, "b": 1}),
            (ExponentialModel, {"lam": 0}),
            (GammaModel, {"alpha": 3.5, "theta": 0}),
            (GammaModel, {"alpha": 0.5, "theta": 1}),
            (PoissonModel, {"lam": -4}),
            (JohnsonSUModel, {"a": -0.5, "b": 0, "loc": 0, "scale": 1}),
            (JohnsonSUModel, {"a": -0.5, "b": 1.2, "loc": 0, "scale": -1}),
            (NormalModel, {"mu": 50, "sigma": 0}),
            (NormalModel, {"mu": "x", "sigma": 8}),
        ]
        for cls, params in cases:
            with self.subTest(modelo=cls.__name__, parametros=params):
                with self.assertRaises(DistributionParameterError):
                    cls(**params)

    def test_tamano_de_muestra_invalido(self):
        model = UniformModel(a=2, b=8)
        rng = np.random.default_rng(SEED)
        for n in (0, -5, 2.5, "10", True):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    model.generate(rng, n)


class TestTheoreticalMoments(unittest.TestCase):
    def test_formulas_coinciden_con_scipy(self):
        for key, model in create_models(DISTRIBUTION_PARAMETERS).items():
            mean, var = model.scipy_distribution().stats(moments="mv")
            with self.subTest(distribucion=key):
                self.assertAlmostEqual(model.theoretical_mean(), float(mean), places=10)
                self.assertAlmostEqual(model.theoretical_variance(), float(var), places=10)

    def test_valores_teoricos_de_la_practica(self):
        models = create_models(DISTRIBUTION_PARAMETERS)
        expected = {
            "uniforme": (5, 3), "beta": (2 / 7, 10 / 392), "erlang": (2, 1),
            "triangular": (14 / 3, 49 / 18), "exponencial": (2, 4), "gamma": (4.2, 5.04),
            "poisson": (4, 4), "normal": (50, 64),
        }
        for key, (mean, var) in expected.items():
            with self.subTest(distribucion=key):
                self.assertAlmostEqual(models[key].theoretical_mean(), mean, places=12)
                self.assertAlmostEqual(models[key].theoretical_variance(), var, places=12)
        self.assertAlmostEqual(models["uniforme"].theoretical_std(), math.sqrt(3), places=12)

    def test_varianza_triangular_es_49_18_y_no_26_9(self):
        model = TriangularModel(a=1, c=4, b=9)
        self.assertAlmostEqual(model.theoretical_variance(), 49 / 18, places=12)
        self.assertNotAlmostEqual(model.theoretical_variance(), 26 / 9, places=3)

    def test_parametrizacion_johnson_su(self):
        model = JohnsonSUModel(a=-0.5, b=1.2, loc=0, scale=1)
        x = np.array([-2.0, 0.0, 0.7, 3.0])
        z = -0.5 + 1.2 * np.arcsinh(x)
        # Si Z = a + b·asinh(x) es N(0, 1), entonces F_X(x) = Φ(z).
        np.testing.assert_allclose(model.scipy_distribution().cdf(x), stats.norm.cdf(z), rtol=1e-12)


class TestGoodnessOfFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = create_models(DISTRIBUTION_PARAMETERS)
        cls.samples = generate_all()

    def test_kolmogorov_smirnov_distribuciones_continuas(self):
        for key, model in self.models.items():
            if model.is_discrete:
                continue
            with self.subTest(distribucion=key):
                result = stats.kstest(self.samples[key], model.scipy_distribution().cdf)
                self.assertGreater(result.pvalue, ALPHA)

    def test_chi_cuadrado_poisson(self):
        model = self.models["poisson"]
        values = self.samples["poisson"]
        k_max = 12                                    # se agrupan k ≥ 12 en una sola clase
        observed = np.bincount(np.minimum(values, k_max), minlength=k_max + 1)
        probabilities = model.density(np.arange(k_max))
        probabilities = np.append(probabilities, 1.0 - probabilities.sum())
        result = stats.chisquare(observed, values.size * probabilities)
        self.assertGreater(result.pvalue, ALPHA)

    def test_johnson_su_transformado_es_normal_estandar(self):
        model = self.models["johnson_su"]
        z = model.to_standard_normal(self.samples["johnson_su"])
        self.assertLess(abs(z.mean()), 4 / math.sqrt(N))
        self.assertLess(abs(z.var(ddof=1) - 1), 5 * math.sqrt(2 / (N - 1)))
        self.assertGreater(stats.kstest(z, "norm").pvalue, ALPHA)


class TestMethods(unittest.TestCase):
    def test_tres_distribuciones_por_cada_metodo(self):
        models = create_models(DISTRIBUTION_PARAMETERS).values()
        categories = [model.method_category for model in models]
        for method in (GenerationMethod.INVERSE, GenerationMethod.DIRECT, GenerationMethod.ACCEPT_REJECT):
            self.assertEqual(categories.count(method), 3, method)

    def test_erlang_y_gamma_son_distintas(self):
        erlang = ErlangModel(k=4, lam=2)
        gamma = GammaModel(alpha=3.5, theta=1.2)
        self.assertEqual(erlang.method_category, GenerationMethod.DIRECT)
        self.assertIn("Convolución", erlang.method_detail)
        self.assertEqual(gamma.method_category, GenerationMethod.ACCEPT_REJECT)
        self.assertIn("Erlang", gamma.method_detail)

    def test_gamma_de_forma_entera_es_una_erlang(self):
        gamma = GammaModel(alpha=4, theta=0.5)
        erlang = ErlangModel(k=4, lam=2)
        x = np.linspace(0.01, 8, 50)
        np.testing.assert_allclose(gamma.density(x), erlang.density(x), rtol=1e-12)
        self.assertAlmostEqual(gamma.envelope().constant_m, 1.0, places=12)

    def test_modelos_sin_aceptacion_rechazo_no_tienen_registro(self):
        service = RandomService(SEED)
        for key, model in create_models(DISTRIBUTION_PARAMETERS).items():
            report = model.generate(service.generator(key), 500).acceptance_report
            with self.subTest(distribucion=key):
                if model.method_category == GenerationMethod.ACCEPT_REJECT:
                    self.assertIsNotNone(report)
                else:
                    self.assertIsNone(report)


if __name__ == "__main__":
    unittest.main()
