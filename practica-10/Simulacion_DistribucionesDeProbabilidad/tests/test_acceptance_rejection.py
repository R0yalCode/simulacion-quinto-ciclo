"""Pruebas del algoritmo de aceptación-rechazo.

Se verifica que:
  * las constantes M coinciden con su valor analítico y dominan f/g en todo el soporte;
  * el algoritmo detecta una envolvente inválida (M demasiado pequeña);
  * los contadores son coherentes y la tasa experimental se acerca a 1/M;
  * las muestras aceptadas siguen la distribución objetivo (KS y Chi-cuadrado, α = 0.001).

Tolerancia de la tasa: el número de candidatos hasta n aceptaciones sigue una binomial negativa;
la proporción de aceptados tiene error estándar ≈ √(p(1 − p)/candidatos), p = 1/M. Se acepta una
diferencia de hasta 4 errores estándar.
"""
import math
import unittest

import numpy as np
from scipy import stats
from scipy.special import gamma as gamma_function

from config.settings import DISTRIBUTION_PARAMETERS, SEED
from models import (
    AcceptanceRejectionDistribution,
    AcceptanceRejectionSampler,
    BetaModel,
    Envelope,
    EnvelopeError,
    GammaModel,
    PoissonModel,
    create_models,
)
from services.random_service import RandomService

N = 10_000
ALPHA = 1e-3


def ar_models():
    return {
        key: model for key, model in create_models(DISTRIBUTION_PARAMETERS).items()
        if isinstance(model, AcceptanceRejectionDistribution)
    }


class TestEnvelopes(unittest.TestCase):
    def test_son_tres_distribuciones_por_aceptacion_rechazo(self):
        self.assertEqual(sorted(ar_models()), ["beta", "gamma", "poisson"])

    def test_constante_m_beta(self):
        # B(2, 5) = 1/30, moda 0.2  →  M = 30·0.2·0.8⁴
        self.assertAlmostEqual(BetaModel(alpha=2, beta=5).envelope().constant_m, 30 * 0.2 * 0.8**4, places=12)

    def test_constante_m_gamma(self):
        # M = Γ(3)·1.4³/(Γ(3.5)·1.2^3.5) · 4.2^0.5 · e^(−0.5)
        expected = gamma_function(3) * 1.4**3 / (gamma_function(3.5) * 1.2**3.5) * math.sqrt(4.2) * math.exp(-0.5)
        self.assertAlmostEqual(GammaModel(alpha=3.5, theta=1.2).envelope().constant_m, expected, places=10)
        self.assertAlmostEqual(GammaModel(alpha=3.5, theta=1.2).mode_of_ratio(), 4.2, places=12)

    def test_constante_m_poisson(self):
        # p = 0.2, c = 5, k* = 5  →  M = (e^(−4)/0.2)·5⁵/5!
        expected = math.exp(-4) / 0.2 * 5**5 / math.factorial(5)
        self.assertAlmostEqual(PoissonModel(lam=4).envelope().constant_m, expected, places=12)

    def test_envolvente_valida_en_todo_el_soporte(self):
        for key, model in ar_models().items():
            envelope = model.envelope()
            with self.subTest(distribucion=key):
                maximum = envelope.verify_on_grid(model.envelope_check_grid())
                self.assertLessEqual(maximum, 1.0 + 1e-9)        # f ≤ M·g
                self.assertGreater(maximum, 0.999)               # y M no está sobredimensionada

    def test_envolvente_valida_en_puntos_aleatorios_de_la_objetivo(self):
        rng = np.random.default_rng(SEED)
        for key, model in ar_models().items():
            points = model.scipy_distribution().rvs(size=50_000, random_state=rng)
            with self.subTest(distribucion=key):
                self.assertLessEqual(model.envelope().verify_on_grid(points), 1.0 + 1e-9)

    def test_m_demasiado_pequena_se_detecta(self):
        good = BetaModel(alpha=2, beta=5).envelope()
        bad = Envelope(good.target_density, good.proposal_density, good.proposal_sampler,
                       constant_m=1.5, proposal_name=good.proposal_name, justification="inválida")
        with self.assertRaises(EnvelopeError):
            AcceptanceRejectionSampler(bad, "Beta").sample(np.random.default_rng(SEED), 1_000)

    def test_m_menor_que_uno_es_imposible(self):
        good = BetaModel(alpha=2, beta=5).envelope()
        with self.assertRaises(EnvelopeError):
            Envelope(good.target_density, good.proposal_density, good.proposal_sampler,
                     constant_m=0.5, proposal_name="x", justification="x")


class TestSampler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = ar_models()
        service = RandomService(SEED)
        cls.results = {key: model.generate(service.generator(key), N) for key, model in cls.models.items()}

    def test_contadores_coherentes(self):
        for key, result in self.results.items():
            report = result.acceptance_report
            with self.subTest(distribucion=key):
                self.assertEqual(report.accepted, N)
                self.assertEqual(report.candidates, report.accepted + report.rejected)
                self.assertGreaterEqual(report.candidates, N)
                self.assertLessEqual(report.max_ratio_observed, 1.0 + 1e-9)
                self.assertGreater(report.elapsed_seconds, 0.0)

    def test_tasa_experimental_cercana_a_la_eficiencia_teorica(self):
        for key, result in self.results.items():
            report = result.acceptance_report
            p = 1.0 / report.constant_m
            tolerance = 4 * 100 * math.sqrt(p * (1 - p) / report.candidates)
            with self.subTest(distribucion=key, tasa=report.acceptance_rate, eficiencia=report.theoretical_efficiency):
                self.assertAlmostEqual(report.acceptance_rate, 100 * report.accepted / report.candidates, places=12)
                self.assertAlmostEqual(report.theoretical_efficiency, 100 / report.constant_m, places=12)
                self.assertLess(abs(report.acceptance_rate - report.theoretical_efficiency), tolerance)

    def test_eficiencias_distintas_no_siempre_50_por_ciento(self):
        efficiencies = {key: r.acceptance_report.theoretical_efficiency for key, r in self.results.items()}
        self.assertAlmostEqual(efficiencies["beta"], 40.690104, places=5)
        self.assertAlmostEqual(efficiencies["gamma"], 92.218714, places=5)
        self.assertAlmostEqual(efficiencies["poisson"], 41.931379, places=5)

    def test_muestras_aceptadas_siguen_la_distribucion_objetivo(self):
        for key in ("beta", "gamma"):
            with self.subTest(distribucion=key):
                dist = self.models[key].scipy_distribution()
                self.assertGreater(stats.kstest(self.results[key].samples, dist.cdf).pvalue, ALPHA)
        values = self.results["poisson"].samples
        k_max = 12
        observed = np.bincount(np.minimum(values, k_max), minlength=k_max + 1)
        probabilities = stats.poisson(4).pmf(np.arange(k_max))
        probabilities = np.append(probabilities, 1 - probabilities.sum())
        self.assertGreater(stats.chisquare(observed, values.size * probabilities).pvalue, ALPHA)

    def test_misma_semilla_mismo_resultado_y_mismos_contadores(self):
        model = self.models["gamma"]
        first = model.generate(np.random.default_rng(7), 2_000)
        second = model.generate(np.random.default_rng(7), 2_000)
        np.testing.assert_array_equal(first.samples, second.samples)
        self.assertEqual(first.acceptance_report.candidates, second.acceptance_report.candidates)

    def test_no_se_cuentan_candidatos_despues_de_la_ultima_aceptacion(self):
        # Con forma entera la propuesta es idéntica a la objetivo (M = 1): se aceptan todos,
        # así que los candidatos deben ser exactamente n y no el tamaño del lote.
        model = GammaModel(alpha=4, theta=0.5)
        report = model.generate(np.random.default_rng(SEED), 1_234).acceptance_report
        self.assertEqual(report.candidates, 1_234)
        self.assertEqual(report.rejected, 0)

    def test_caso_conocido_densidad_2x(self):
        # f(x) = 2x en [0, 1], g = U(0, 1), M = 2  →  eficiencia exactamente 50 % y E[X] = 2/3.
        envelope = Envelope(
            target_density=lambda x: np.where((x >= 0) & (x <= 1), 2 * x, 0.0),
            proposal_density=lambda x: np.where((x >= 0) & (x <= 1), 1.0, 0.0),
            proposal_sampler=lambda rng, size: rng.random(size),
            constant_m=2.0, proposal_name="U(0, 1)", justification="máx 2x = 2",
        )
        samples, report = AcceptanceRejectionSampler(envelope, "f(x)=2x").sample(np.random.default_rng(SEED), N)
        self.assertAlmostEqual(report.theoretical_efficiency, 50.0)
        self.assertLess(abs(report.acceptance_rate - 50.0), 4 * 100 * math.sqrt(0.25 / report.candidates))
        self.assertLess(abs(samples.mean() - 2 / 3), 4 * math.sqrt(1 / 18) / math.sqrt(N))


if __name__ == "__main__":
    unittest.main()
