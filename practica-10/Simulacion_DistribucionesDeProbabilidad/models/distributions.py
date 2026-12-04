"""
Archivo: models/distributions.py

Descripción:
Define las nueve distribuciones de probabilidad de la práctica. Cada clase indica
cómo se generan sus valores, cuáles son su media y su varianza teóricas y cuál es
su densidad (o función de masa), que se obtiene de scipy.stats.

Las distribuciones se generan con tres familias de métodos:
- Transformada inversa X = F⁻¹(U): Uniforme, Exponencial y Triangular.
- Generación directa: Erlang (convolución), Normal (Box-Muller) y Johnson SU (SciPy).
- Aceptación-rechazo: Beta, Gamma y Poisson (algoritmo en acceptance_rejection.py).

Entradas:
- Parámetros de cada distribución (definidos en config/settings.py).
- Un generador pseudoaleatorio de NumPy (rng) y el tamaño de muestra n.

Salidas:
- Arreglos de NumPy con los valores generados.
- Media, varianza y densidad teóricas de cada distribución.
- ValueError con un mensaje claro si algún parámetro no es válido.

Relación con otros módulos:
- Usa models/acceptance_rejection.py para Beta, Gamma y Poisson.
- Lo usan controllers/simulation_controller.py y views/graph_view.py.
"""
import math

import numpy as np
from scipy import stats
from scipy.special import gammaln

from .acceptance_rejection import acceptance_rejection

INVERSE = "Transformada inversa"
DIRECT = "Generación directa"
ACCEPT_REJECT = "Aceptación-rechazo"

SYMBOLS = {"alpha": "α", "beta": "β", "lam": "λ", "theta": "θ", "mu": "μ", "sigma": "σ"}


def check(condition, message):
    """Lanza ValueError con `message` si la condición del parámetro no se cumple."""
    if not condition:
        raise ValueError(message)


class Distribution:
    """Base común: guarda los parámetros y ofrece la densidad teórica."""

    name = ""
    method = ""
    discrete = False

    def __init__(self, **params):
        # Todos los parámetros deben ser números reales finitos.
        for key, value in params.items():
            check(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value),
                  f"{self.name}: el parámetro {key} debe ser un número finito (se recibió {value!r}).")
        self.params = params
        try:
            self.validate()
        except KeyError as error:
            raise ValueError(f"{self.name}: falta el parámetro {error}.") from None

    def validate(self):
        """Comprueba las condiciones propias de cada distribución (se redefine en cada clase)."""

    def generate(self, rng, n):
        """Devuelve (muestras, informe de aceptación-rechazo o None)."""
        raise NotImplementedError

    def mean(self):
        raise NotImplementedError

    def variance(self):
        raise NotImplementedError

    def scipy_dist(self):
        """Distribución equivalente de SciPy, usada para la densidad y la curtosis."""
        raise NotImplementedError

    def density(self, x):
        # Evalúa la densidad teórica f(x) o, si es discreta, la masa P(X = x).
        dist = self.scipy_dist()
        return dist.pmf(x) if self.discrete else dist.pdf(x)

    def parameters_text(self):
        return ", ".join(f"{SYMBOLS.get(k, k)} = {v:g}" for k, v in self.params.items())


# ---------------------------------------------------------------- transformada inversa
class UniformModel(Distribution):
    """U(a, b): f(x) = 1/(b − a);  E[X] = (a + b)/2;  Var(X) = (b − a)²/12."""

    name, method = "Uniforme", INVERSE

    def validate(self):
        check(self.params["a"] < self.params["b"], "Uniforme: se requiere a < b.")

    def generate(self, rng, n):
        a, b = self.params["a"], self.params["b"]
        u = rng.random(n)                          # Genera U ~ U(0, 1)
        return a + (b - a) * u, None               # Inversa de F(x) = (x − a)/(b − a)

    def mean(self):
        return (self.params["a"] + self.params["b"]) / 2

    def variance(self):
        return (self.params["b"] - self.params["a"]) ** 2 / 12

    def scipy_dist(self):
        a, b = self.params["a"], self.params["b"]
        return stats.uniform(loc=a, scale=b - a)


class ExponentialModel(Distribution):
    """Exp(λ): f(x) = λe^(−λx);  E[X] = 1/λ;  Var(X) = 1/λ²."""

    name, method = "Exponencial", INVERSE

    def validate(self):
        check(self.params["lam"] > 0, "Exponencial: se requiere λ > 0.")

    def generate(self, rng, n):
        u = rng.random(n)
        # Inversa de F(x) = 1 − e^(−λx):  X = −ln(1 − U)/λ  (log1p(−u) = ln(1 − u)).
        return -np.log1p(-u) / self.params["lam"], None

    def mean(self):
        return 1 / self.params["lam"]

    def variance(self):
        return 1 / self.params["lam"] ** 2

    def scipy_dist(self):
        return stats.expon(scale=1 / self.params["lam"])


class TriangularModel(Distribution):
    """Triangular(a, c, b): E[X] = (a + b + c)/3;  Var(X) = (a² + b² + c² − ab − ac − bc)/18.

    Con a = 1, c = 4, b = 9 la varianza es 49/18 ≈ 2.722222 (el enunciado indica 26/9,
    que no corresponde a la fórmula; SciPy también da 49/18).
    """

    name, method = "Triangular", INVERSE

    def validate(self):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        check(a < b, "Triangular: se requiere a < b.")
        check(a <= c <= b, "Triangular: la moda debe cumplir a ≤ c ≤ b.")

    def generate(self, rng, n):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        fc = (c - a) / (b - a)                                   # F(c): probabilidad hasta la moda
        u = rng.random(n)
        left = a + np.sqrt(u * (b - a) * (c - a))                # inversa del tramo creciente
        right = b - np.sqrt((1 - u) * (b - a) * (b - c))         # inversa del tramo decreciente
        return np.where(u < fc, left, right), None

    def mean(self):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return (a + b + c) / 3

    def variance(self):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return (a**2 + b**2 + c**2 - a * b - a * c - b * c) / 18

    def scipy_dist(self):
        a, c, b = self.params["a"], self.params["c"], self.params["b"]
        return stats.triang(c=(c - a) / (b - a), loc=a, scale=b - a)


# ---------------------------------------------------------------- generación directa
def erlang_by_convolution(rng, k, scale, size):
    """Suma de k exponenciales: X = −scale·Σ ln(1 − Uᵢ). También es la propuesta de la Gamma."""
    u = rng.random((size, k))                      # k uniformes por cada valor
    return -scale * np.log1p(-u).sum(axis=1)


class ErlangModel(Distribution):
    """Erlang(k, λ), k entero: E[X] = k/λ;  Var(X) = k/λ²."""

    name, method = "Erlang", DIRECT

    def validate(self):
        k = self.params["k"]
        # La Erlang solo existe con k entero: es la suma de k exponenciales.
        check(float(k).is_integer() and k >= 1, f"Erlang: k debe ser un entero ≥ 1 (se recibió {k}).")
        check(self.params["lam"] > 0, "Erlang: se requiere λ > 0.")
        self.params["k"] = int(k)

    def generate(self, rng, n):
        return erlang_by_convolution(rng, self.params["k"], 1 / self.params["lam"], n), None

    def mean(self):
        return self.params["k"] / self.params["lam"]

    def variance(self):
        return self.params["k"] / self.params["lam"] ** 2

    def scipy_dist(self):
        return stats.erlang(self.params["k"], scale=1 / self.params["lam"])


class NormalModel(Distribution):
    """N(μ, σ²) por Box-Muller: E[X] = μ;  Var(X) = σ²."""

    name, method = "Normal", DIRECT

    def validate(self):
        check(self.params["sigma"] > 0, "Normal: se requiere σ > 0.")

    def generate(self, rng, n):
        pairs = (n + 1) // 2                       # cada par de uniformes produce dos normales
        u1 = 1.0 - rng.random(pairs)               # U1 ∈ (0, 1] para evitar ln(0)
        u2 = rng.random(pairs)
        radius = np.sqrt(-2.0 * np.log(u1))        # R = √(−2 ln U1)
        angle = 2.0 * np.pi * u2                   # Θ = 2πU2
        z = np.concatenate((radius * np.cos(angle), radius * np.sin(angle)))[:n]
        return self.params["mu"] + self.params["sigma"] * z, None   # X = μ + σZ

    def mean(self):
        return self.params["mu"]

    def variance(self):
        return self.params["sigma"] ** 2

    def scipy_dist(self):
        return stats.norm(loc=self.params["mu"], scale=self.params["sigma"])


class JohnsonSUModel(Distribution):
    """Johnson SU(a, b, loc, scale): X = loc + scale·sinh((Z − a)/b),  Z ~ N(0, 1).

    E[X]   = loc − scale·e^(1/(2b²))·sinh(a/b)
    Var(X) = (scale²/2)·(e^(1/b²) − 1)·(e^(1/b²)·cosh(2a/b) + 1)
    """

    name, method = "Johnson SU", DIRECT

    def validate(self):
        check(self.params["b"] > 0, "Johnson SU: se requiere b > 0.")
        check(self.params["scale"] > 0, "Johnson SU: se requiere scale > 0.")

    def generate(self, rng, n):
        # SciPy genera los valores usando el mismo rng, así la semilla controla el resultado.
        return self.scipy_dist().rvs(size=n, random_state=rng), None

    def mean(self):
        p = self.params
        return p["loc"] - p["scale"] * math.exp(1 / (2 * p["b"] ** 2)) * math.sinh(p["a"] / p["b"])

    def variance(self):
        p = self.params
        omega = math.exp(1 / p["b"] ** 2)
        return (p["scale"] ** 2 / 2) * (omega - 1) * (omega * math.cosh(2 * p["a"] / p["b"]) + 1)

    def scipy_dist(self):
        p = self.params
        return stats.johnsonsu(p["a"], p["b"], loc=p["loc"], scale=p["scale"])


# ---------------------------------------------------------------- aceptación-rechazo
class BetaModel(Distribution):
    """Beta(α, β) con propuesta U(0, 1):  E[X] = α/(α + β);  Var(X) = αβ/[(α + β)²(α + β + 1)].

    Como g(x) = 1, M = máx f(x) = f(moda), con moda x* = (α − 1)/(α + β − 2) (requiere α, β ≥ 1).
    Con α = 2, β = 5: M = 2.4576 y eficiencia teórica 1/M ≈ 40.69 %.
    """

    name, method = "Beta", ACCEPT_REJECT

    def validate(self):
        # Con α < 1 o β < 1 la densidad tiende a infinito en un extremo y no existe M finita.
        check(self.params["alpha"] >= 1 and self.params["beta"] >= 1,
              "Beta: la propuesta uniforme requiere α ≥ 1 y β ≥ 1.")

    def grid(self):
        """Puntos del soporte donde se verifica numéricamente f(x) ≤ M·g(x)."""
        return np.linspace(0, 1, 100_001)

    def envelope(self):
        """Devuelve (f, g, generador de g, M, nombre de la propuesta)."""
        alpha, beta = self.params["alpha"], self.params["beta"]
        mode = 0.5 if alpha + beta == 2 else (alpha - 1) / (alpha + beta - 2)
        f = self.scipy_dist().pdf
        m = float(f(mode))                                       # M = f(x*)
        g = lambda x: np.where((x >= 0) & (x <= 1), 1.0, 0.0)    # densidad de U(0, 1)
        sample_g = lambda rng, size: rng.random(size)            # candidatos Y ~ U(0, 1)
        return f, g, sample_g, m, "Uniforme(0, 1)"

    def generate(self, rng, n):
        f, g, sample_g, m, proposal = self.envelope()
        return acceptance_rejection(rng, n, f, g, sample_g, m, proposal)

    def mean(self):
        alpha, beta = self.params["alpha"], self.params["beta"]
        return alpha / (alpha + beta)

    def variance(self):
        alpha, beta = self.params["alpha"], self.params["beta"]
        return alpha * beta / ((alpha + beta) ** 2 * (alpha + beta + 1))

    def scipy_dist(self):
        return stats.beta(self.params["alpha"], self.params["beta"])


class GammaModel(Distribution):
    """Gamma(α, θ), α real, con propuesta Erlang:  E[X] = αθ;  Var(X) = αθ².

    Propuesta g = Erlang(k = ⌊α⌋, s = αθ/k), con la misma media que la Gamma.
    f(x)/g(x) = C·x^(α−k)·e^(−x(1/θ − 1/s)) alcanza su máximo en x* = (α − k)/(1/θ − 1/s),
    así que M = f(x*)/g(x*). Con α = 3.5, θ = 1.2: x* = 4.2, M ≈ 1.084379 (eficiencia ≈ 92.22 %).
    """

    name, method = "Gamma", ACCEPT_REJECT

    def validate(self):
        # Con α < 1 la densidad no está acotada en 0 y la propuesta Erlang no sirve.
        check(self.params["alpha"] >= 1, "Gamma: la propuesta Erlang requiere α ≥ 1.")
        check(self.params["theta"] > 0, "Gamma: se requiere θ > 0.")

    def grid(self):
        return np.linspace(1e-9, self.mean() + 40 * math.sqrt(self.variance()), 200_001)

    def envelope(self):
        alpha, theta = self.params["alpha"], self.params["theta"]
        k = int(math.floor(alpha))
        s = alpha * theta / k                                    # escala de la propuesta
        target, proposal = self.scipy_dist(), stats.erlang(k, scale=s)
        if alpha == k:
            m = 1.0                                              # α entero: g coincide con f
        else:
            x_star = (alpha - k) / (1 / theta - 1 / s)           # máximo de f/g
            m = float(np.exp(target.logpdf(x_star) - proposal.logpdf(x_star)))
        sample_g = lambda rng, size: erlang_by_convolution(rng, k, s, size)
        return target.pdf, proposal.pdf, sample_g, m, f"Erlang(k = {k}, s = {s:g})"

    def generate(self, rng, n):
        f, g, sample_g, m, proposal = self.envelope()
        return acceptance_rejection(rng, n, f, g, sample_g, m, proposal)

    def mean(self):
        return self.params["alpha"] * self.params["theta"]

    def variance(self):
        return self.params["alpha"] * self.params["theta"] ** 2

    def scipy_dist(self):
        return stats.gamma(self.params["alpha"], scale=self.params["theta"])


class PoissonModel(Distribution):
    """Poisson(λ) por aceptación-rechazo discreto:  E[X] = λ;  Var(X) = λ.

    Propuesta geométrica g(k) = p(1 − p)^k con p = 1/(1 + λ) (misma media λ).
    r(k) = P(X = k)/g(k) crece mientras k + 1 < c = λ + 1 y luego decrece, por lo que su
    máximo está en k* = ⌊c⌋ (o k* − 1). Con λ = 4: M ≈ 2.384849 (eficiencia ≈ 41.93 %).
    """

    name, method, discrete = "Poisson", ACCEPT_REJECT, True

    def validate(self):
        check(self.params["lam"] > 0, "Poisson: se requiere λ > 0.")

    def grid(self):
        lam = self.params["lam"]
        return np.arange(0, int(lam + 40 * math.sqrt(lam) + 50))

    def envelope(self):
        lam = self.params["lam"]
        p = 1 / (1 + lam)
        log_q = math.log1p(-p)                                   # ln(1 − p)
        c = lam / (1 - p)
        k = np.array([k for k in (math.floor(c) - 1, math.floor(c)) if k >= 0], dtype=float)
        # ln r(k) = ln P(X = k) − ln g(k), con logaritmos para evitar desbordes.
        log_ratio = (-lam + k * math.log(lam) - gammaln(k + 1)) - (math.log(p) + k * log_q)
        m = float(np.exp(log_ratio.max()))
        g = lambda y: p * np.exp(y * log_q)                      # g(k) = p(1 − p)^k
        # Geométrica por transformada inversa: Y = ⌊ln(1 − U)/ln(1 − p)⌋.
        sample_g = lambda rng, size: np.floor(np.log1p(-rng.random(size)) / log_q).astype(np.int64)
        return self.scipy_dist().pmf, g, sample_g, m, f"Geométrica(p = {p:.6g})"

    def generate(self, rng, n):
        f, g, sample_g, m, proposal = self.envelope()
        return acceptance_rejection(rng, n, f, g, sample_g, m, proposal)

    def mean(self):
        return self.params["lam"]

    def variance(self):
        return self.params["lam"]

    def scipy_dist(self):
        return stats.poisson(self.params["lam"])


# Registro: clave de la distribución → clase (en el orden de la práctica).
MODEL_CLASSES = {
    "uniforme": UniformModel,
    "beta": BetaModel,
    "erlang": ErlangModel,
    "triangular": TriangularModel,
    "exponencial": ExponentialModel,
    "gamma": GammaModel,
    "poisson": PoissonModel,
    "johnson_su": JohnsonSUModel,
    "normal": NormalModel,
}


def create_models(parameters):
    """Crea (y valida) las nueve distribuciones a partir del diccionario de parámetros."""
    missing = [key for key in MODEL_CLASSES if key not in parameters]
    check(not missing, f"Faltan los parámetros de: {', '.join(missing)}.")
    return {key: cls(**parameters[key]) for key, cls in MODEL_CLASSES.items()}
