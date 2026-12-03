"""Preguntas de control de la Práctica 10 con sus respuestas."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ControlQuestion:
    number: int
    question: str
    answer: str


CONTROL_QUESTIONS: tuple[ControlQuestion, ...] = (
    ControlQuestion(
        1,
        "¿Cuál es la diferencia entre una función de densidad de probabilidad y una función de "
        "distribución acumulada?",
        "La función de densidad f(x) describe cómo se reparte la probabilidad alrededor de cada "
        "valor de una variable continua. f(x) no es una probabilidad (puede ser mayor que 1): la "
        "probabilidad se obtiene como área, P(a ≤ X ≤ b) = ∫ f(x) dx entre a y b. La función de "
        "distribución acumulada F(x) = P(X ≤ x) sí es una probabilidad: crece de 0 a 1 y acumula "
        "el área de la densidad hasta x, es decir, F(x) = ∫ f(t) dt desde −∞ hasta x y f(x) = F'(x). "
        "En el método de la transformada inversa se usa F: X = F⁻¹(U).",
    ),
    ControlQuestion(
        2,
        "¿Qué representa la esperanza matemática de una variable aleatoria?",
        "Es el valor promedio que se obtendría a largo plazo si el experimento se repitiera "
        "infinitas veces; es el 'centro de masa' de la distribución. Se calcula como "
        "E[X] = Σ x·P(X = x) en el caso discreto y E[X] = ∫ x·f(x) dx en el continuo. No tiene "
        "que ser un valor posible: en un dado E[X] = 3.5.",
    ),
    ControlQuestion(
        3,
        "¿Qué información proporciona la varianza sobre el comportamiento de una distribución?",
        "Mide la dispersión de los valores alrededor de la media: Var(X) = E[(X − E[X])²]. Una "
        "varianza pequeña indica valores concentrados cerca de la media; una grande, valores muy "
        "variables. Como está en unidades al cuadrado, se interpreta mejor su raíz, la desviación "
        "estándar σ. En Computación, por ejemplo, dos servidores con el mismo tiempo medio de "
        "respuesta pueden ser muy distintos si uno tiene mucha más varianza.",
    ),
    ControlQuestion(
        4,
        "¿Cuál es la diferencia entre una variable aleatoria discreta y una continua?",
        "Una variable discreta toma un número finito o numerable de valores aislados (0, 1, 2, ...), "
        "por ejemplo el número de solicitudes por segundo (Poisson); se describe con una función de "
        "masa P(X = k). Una continua toma cualquier valor de un intervalo, por ejemplo un tiempo de "
        "respuesta (Exponencial, Normal); se describe con una densidad f(x) y la probabilidad de un "
        "valor exacto es 0. Por eso Poisson se grafica con barras o puntos y no con una curva.",
    ),
    ControlQuestion(
        5,
        "¿Qué diferencia existe entre la media teórica y la media experimental?",
        "La media teórica E[X] es una propiedad fija de la distribución, calculada con su fórmula "
        "(por ejemplo, E[X] = 1/λ en la exponencial). La media experimental x̄ = Σxᵢ/n se calcula "
        "con los datos generados y es una variable aleatoria: cambia con la semilla y con n. x̄ es "
        "un estimador de E[X]; es insesgado (en promedio acierta) pero en cada experimento tiene un "
        "error del orden de σ/√n.",
    ),
    ControlQuestion(
        6,
        "¿Por qué los resultados obtenidos mediante generación aleatoria no coinciden exactamente "
        "con los valores teóricos?",
        "Porque una muestra finita es solo una parte de todos los resultados posibles: el azar hace "
        "que unos valores aparezcan un poco más y otros un poco menos de lo esperado (error de "
        "muestreo). Además, los números son pseudoaleatorios y los cálculos usan aritmética de punto "
        "flotante, aunque estos efectos son mucho menores. La diferencia esperada de la media es del "
        "orden del error estándar σ/√n, que nunca es cero con n finito.",
    ),
    ControlQuestion(
        7,
        "¿Qué sucede con la precisión de las estimaciones estadísticas cuando aumenta el número de "
        "muestras?",
        "Mejora. Por la ley de los grandes números, x̄ y s² se acercan a E[X] y Var(X) cuando n "
        "crece. El error estándar de la media es σ/√n: para reducir el error a la mitad hay que "
        "multiplicar n por 4, y para ganar un decimal de precisión, por 100. La mejora es en "
        "tendencia: con un n mayor el error es más pequeño en promedio, aunque en una corrida "
        "particular puede no serlo.",
    ),
    ControlQuestion(
        8,
        "¿En qué situaciones reales de Computación se puede utilizar la distribución de Poisson?",
        "Para contar eventos independientes que ocurren a una tasa media constante en un intervalo: "
        "solicitudes por segundo a un servidor web o API, paquetes que llegan a un router, errores "
        "registrados por hora, correos recibidos por minuto, fallos de disco por mes en un centro de "
        "datos o transacciones por segundo en una base de datos. Es la base de los modelos de colas "
        "(M/M/1) usados para dimensionar servidores, siempre que los datos confirmen independencia "
        "y tasa aproximadamente constante.",
    ),
    ControlQuestion(
        9,
        "¿Qué ventajas ofrece la distribución normal en el modelado de fenómenos aleatorios?",
        "Por el teorema del límite central, la suma o el promedio de muchos efectos independientes "
        "tiende a ser normal, por eso aparece en errores de medición y en promedios de rendimiento. "
        "Queda totalmente descrita por μ y σ, es simétrica, tiene propiedades conocidas (≈68 %, 95 % "
        "y 99.7 % de los datos dentro de 1, 2 y 3σ) y es la base de intervalos de confianza y "
        "pruebas de hipótesis. Su limitación: no sirve para variables siempre positivas o muy "
        "asimétricas, como tiempos de espera.",
    ),
    ControlQuestion(
        10,
        "¿Por qué no todas las distribuciones de probabilidad son apropiadas para representar "
        "cualquier fenómeno?",
        "Porque cada distribución tiene supuestos propios: su soporte (la Beta solo vale en [0, 1], "
        "la Exponencial solo en valores positivos), si es discreta o continua, su forma (simétrica o "
        "asimétrica), el peso de sus colas y el mecanismo que la origina (Poisson supone eventos "
        "independientes a tasa constante). Usar una distribución cuyos supuestos no se cumplen da "
        "resultados de simulación engañosos, por ejemplo subestimar tiempos de espera extremos. Por "
        "eso hay que elegirla según el fenómeno y validarla con datos y pruebas de bondad de ajuste.",
    ),
)
