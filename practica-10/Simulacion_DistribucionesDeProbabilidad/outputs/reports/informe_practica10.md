# Informe — Práctica 10: Análisis y generación computacional de distribuciones de probabilidad

- **Institución:** Universidad Nacional de Loja
- **Facultad:** FEIRNNR
- **Carrera:** Computación
- **Asignatura:** Simulación
- **Ciclo:** Quinto
- **Práctica:** N.º 10 — Análisis y generación computacional de distribuciones de probabilidad
- **Unidad:** U2 — Generación de números pseudoaleatorios y generación de variables aleatorias
- **Docente:** José O. Guamán Q.
- **Fecha de la práctica:** 03 y 04 de diciembre de 2026
- **Generado:** 2026-12-03 10:40 · semilla 42 · n = 10 000 por distribución

## 1. Introducción

En simulación, los modelos necesitan valores aleatorios que sigan distribuciones concretas: tiempos entre llegadas, duraciones de servicio, cantidades de eventos o errores de medición. Esta práctica genera computacionalmente nueve distribuciones de probabilidad con tres familias de métodos (transformada inversa, generación directa y aceptación-rechazo), calcula sus medidas estadísticas, las compara con los valores teóricos y las representa gráficamente.

## 2. Objetivos

**Objetivo general.** Analizar e implementar computacionalmente diferentes distribuciones de probabilidad mediante la generación de variables aleatorias, el cálculo de medidas estadísticas y la representación gráfica de sus comportamientos, con la finalidad de comprender su aplicación en el modelado y la simulación de sistemas reales.

**Objetivos específicos.**

1. Implementar la generación de muestras aleatorias correspondientes a diferentes distribuciones de probabilidad mediante Python.
2. Calcular las medidas estadísticas de tendencia central y dispersión, incluyendo esperanza matemática, varianza y desviación estándar.
3. Representar gráficamente el comportamiento de las distribuciones mediante histogramas y funciones de densidad o masa de probabilidad.
4. Comparar los resultados experimentales obtenidos mediante simulación con los valores teóricos de cada distribución.
5. Identificar escenarios y problemas reales de Computación en los que puedan aplicarse las diferentes distribuciones.

## 3. Modelos matemáticos

### Uniforme

- **Función de densidad:** f(x) = 1/(b − a),  a ≤ x ≤ b
- **Esperanza:** E[X] = (a + b)/2
- **Varianza:** Var(X) = (b − a)²/12
- **Soporte:** [a, b]
- **Método de generación:** Transformada inversa: F(x) = (x − a)/(b − a)  ⇒  X = a + (b − a)·U,  U ~ U(0, 1)

### Beta

- **Función de densidad:** f(x) = x^(α−1)·(1 − x)^(β−1)/B(α, β),  0 ≤ x ≤ 1
- **Esperanza:** E[X] = α/(α + β)
- **Varianza:** Var(X) = αβ/[(α + β)²(α + β + 1)]
- **Soporte:** [0, 1]
- **Método de generación:** Aceptación-rechazo: propuesta Uniforme(0, 1); aceptar Y si U ≤ f(Y)/M
- **Propuesta g(x):** Uniforme(0, 1), g(x) = 1
- **Constante M:** 2.457600  (eficiencia teórica 1/M = 40.6901 %)
- **Validez de M:** g(x) = 1, así que f(x)/g(x) = f(x). Con α, β ≥ 1, f es continua y unimodal en [0, 1]; su único máximo está en la moda x* = (α − 1)/(α + β − 2) = 0.200000. Por lo tanto f(x) ≤ f(x*) = M = 2.457600 para todo x ∈ [0, 1].

### Erlang

- **Función de densidad:** f(x) = λᵏ·x^(k−1)·e^(−λx)/(k − 1)!,  x ≥ 0,  k entero
- **Esperanza:** E[X] = k/λ
- **Varianza:** Var(X) = k/λ²
- **Soporte:** [0, ∞)
- **Método de generación:** Generación directa: Convolución de k exponenciales: X = −(1/λ)·Σ ln(1 − Uᵢ), i = 1…k

### Triangular

- **Función de densidad:** f(x) = 2(x − a)/[(b − a)(c − a)] si a ≤ x ≤ c;  2(b − x)/[(b − a)(b − c)] si c < x ≤ b
- **Esperanza:** E[X] = (a + b + c)/3
- **Varianza:** Var(X) = (a² + b² + c² − ab − ac − bc)/18
- **Soporte:** [a, b]
- **Método de generación:** Transformada inversa: Fc = (c − a)/(b − a); si U < Fc: X = a + √(U(b − a)(c − a)), si no: X = b − √((1 − U)(b − a)(b − c))

### Exponencial

- **Función de densidad:** f(x) = λ·e^(−λx),  x ≥ 0
- **Esperanza:** E[X] = 1/λ
- **Varianza:** Var(X) = 1/λ²
- **Soporte:** [0, ∞)
- **Método de generación:** Transformada inversa: F(x) = 1 − e^(−λx)  ⇒  X = −ln(1 − U)/λ,  U ~ U(0, 1)

### Gamma

- **Función de densidad:** f(x) = x^(α−1)·e^(−x/θ)/[Γ(α)·θ^α],  x > 0,  α real
- **Esperanza:** E[X] = αθ
- **Varianza:** Var(X) = αθ²
- **Soporte:** (0, ∞)
- **Método de generación:** Aceptación-rechazo: propuesta Erlang(k = 3, escala s = 1.4); aceptar Y si U ≤ f(Y)/(M·g(Y))
- **Propuesta g(x):** Erlang(k = 3, escala s = 1.4) por convolución
- **Constante M:** 1.084379  (eficiencia teórica 1/M = 92.2187 %)
- **Validez de M:** h(x) = f(x)/g(x) = C·x^(α−k)·e^(−x(1/θ − 1/s)) con α − k = 0.5 > 0 y 1/θ − 1/s = 0.119048 > 0. h(0) = 0, h(x) → 0 si x → ∞ y h'(x) = 0 solo en x* = (α − k)/(1/θ − 1/s) = 4.200000; por lo tanto M = h(x*) = 1.084379 es el máximo global y f(x) ≤ M·g(x) para todo x > 0.

### Poisson

- **Función de masa:** P(X = k) = e^(−λ)·λ^k/k!,  k = 0, 1, 2, ...
- **Esperanza:** E[X] = λ
- **Varianza:** Var(X) = λ
- **Soporte:** {0, 1, 2, ...}
- **Método de generación:** Aceptación-rechazo: propuesta Geométrica(p = 1/(1 + λ)) en {0, 1, 2, ...}; aceptar Y si U ≤ P(X=Y)/(M·g(Y))
- **Propuesta g(x):** Geométrica(p = 0.2) en {0, 1, 2, ...}
- **Constante M:** 2.384849  (eficiencia teórica 1/M = 41.9314 %)
- **Validez de M:** r(k) = P(X=k)/g(k) = (e^(−λ)/p)·c^k/k! con c = λ/(1 − p) = 5.000000. Como r(k+1)/r(k) = c/(k+1), r crece mientras k + 1 < c y decrece después; el máximo global está en k* = ⌊c⌋ = 5. Por lo tanto P(X = k) ≤ M·g(k) para todo k ≥ 0 con M = 2.384849.

### Johnson SU

- **Función de densidad:** f(x) = b/(scale·√(2π)·√(1 + y²))·exp[−(a + b·asinh y)²/2],  y = (x − loc)/scale
- **Esperanza:** E[X] = loc − scale·e^(1/(2b²))·sinh(a/b)
- **Varianza:** Var(X) = (scale²/2)·(e^(1/b²) − 1)·(e^(1/b²)·cosh(2a/b) + 1)
- **Soporte:** (−∞, ∞)
- **Método de generación:** Generación directa: scipy.stats.johnsonsu.rvs(a, b, loc, scale); equivale a X = loc + scale·sinh((Z − a)/b), Z ~ N(0, 1)

### Normal

- **Función de densidad:** f(x) = [1/(σ√(2π))]·exp[−(x − μ)²/(2σ²)]
- **Esperanza:** E[X] = μ
- **Varianza:** Var(X) = σ²
- **Soporte:** (−∞, ∞)
- **Método de generación:** Generación directa: Box-Muller: Z = √(−2 ln U1)·cos(2πU2),  X = μ + σZ

## 4. Parámetros utilizados

- Semilla: **42** (`numpy.random.default_rng`, un flujo por distribución).
- Tamaño de muestra configurado: **10 000** por distribución.

| Distribución | Parámetros | Tipo | Media teórica | Varianza teórica | Desv. estándar teórica |
|---|---|---|---|---|---|
| Uniforme | a = 2, b = 8 | Continua | 5.000000 | 3.000000 | 1.732051 |
| Beta | α = 2, β = 5 | Continua | 0.285714 | 0.025510 | 0.159719 |
| Erlang | k = 4, λ = 2 | Continua | 2.000000 | 1.000000 | 1.000000 |
| Triangular | a = 1, c = 4, b = 9 | Continua | 4.666667 | 2.722222 | 1.649916 |
| Exponencial | λ = 0.5 | Continua | 2.000000 | 4.000000 | 2.000000 |
| Gamma | α = 3.5, θ = 1.2 | Continua | 4.200000 | 5.040000 | 2.244994 |
| Poisson | λ = 4 | Discreta | 4.000000 | 4.000000 | 2.000000 |
| Johnson SU | a = -0.5, b = 1.2, loc = 0, scale = 1 | Continua | 0.606848 | 1.874416 | 1.369093 |
| Normal | μ = 50, σ = 8 | Continua | 50.000000 | 64.000000 | 8.000000 |

> **Corrección al enunciado (Triangular):** con a = 1, c = 4, b = 9 la fórmula (a² + b² + c² − ab − ac − bc)/18 da 49/18 ≈ 2.722222, no 26/9 ≈ 2.888889. El programa usa 49/18, valor que coincide con `scipy.stats.triang`.

> **Johnson SU:** se usa `scipy.stats.johnsonsu(a, b, loc, scale)` (en ese orden) con Z = a + b·asinh((X − loc)/scale) ~ N(0, 1); a controla la asimetría (a < 0: cola a la derecha) y b el peso de las colas (b menor: colas más pesadas).

## 5. Metodología

1. Se generaron muestras de cada distribución con `numpy.random.default_rng([semilla, id])`.
2. Se calcularon la media x̄ = Σxᵢ/n, la varianza muestral insesgada s² = Σ(xᵢ − x̄)²/(n − 1) (`ddof = 1`) y la desviación s = √s².
3. Se compararon con E[X] y Var(X) teóricas (fórmulas verificadas con SciPy), con error absoluto y porcentual (este último no se calcula si el valor teórico es 0).
4. Para juzgar si una diferencia es grande se usa el error estándar: EE(x̄) = σ/√n y EE(s²) = σ²·√(γ2/n + 2/(n − 1)), con γ2 = curtosis en exceso. |z| ≤ 2 indica una diferencia compatible con el azar.
5. Se repitió la generación con n = 100, 1 000, 10 000, 100 000 para observar la convergencia.

### 5.1 Métodos de generación

| Distribución | Categoría | Detalle |
|---|---|---|
| Uniforme | Transformada inversa | F(x) = (x − a)/(b − a)  ⇒  X = a + (b − a)·U,  U ~ U(0, 1) |
| Beta | Aceptación-rechazo | propuesta Uniforme(0, 1); aceptar Y si U ≤ f(Y)/M |
| Erlang | Generación directa | Convolución de k exponenciales: X = −(1/λ)·Σ ln(1 − Uᵢ), i = 1…k |
| Triangular | Transformada inversa | Fc = (c − a)/(b − a); si U < Fc: X = a + √(U(b − a)(c − a)), si no: X = b − √((1 − U)(b − a)(b − c)) |
| Exponencial | Transformada inversa | F(x) = 1 − e^(−λx)  ⇒  X = −ln(1 − U)/λ,  U ~ U(0, 1) |
| Gamma | Aceptación-rechazo | propuesta Erlang(k = 3, escala s = 1.4); aceptar Y si U ≤ f(Y)/(M·g(Y)) |
| Poisson | Aceptación-rechazo | propuesta Geométrica(p = 1/(1 + λ)) en {0, 1, 2, ...}; aceptar Y si U ≤ P(X=Y)/(M·g(Y)) |
| Johnson SU | Generación directa | scipy.stats.johnsonsu.rvs(a, b, loc, scale); equivale a X = loc + scale·sinh((Z − a)/b), Z ~ N(0, 1) |
| Normal | Generación directa | Box-Muller: Z = √(−2 ln U1)·cos(2πU2),  X = μ + σZ |

### 5.2 Algoritmo de aceptación-rechazo

1. Definir la densidad (o masa) objetivo f(x).
2. Elegir una propuesta g(x) fácil de generar.
3. Encontrar M tal que f(x) ≤ M·g(x) en todo el soporte.
4. Generar Y ~ g(x).
5. Generar U ~ U(0, 1).
6. Aceptar Y si U ≤ f(Y)/(M·g(Y)); si no, rechazarlo.
7. Repetir hasta obtener n muestras.

Cada candidato se acepta con probabilidad 1/M (eficiencia teórica). Tasa experimental = aceptados/candidatos × 100. El programa detiene la ejecución si encuentra f(Y)/(M·g(Y)) > 1.

**Beta** — propuesta: Uniforme(0, 1), g(x) = 1; M = 2.457600; eficiencia teórica 1/M = 40.6901 %.

*Validez de M:* g(x) = 1, así que f(x)/g(x) = f(x). Con α, β ≥ 1, f es continua y unimodal en [0, 1]; su único máximo está en la moda x* = (α − 1)/(α + β − 2) = 0.200000. Por lo tanto f(x) ≤ f(x*) = M = 2.457600 para todo x ∈ [0, 1].

**Gamma** — propuesta: Erlang(k = 3, escala s = 1.4) por convolución; M = 1.084379; eficiencia teórica 1/M = 92.2187 %.

*Validez de M:* h(x) = f(x)/g(x) = C·x^(α−k)·e^(−x(1/θ − 1/s)) con α − k = 0.5 > 0 y 1/θ − 1/s = 0.119048 > 0. h(0) = 0, h(x) → 0 si x → ∞ y h'(x) = 0 solo en x* = (α − k)/(1/θ − 1/s) = 4.200000; por lo tanto M = h(x*) = 1.084379 es el máximo global y f(x) ≤ M·g(x) para todo x > 0.

**Poisson** — propuesta: Geométrica(p = 0.2) en {0, 1, 2, ...}; M = 2.384849; eficiencia teórica 1/M = 41.9314 %.

*Validez de M:* r(k) = P(X=k)/g(k) = (e^(−λ)/p)·c^k/k! con c = λ/(1 − p) = 5.000000. Como r(k+1)/r(k) = c/(k+1), r crece mientras k + 1 < c y decrece después; el máximo global está en k* = ⌊c⌋ = 5. Por lo tanto P(X = k) ≤ M·g(k) para todo k ≥ 0 con M = 2.384849.

## 6. Resultados

### 6.1 Comparación teórica vs experimental

| Distribución | Método de generación | n | Media teórica | Media experimental | Error absoluto media | Error % media |
|---|---|---|---|---|---|---|
| Uniforme | Transformada inversa | 10 000 | 5.000000 | 4.982730 | 0.017270 | 0.345408 |
| Beta | Aceptación-rechazo | 10 000 | 0.285714 | 0.286796 | 0.001082 | 0.378712 |
| Erlang | Generación directa | 10 000 | 2.000000 | 1.984044 | 0.015956 | 0.797792 |
| Triangular | Transformada inversa | 10 000 | 4.666667 | 4.696698 | 0.030032 | 0.643535 |
| Exponencial | Transformada inversa | 10 000 | 2.000000 | 2.019942 | 0.019942 | 0.997117 |
| Gamma | Aceptación-rechazo | 10 000 | 4.200000 | 4.187326 | 0.012674 | 0.301752 |
| Poisson | Aceptación-rechazo | 10 000 | 4.000000 | 4.004300 | 0.004300 | 0.107500 |
| Johnson SU | Generación directa | 10 000 | 0.606848 | 0.587500 | 0.019348 | 3.188356 |
| Normal | Generación directa | 10 000 | 50.000000 | 50.071436 | 0.071436 | 0.142872 |

| Distribución | Varianza teórica | Varianza experimental | Error absoluto varianza | Error % varianza | Desv. estándar teórica | Desv. estándar experimental |
|---|---|---|---|---|---|---|
| Uniforme | 3.000000 | 2.990567 | 0.009433 | 0.314441 | 1.732051 | 1.729326 |
| Beta | 0.025510 | 0.025648 | 0.000137 | 0.538601 | 0.159719 | 0.160149 |
| Erlang | 1.000000 | 0.972340 | 0.027660 | 2.766025 | 1.000000 | 0.986073 |
| Triangular | 2.722222 | 2.744036 | 0.021814 | 0.801330 | 1.649916 | 1.656513 |
| Exponencial | 4.000000 | 4.083851 | 0.083851 | 2.096277 | 2.000000 | 2.020854 |
| Gamma | 5.040000 | 5.007373 | 0.032627 | 0.647363 | 2.244994 | 2.237716 |
| Poisson | 4.000000 | 3.891471 | 0.108529 | 2.713234 | 2.000000 | 1.972681 |
| Johnson SU | 1.874416 | 1.751298 | 0.123118 | 6.568358 | 1.369093 | 1.323366 |
| Normal | 64.000000 | 64.629838 | 0.629838 | 0.984121 | 8.000000 | 8.039268 |

### 6.2 Aceptación-rechazo

| Distribución | Distribución propuesta | Constante M | Candidatos generados | Aceptados | Rechazados | Tasa experimental (%) | Eficiencia teórica 1/M (%) | Tiempo (s) |
|---|---|---|---|---|---|---|---|---|
| Beta | Uniforme(0, 1), g(x) = 1 | 2.457600 | 24 608 | 10 000 | 14 608 | 40.637191 | 40.690104 | 0.002819 |
| Gamma | Erlang(k = 3, escala s = 1.4) por convolución | 1.084379 | 10 897 | 10 000 | 897 | 91.768377 | 92.218714 | 0.001402 |
| Poisson | Geométrica(p = 0.2) en {0, 1, 2, ...} | 2.384849 | 23 787 | 10 000 | 13 787 | 42.039770 | 41.931379 | 0.001759 |

Las demás distribuciones se generan por transformada inversa o generación directa, por lo que no tienen tasa de aceptación.

### 6.3 Gráficos de las distribuciones

![Panel conjunto de las nueve distribuciones](../graphs/panel_distribuciones.png)

*Panel conjunto de las nueve distribuciones*

![Distribución Uniforme](../graphs/uniforme.png)

*Distribución Uniforme*

![Distribución Beta](../graphs/beta.png)

*Distribución Beta*

![Distribución Erlang](../graphs/erlang.png)

*Distribución Erlang*

![Distribución Triangular](../graphs/triangular.png)

*Distribución Triangular*

![Distribución Exponencial](../graphs/exponencial.png)

*Distribución Exponencial*

![Distribución Gamma](../graphs/gamma.png)

*Distribución Gamma*

![Distribución Poisson](../graphs/poisson.png)

*Distribución Poisson*

![Distribución Johnson SU](../graphs/johnson_su.png)

*Distribución Johnson SU*

![Distribución Normal](../graphs/normal.png)

*Distribución Normal*

### 6.4 Experimento con diferentes tamaños de muestra

| Distribución | n | Media teórica | Media experimental | Error % media | Varianza teórica | Varianza experimental | Error % varianza |
|---|---|---|---|---|---|---|---|
| Uniforme | 100 | 5.000000 | 4.920311 | 1.593785 | 3.000000 | 2.695237 | 10.158753 |
| Uniforme | 1 000 | 5.000000 | 4.983067 | 0.338659 | 3.000000 | 3.060800 | 2.026656 |
| Uniforme | 10 000 | 5.000000 | 4.982730 | 0.345408 | 3.000000 | 2.990567 | 0.314441 |
| Uniforme | 100 000 | 5.000000 | 5.003750 | 0.074992 | 3.000000 | 2.996795 | 0.106833 |
| Beta | 100 | 0.285714 | 0.278887 | 2.389597 | 0.025510 | 0.025605 | 0.372998 |
| Beta | 1 000 | 0.285714 | 0.282713 | 1.050539 | 0.025510 | 0.025660 | 0.587726 |
| Beta | 10 000 | 0.285714 | 0.286796 | 0.378712 | 0.025510 | 0.025648 | 0.538601 |
| Beta | 100 000 | 0.285714 | 0.286314 | 0.209784 | 0.025510 | 0.025737 | 0.887587 |
| Erlang | 100 | 2.000000 | 2.009061 | 0.453065 | 1.000000 | 1.083576 | 8.357589 |
| Erlang | 1 000 | 2.000000 | 1.949643 | 2.517841 | 1.000000 | 0.935517 | 6.448292 |
| Erlang | 10 000 | 2.000000 | 1.984044 | 0.797792 | 1.000000 | 0.972340 | 2.766025 |
| Erlang | 100 000 | 2.000000 | 1.997686 | 0.115720 | 1.000000 | 0.997007 | 0.299300 |
| Triangular | 100 | 4.666667 | 4.754898 | 1.890672 | 2.722222 | 2.555457 | 6.126082 |
| Triangular | 1 000 | 4.666667 | 4.685195 | 0.397037 | 2.722222 | 2.798492 | 2.801751 |
| Triangular | 10 000 | 4.666667 | 4.696698 | 0.643535 | 2.722222 | 2.744036 | 0.801330 |
| Triangular | 100 000 | 4.666667 | 4.668290 | 0.034796 | 2.722222 | 2.714338 | 0.289628 |
| Exponencial | 100 | 2.000000 | 1.829740 | 8.512987 | 4.000000 | 3.524116 | 11.897089 |
| Exponencial | 1 000 | 2.000000 | 2.005570 | 0.278510 | 4.000000 | 4.185358 | 4.633959 |
| Exponencial | 10 000 | 2.000000 | 2.019942 | 0.997117 | 4.000000 | 4.083851 | 2.096277 |
| Exponencial | 100 000 | 2.000000 | 2.003148 | 0.157407 | 4.000000 | 4.004761 | 0.119023 |
| Gamma | 100 | 4.200000 | 3.996381 | 4.848072 | 5.040000 | 4.868060 | 3.411512 |
| Gamma | 1 000 | 4.200000 | 4.129303 | 1.683266 | 5.040000 | 5.315203 | 5.460383 |
| Gamma | 10 000 | 4.200000 | 4.187326 | 0.301752 | 5.040000 | 5.007373 | 0.647363 |
| Gamma | 100 000 | 4.200000 | 4.207512 | 0.178852 | 5.040000 | 5.057482 | 0.346870 |
| Poisson | 100 | 4.000000 | 3.830000 | 4.250000 | 4.000000 | 3.132424 | 21.689394 |
| Poisson | 1 000 | 4.000000 | 4.047000 | 1.175000 | 4.000000 | 4.188980 | 4.724499 |
| Poisson | 10 000 | 4.000000 | 4.004300 | 0.107500 | 4.000000 | 3.891471 | 2.713234 |
| Poisson | 100 000 | 4.000000 | 3.996580 | 0.085500 | 4.000000 | 3.935988 | 1.600308 |
| Johnson SU | 100 | 0.606848 | 0.625889 | 3.137766 | 1.874416 | 1.622879 | 13.419495 |
| Johnson SU | 1 000 | 0.606848 | 0.569885 | 6.090968 | 1.874416 | 1.592386 | 15.046313 |
| Johnson SU | 10 000 | 0.606848 | 0.587500 | 3.188356 | 1.874416 | 1.751298 | 6.568358 |
| Johnson SU | 100 000 | 0.606848 | 0.605804 | 0.172061 | 1.874416 | 1.868351 | 0.323568 |
| Normal | 100 | 50.000000 | 49.702098 | 0.595804 | 64.000000 | 90.263164 | 41.036193 |
| Normal | 1 000 | 50.000000 | 50.299680 | 0.599360 | 64.000000 | 66.846019 | 4.446905 |
| Normal | 10 000 | 50.000000 | 50.071436 | 0.142872 | 64.000000 | 64.629838 | 0.984121 |
| Normal | 100 000 | 50.000000 | 50.004157 | 0.008315 | 64.000000 | 63.839533 | 0.250729 |

![Convergencia de la media](../graphs/convergencia_media.png)

*Convergencia de la media*

![Convergencia de la varianza](../graphs/convergencia_varianza.png)

*Convergencia de la varianza*

![Error relativo frente a n](../graphs/convergencia_error_relativo.png)

*Error relativo frente a n*

## 7. Interpretación

- Media: la mayor diferencia relativa es la de Johnson SU (3.1884 %) y la menor la de Poisson (0.1075 %).
- Varianza: la mayor diferencia relativa es la de Johnson SU (6.5684 %) y la menor la de Uniforme (0.3144 %).
- 9 de 9 medias experimentales están a menos de 2 errores estándar de su valor teórico: esas diferencias son compatibles con la fluctuación aleatoria de una muestra finita.
- 9 de 9 varianzas experimentales están a menos de 2 errores estándar de su valor teórico: esas diferencias son compatibles con la fluctuación aleatoria de una muestra finita.
- La varianza más difícil de estimar es la de Johnson SU: su curtosis en exceso γ2 = 16.8693 hace que el error estándar de s² sea 4.34 % de la varianza teórica (en una normal sería 1.41 %).
- Ningún valor experimental tiene por qué coincidir exactamente con el teórico: la diferencia depende del tamaño de la muestra y de la semilla usada.

**Tamaños de muestra.**

- Ley de los grandes números: cuando n crece, la media muestral x̄ converge a E[X] y la varianza muestral s² converge a Var(X). El error típico de la media es σ/√n, de modo que al pasar de n = 100 a n = 100 000 se espera un error unas 32 veces menor.
- Error relativo promedio de la media (9 distribuciones): n = 100: 3.0746 %, n = 1 000: 1.5701 %, n = 10 000: 0.7670 %, n = 100 000: 0.1153 %.
- Error relativo promedio de la varianza (9 distribuciones): n = 100: 12.9410 %, n = 1 000: 5.1307 %, n = 10 000: 1.9366 %, n = 100 000: 0.4693 %.
- Con n = 100 000 el error absoluto de la media es menor que con n = 100 en 9 de 9 distribuciones, y el de la varianza en 8 de 9.
- La disminución es una tendencia, no una garantía en cada paso: cada tamaño es una muestra aleatoria distinta, por lo que entre dos tamaños consecutivos el error puede subir.

## 8. Aplicaciones en Computación

> La elección de una distribución depende de los datos y del fenómeno estudiado: estas aplicaciones son supuestos razonables que deben validarse con datos reales y pruebas de bondad de ajuste antes de usarse en un estudio.

### Uniforme: Selección aleatoria de puertos o direcciones en un rango permitido

- **Fenómeno:** Un simulador de red asigna puertos efímeros o direcciones de un bloque sin preferir ningún valor, o un balanceador elige un instante de reintento dentro de una ventana.
- **Por qué esta distribución:** Cuando solo se conocen los límites y no hay razón para que un valor sea más probable que otro, la uniforme representa esa ausencia de preferencia.
- **Variable aleatoria:** X = valor elegido (puerto, dirección o instante) dentro del intervalo.
- **Parámetros:** a = límite inferior del rango; b = límite superior.

### Beta: Proporción de utilización de un recurso o tasa de éxito

- **Fenómeno:** Fracción del tiempo que una CPU está ocupada en un intervalo, o proporción de pruebas automáticas que pasan en cada ejecución de integración continua.
- **Por qué esta distribución:** La Beta está definida en [0, 1], el rango natural de una proporción, y con α y β puede tomar formas simétricas o asimétricas. Con α = 2, β = 5 se concentra en valores bajos.
- **Variable aleatoria:** X = proporción observada (0 = nada, 1 = todo).
- **Parámetros:** α y β controlan la forma: α/(α + β) es la proporción media; cuanto mayor es α + β, menos dispersión.

### Erlang: Tiempo de servicio con varias etapas exponenciales

- **Fenómeno:** Una solicitud web que atraviesa k etapas en serie (autenticación, consulta, procesamiento, respuesta), cada una con duración exponencial de la misma tasa.
- **Por qué esta distribución:** La suma de k exponenciales independientes con tasa λ es exactamente una Erlang(k, λ); es menos variable que una sola exponencial con la misma media.
- **Variable aleatoria:** X = tiempo total de servicio de la solicitud.
- **Parámetros:** k = número de etapas (entero); λ = tasa de cada etapa (1/λ = duración media de una etapa).

### Triangular: Estimación de la duración de una tarea de desarrollo

- **Fenómeno:** Planificación de un sprint cuando el equipo solo puede dar una duración mínima, una máxima y una más probable para cada tarea (como en PERT).
- **Por qué esta distribución:** Con pocos datos, la triangular usa directamente esas tres estimaciones y permite asimetría (retrasos más largos que adelantos).
- **Variable aleatoria:** X = duración real de la tarea (por ejemplo, en días).
- **Parámetros:** a = duración mínima; c = duración más probable (moda); b = duración máxima.

### Exponencial: Tiempo entre llegadas de solicitudes a un servidor

- **Fenómeno:** Llegadas de peticiones HTTP a un servidor cuando provienen de muchos usuarios independientes (proceso de Poisson).
- **Por qué esta distribución:** Si el número de llegadas en un intervalo es Poisson, el tiempo entre llegadas es exponencial; además no tiene memoria, propiedad usada en las colas M/M/1.
- **Variable aleatoria:** X = tiempo entre dos solicitudes consecutivas.
- **Parámetros:** λ = tasa de llegadas (solicitudes por unidad de tiempo); 1/λ = tiempo medio entre llegadas.

### Gamma: Duración acumulada de procesos o tiempos de servicio

- **Fenómeno:** Tiempo total de ejecución de trabajos por lotes o de una transferencia formada por varias fases, cuando el comportamiento observado no corresponde a un número entero de etapas.
- **Por qué esta distribución:** La Gamma generaliza la Erlang a forma real α, lo que permite ajustar mejor datos positivos y asimétricos a la derecha.
- **Variable aleatoria:** X = duración total del proceso.
- **Parámetros:** α = forma (controla la asimetría); θ = escala (unidad de tiempo); media αθ.

### Poisson: Cantidad de solicitudes, eventos o errores en un intervalo

- **Fenómeno:** Número de peticiones por segundo a una API, de errores registrados por hora en un servidor o de paquetes que llegan a un router en un milisegundo.
- **Por qué esta distribución:** Cuenta eventos que ocurren de forma independiente a una tasa media constante; es la base de la teoría de colas para dimensionar servidores.
- **Variable aleatoria:** X = número de eventos en el intervalo (0, 1, 2, ...).
- **Parámetros:** λ = número medio de eventos por intervalo (también es la varianza).

### Johnson SU: Tiempos de respuesta con asimetría y colas pesadas

- **Fenómeno:** Latencias de un servicio en la nube donde la mayoría de las respuestas son rápidas pero aparecen valores extremos ocasionales (cola larga).
- **Por qué esta distribución:** La Johnson SU transforma una normal y, con sus cuatro parámetros, ajusta asimetría y curtosis que una normal no puede representar.
- **Variable aleatoria:** X = tiempo de respuesta (o su desviación respecto a un valor de referencia).
- **Parámetros:** a = controla la asimetría (a < 0: cola a la derecha); b = controla el peso de las colas (b menor, colas más pesadas); loc = desplazamiento; scale = escala.

### Normal: Errores de medición y variaciones de rendimiento

- **Fenómeno:** Variaciones del tiempo de ejecución de un benchmark repetido muchas veces, o error de un sensor que envía datos a un sistema IoT.
- **Por qué esta distribución:** Cuando el resultado es la suma de muchos efectos pequeños e independientes, el teorema del límite central justifica la normal.
- **Variable aleatoria:** X = valor medido (por ejemplo, tiempo de ejecución en ms).
- **Parámetros:** μ = valor medio; σ = desviación estándar (dispersión de las mediciones).

## 9. Conclusiones

1. Se generaron 90 000 observaciones de 9 distribuciones con la semilla 42; volver a ejecutar con la misma semilla reproduce los mismos valores.
2. Los valores experimentales se aproximan a los teóricos sin coincidir exactamente: el mayor error relativo de la media fue 3.1884 % (Johnson SU) y el de la varianza 6.5684 % (Johnson SU). 9 de 9 medias y 9 de 9 varianzas quedaron dentro de ±2 errores estándar.
3. En aceptación-rechazo la tasa experimental se acercó a la eficiencia teórica (Beta: 40.6372 % frente a 1/M = 40.6901 %; Gamma: 91.7684 % frente a 1/M = 92.2187 %; Poisson: 42.0398 % frente a 1/M = 41.9314 %). La eficiencia depende de qué tan parecida es la propuesta a la objetivo: no es 50 % en general.
4. Al aumentar n el error relativo promedio de la media pasó de 3.0746 % (n = 100) a 0.1153 % (n = 100 000), como predice la ley de los grandes números (error típico ∝ 1/√n).
5. Gamma y Erlang comparten la misma familia, pero solo la Erlang (forma entera) se puede generar por convolución; la Gamma de forma 3.5 se generó por aceptación-rechazo con una propuesta Erlang. Poisson, al ser discreta, se representó con barras y su función de masa, no con una curva de densidad.
6. Las distribuciones con colas pesadas (Johnson SU) necesitan muestras más grandes para estimar su varianza con la misma precisión. La elección de una distribución para un sistema real debe basarse en datos y pruebas de bondad de ajuste.

## Anexo A. Preguntas de control

**1. ¿Cuál es la diferencia entre una función de densidad de probabilidad y una función de distribución acumulada?**

La función de densidad f(x) describe cómo se reparte la probabilidad alrededor de cada valor de una variable continua. f(x) no es una probabilidad (puede ser mayor que 1): la probabilidad se obtiene como área, P(a ≤ X ≤ b) = ∫ f(x) dx entre a y b. La función de distribución acumulada F(x) = P(X ≤ x) sí es una probabilidad: crece de 0 a 1 y acumula el área de la densidad hasta x, es decir, F(x) = ∫ f(t) dt desde −∞ hasta x y f(x) = F'(x). En el método de la transformada inversa se usa F: X = F⁻¹(U).

**2. ¿Qué representa la esperanza matemática de una variable aleatoria?**

Es el valor promedio que se obtendría a largo plazo si el experimento se repitiera infinitas veces; es el 'centro de masa' de la distribución. Se calcula como E[X] = Σ x·P(X = x) en el caso discreto y E[X] = ∫ x·f(x) dx en el continuo. No tiene que ser un valor posible: en un dado E[X] = 3.5.

**3. ¿Qué información proporciona la varianza sobre el comportamiento de una distribución?**

Mide la dispersión de los valores alrededor de la media: Var(X) = E[(X − E[X])²]. Una varianza pequeña indica valores concentrados cerca de la media; una grande, valores muy variables. Como está en unidades al cuadrado, se interpreta mejor su raíz, la desviación estándar σ. En Computación, por ejemplo, dos servidores con el mismo tiempo medio de respuesta pueden ser muy distintos si uno tiene mucha más varianza.

**4. ¿Cuál es la diferencia entre una variable aleatoria discreta y una continua?**

Una variable discreta toma un número finito o numerable de valores aislados (0, 1, 2, ...), por ejemplo el número de solicitudes por segundo (Poisson); se describe con una función de masa P(X = k). Una continua toma cualquier valor de un intervalo, por ejemplo un tiempo de respuesta (Exponencial, Normal); se describe con una densidad f(x) y la probabilidad de un valor exacto es 0. Por eso Poisson se grafica con barras o puntos y no con una curva.

**5. ¿Qué diferencia existe entre la media teórica y la media experimental?**

La media teórica E[X] es una propiedad fija de la distribución, calculada con su fórmula (por ejemplo, E[X] = 1/λ en la exponencial). La media experimental x̄ = Σxᵢ/n se calcula con los datos generados y es una variable aleatoria: cambia con la semilla y con n. x̄ es un estimador de E[X]; es insesgado (en promedio acierta) pero en cada experimento tiene un error del orden de σ/√n.

**6. ¿Por qué los resultados obtenidos mediante generación aleatoria no coinciden exactamente con los valores teóricos?**

Porque una muestra finita es solo una parte de todos los resultados posibles: el azar hace que unos valores aparezcan un poco más y otros un poco menos de lo esperado (error de muestreo). Además, los números son pseudoaleatorios y los cálculos usan aritmética de punto flotante, aunque estos efectos son mucho menores. La diferencia esperada de la media es del orden del error estándar σ/√n, que nunca es cero con n finito.

**7. ¿Qué sucede con la precisión de las estimaciones estadísticas cuando aumenta el número de muestras?**

Mejora. Por la ley de los grandes números, x̄ y s² se acercan a E[X] y Var(X) cuando n crece. El error estándar de la media es σ/√n: para reducir el error a la mitad hay que multiplicar n por 4, y para ganar un decimal de precisión, por 100. La mejora es en tendencia: con un n mayor el error es más pequeño en promedio, aunque en una corrida particular puede no serlo.

**8. ¿En qué situaciones reales de Computación se puede utilizar la distribución de Poisson?**

Para contar eventos independientes que ocurren a una tasa media constante en un intervalo: solicitudes por segundo a un servidor web o API, paquetes que llegan a un router, errores registrados por hora, correos recibidos por minuto, fallos de disco por mes en un centro de datos o transacciones por segundo en una base de datos. Es la base de los modelos de colas (M/M/1) usados para dimensionar servidores, siempre que los datos confirmen independencia y tasa aproximadamente constante.

**9. ¿Qué ventajas ofrece la distribución normal en el modelado de fenómenos aleatorios?**

Por el teorema del límite central, la suma o el promedio de muchos efectos independientes tiende a ser normal, por eso aparece en errores de medición y en promedios de rendimiento. Queda totalmente descrita por μ y σ, es simétrica, tiene propiedades conocidas (≈68 %, 95 % y 99.7 % de los datos dentro de 1, 2 y 3σ) y es la base de intervalos de confianza y pruebas de hipótesis. Su limitación: no sirve para variables siempre positivas o muy asimétricas, como tiempos de espera.

**10. ¿Por qué no todas las distribuciones de probabilidad son apropiadas para representar cualquier fenómeno?**

Porque cada distribución tiene supuestos propios: su soporte (la Beta solo vale en [0, 1], la Exponencial solo en valores positivos), si es discreta o continua, su forma (simétrica o asimétrica), el peso de sus colas y el mecanismo que la origina (Poisson supone eventos independientes a tasa constante). Usar una distribución cuyos supuestos no se cumplen da resultados de simulación engañosos, por ejemplo subestimar tiempos de espera extremos. Por eso hay que elegirla según el fenómeno y validarla con datos y pruebas de bondad de ajuste.

## Anexo B. Archivos generados

- Gráficos: `outputs/graphs/`
- Tablas CSV y Excel: `outputs/tables/`
- Informe: `outputs/reports/informe_practica10.md`
