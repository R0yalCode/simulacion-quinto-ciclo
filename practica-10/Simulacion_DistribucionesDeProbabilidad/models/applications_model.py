"""Aplicaciones de las nueve distribuciones en problemas de Computación.

Importante: estas aplicaciones son modelos HABITUALES, no leyes universales. Antes de usar una
distribución para un sistema real hay que recolectar datos, estimar sus parámetros y comprobar el
ajuste (por ejemplo con las pruebas Chi-cuadrado o Kolmogorov-Smirnov vistas en la APE6).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Application:
    title: str
    phenomenon: str          # qué fenómeno se modela
    justification: str       # por qué se puede usar esta distribución
    random_variable: str     # qué representa X
    parameters: str          # qué significan los parámetros


GENERAL_NOTE = (
    "La elección de una distribución depende de los datos y del fenómeno estudiado: estas "
    "aplicaciones son supuestos razonables que deben validarse con datos reales y pruebas de "
    "bondad de ajuste antes de usarse en un estudio."
)

APPLICATIONS: dict[str, Application] = {
    "uniforme": Application(
        title="Selección aleatoria de puertos o direcciones en un rango permitido",
        phenomenon=(
            "Un simulador de red asigna puertos efímeros o direcciones de un bloque sin preferir "
            "ningún valor, o un balanceador elige un instante de reintento dentro de una ventana."
        ),
        justification=(
            "Cuando solo se conocen los límites y no hay razón para que un valor sea más probable "
            "que otro, la uniforme representa esa ausencia de preferencia."
        ),
        random_variable="X = valor elegido (puerto, dirección o instante) dentro del intervalo.",
        parameters="a = límite inferior del rango; b = límite superior.",
    ),
    "beta": Application(
        title="Proporción de utilización de un recurso o tasa de éxito",
        phenomenon=(
            "Fracción del tiempo que una CPU está ocupada en un intervalo, o proporción de pruebas "
            "automáticas que pasan en cada ejecución de integración continua."
        ),
        justification=(
            "La Beta está definida en [0, 1], el rango natural de una proporción, y con α y β puede "
            "tomar formas simétricas o asimétricas. Con α = 2, β = 5 se concentra en valores bajos."
        ),
        random_variable="X = proporción observada (0 = nada, 1 = todo).",
        parameters=(
            "α y β controlan la forma: α/(α + β) es la proporción media; cuanto mayor es α + β, "
            "menos dispersión."
        ),
    ),
    "erlang": Application(
        title="Tiempo de servicio con varias etapas exponenciales",
        phenomenon=(
            "Una solicitud web que atraviesa k etapas en serie (autenticación, consulta, "
            "procesamiento, respuesta), cada una con duración exponencial de la misma tasa."
        ),
        justification=(
            "La suma de k exponenciales independientes con tasa λ es exactamente una Erlang(k, λ); "
            "es menos variable que una sola exponencial con la misma media."
        ),
        random_variable="X = tiempo total de servicio de la solicitud.",
        parameters="k = número de etapas (entero); λ = tasa de cada etapa (1/λ = duración media de una etapa).",
    ),
    "triangular": Application(
        title="Estimación de la duración de una tarea de desarrollo",
        phenomenon=(
            "Planificación de un sprint cuando el equipo solo puede dar una duración mínima, una "
            "máxima y una más probable para cada tarea (como en PERT)."
        ),
        justification=(
            "Con pocos datos, la triangular usa directamente esas tres estimaciones y permite "
            "asimetría (retrasos más largos que adelantos)."
        ),
        random_variable="X = duración real de la tarea (por ejemplo, en días).",
        parameters="a = duración mínima; c = duración más probable (moda); b = duración máxima.",
    ),
    "exponencial": Application(
        title="Tiempo entre llegadas de solicitudes a un servidor",
        phenomenon=(
            "Llegadas de peticiones HTTP a un servidor cuando provienen de muchos usuarios "
            "independientes (proceso de Poisson)."
        ),
        justification=(
            "Si el número de llegadas en un intervalo es Poisson, el tiempo entre llegadas es "
            "exponencial; además no tiene memoria, propiedad usada en las colas M/M/1."
        ),
        random_variable="X = tiempo entre dos solicitudes consecutivas.",
        parameters="λ = tasa de llegadas (solicitudes por unidad de tiempo); 1/λ = tiempo medio entre llegadas.",
    ),
    "gamma": Application(
        title="Duración acumulada de procesos o tiempos de servicio",
        phenomenon=(
            "Tiempo total de ejecución de trabajos por lotes o de una transferencia formada por "
            "varias fases, cuando el comportamiento observado no corresponde a un número entero de etapas."
        ),
        justification=(
            "La Gamma generaliza la Erlang a forma real α, lo que permite ajustar mejor datos "
            "positivos y asimétricos a la derecha."
        ),
        random_variable="X = duración total del proceso.",
        parameters="α = forma (controla la asimetría); θ = escala (unidad de tiempo); media αθ.",
    ),
    "poisson": Application(
        title="Cantidad de solicitudes, eventos o errores en un intervalo",
        phenomenon=(
            "Número de peticiones por segundo a una API, de errores registrados por hora en un "
            "servidor o de paquetes que llegan a un router en un milisegundo."
        ),
        justification=(
            "Cuenta eventos que ocurren de forma independiente a una tasa media constante; es la "
            "base de la teoría de colas para dimensionar servidores."
        ),
        random_variable="X = número de eventos en el intervalo (0, 1, 2, ...).",
        parameters="λ = número medio de eventos por intervalo (también es la varianza).",
    ),
    "johnson_su": Application(
        title="Tiempos de respuesta con asimetría y colas pesadas",
        phenomenon=(
            "Latencias de un servicio en la nube donde la mayoría de las respuestas son rápidas "
            "pero aparecen valores extremos ocasionales (cola larga)."
        ),
        justification=(
            "La Johnson SU transforma una normal y, con sus cuatro parámetros, ajusta asimetría y "
            "curtosis que una normal no puede representar."
        ),
        random_variable="X = tiempo de respuesta (o su desviación respecto a un valor de referencia).",
        parameters=(
            "a = controla la asimetría (a < 0: cola a la derecha); b = controla el peso de las colas "
            "(b menor, colas más pesadas); loc = desplazamiento; scale = escala."
        ),
    ),
    "normal": Application(
        title="Errores de medición y variaciones de rendimiento",
        phenomenon=(
            "Variaciones del tiempo de ejecución de un benchmark repetido muchas veces, o error de "
            "un sensor que envía datos a un sistema IoT."
        ),
        justification=(
            "Cuando el resultado es la suma de muchos efectos pequeños e independientes, el teorema "
            "del límite central justifica la normal."
        ),
        random_variable="X = valor medido (por ejemplo, tiempo de ejecución en ms).",
        parameters="μ = valor medio; σ = desviación estándar (dispersión de las mediciones).",
    ),
}
