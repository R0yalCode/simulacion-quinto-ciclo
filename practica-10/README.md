# Análisis y generación computacional de distribuciones de probabilidad

Práctica 10 de **Simulación** (Universidad Nacional de Loja, FEIRNNR, Computación, quinto ciclo). Unidad 2: generación de números pseudoaleatorios y de variables aleatorias.

El programa genera **10 000 muestras de cada una de nueve distribuciones** (90 000 observaciones) con una semilla fija. Calcula media, varianza y desviación estándar, las compara con los valores teóricos y dibuja histogramas junto a la densidad (o la función de masa) teórica. También estudia cómo mejoran las estimaciones al aumentar el tamaño de muestra.

Las variables se generan con tres familias de métodos, tres distribuciones por cada una:

```
Transformada inversa:  X = F⁻¹(U)                         Uniforme, Exponencial, Triangular
Generación directa:    convolución, Box-Muller, SciPy      Erlang, Normal, Johnson SU
Aceptación-rechazo:    aceptar Y ~ g si U ≤ f(Y)/(M·g(Y))  Beta, Gamma, Poisson
```

El proyecto sigue el patrón **MVC**, con un menú interactivo en la terminal.

---

### Qué hace la simulación

1. Genera las muestras con `numpy.random.default_rng([semilla, id_distribución])`, un flujo independiente por distribución.
2. Ejecuta aceptación-rechazo para Beta, Gamma y Poisson. Registra candidatos, aceptados, rechazados, tasa experimental, eficiencia teórica 1/M y tiempo.
3. Calcula x̄ = Σxᵢ/n, s² = Σ(xᵢ − x̄)²/(n − 1) (`ddof = 1`) y s = √s², y los compara con E[X] y Var(X).
4. Interpreta automáticamente las diferencias usando el error estándar, sin afirmar coincidencias exactas.
5. Genera nueve gráficos individuales y un panel conjunto de 3 × 3.
6. Repite con n = 100, 1 000, 10 000 y 100 000 para mostrar la ley de los grandes números.
7. Exporta CSV, un Excel con cinco hojas y un informe en Markdown.

## Tecnologías utilizadas

| Tecnología | Versión | Uso |
|---|---|---|
| Python | 3.10 o superior (probado con 3.13.5) | Lenguaje del proyecto |
| NumPy | 1.24 o superior (probado con 2.5.5) | Generador `default_rng`, transformaciones y cálculos vectorizados |
| SciPy | 1.10 o superior (probado con 1.18.1) | Densidades, funciones de masa, momentos teóricos, Johnson SU y pruebas KS/Chi-cuadrado |
| Matplotlib | 3.6 o superior (probado con 3.11.2) | Histogramas, densidades y gráficos de convergencia |
| pandas | 2.0 o superior (probado con 3.1.2) | Tablas de resultados y exportación a CSV |
| openpyxl | 3.1 o superior (probado con 3.1.5) | Exportación a Excel con formato |
| pytest | 7.0 o superior (probado con 9.2.0) | Pruebas automatizadas (también corren con `unittest`) |

## Instalación de dependencias y configuración del entorno (Ubuntu)

1. Instalar Python, el módulo de entornos virtuales y Tkinter (Tkinter hace falta para que Matplotlib abra ventanas):

   ```bash
   sudo apt install python3 python3-venv python3-tk
   ```

   Si `python3 -m venv` responde que *ensurepip is not available*, instala el paquete de tu versión, por ejemplo `sudo apt install python3.13-venv`.

2. Crear el entorno virtual e instalar las dependencias:

   ```bash
   cd Simulacion_DistribucionesDeProbabilidad
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

## Ejecución

Desde la carpeta `Simulacion_DistribucionesDeProbabilidad`, con el entorno activado:

```bash
python3 main.py
```

| Opción de línea de comandos | Efecto | Ejemplo |
|---|---|---|
| *(sin opciones)* | Abre el menú interactivo | `python3 main.py` |
| `--completa` | Ejecuta la simulación completa (opción 11) y termina | `python3 main.py --completa` |
| `--semilla N` | Cambia la semilla (por defecto 42) | `python3 main.py --semilla 2026` |
| `--muestras N` | Muestras por distribución, de 10 a 1 000 000 (por defecto 10 000) | `python3 main.py --muestras 50000` |

En VS Code: abrir la carpeta `Simulacion_DistribucionesDeProbabilidad`, elegir el intérprete `.venv/bin/python` y ejecutar `main.py` en la terminal integrada.

### Uso del menú

```
=====================================================
       PRÁCTICA 10 - SIMULACIÓN COMPUTACIONAL
       ANÁLISIS DE DISTRIBUCIONES DE PROBABILIDAD
       UNIVERSIDAD NACIONAL DE LOJA
       CARRERA DE COMPUTACIÓN
=====================================================
 Semilla: 42 | n por distribución: 10 000 | Muestras válidas: 9/9
```

| Opción | Qué hace |
|---|---|
| 1 | Genera las nueve distribuciones. Si ya hay muestras válidas (misma semilla, parámetros y n), pregunta antes de regenerarlas |
| 2 | Genera una sola distribución con el tamaño de muestra que se indique |
| 3 | Aceptación-rechazo de Beta, Gamma, Poisson o las tres: propuesta, M, demostración, verificación numérica y registro |
| 4 | Medidas experimentales y teóricas, o el **experimento con 100, 1 000, 10 000 y 100 000 muestras** |
| 5 | Tabla teórica vs experimental (6 decimales) e interpretación automática |
| 6 | Guarda los nueve PNG y el panel conjunto; ofrece mostrar el panel |
| 7 | Muestra en una ventana un gráfico individual, el panel 3 × 3 o los gráficos de convergencia |
| 8 | Aplicaciones de cada distribución en Computación |
| 9 | Exporta los CSV y el Excel |
| 10 | Genera el informe Markdown completo |
| 11 | Ejecuta todo automáticamente: muestras, A-R, estadísticas, comparación, gráficos, convergencia, exportación e informe |
| 12 | Parámetros, fórmulas, método de generación y valores teóricos |
| 13 | Preguntas de control con sus respuestas |
| 14 | Cambia el tamaño de muestra o la semilla, o restaura 10 000 y 42 |
| 15 | Salir |

- **Entradas incorrectas:** se rechazan con un mensaje y el menú sigue funcionando. `0` vuelve al menú principal desde cualquier submenú.
- **Muestras guardadas:** se guardan en `data/results/` y se recuperan al volver a abrir el programa si la semilla y los parámetros coinciden.
- **Parámetros:** se cambian en `config/settings.py` (`DISTRIBUTION_PARAMETERS`). Los valores inválidos producen un error controlado.

## Pruebas

```bash
python3 -m pytest -v
```

```bash
python3 -m unittest discover -s tests -v
```

Son **66 pruebas** en cuatro archivos:

| Archivo | Qué comprueba |
|---|---|
| `test_distributions.py` | Tamaño exacto, soporte, Poisson entera y no negativa, reproducibilidad con la semilla, parámetros inválidos, fórmulas contra SciPy (incluida la Triangular 49/18), ajuste KS/Chi-cuadrado, Johnson SU → N(0, 1), Erlang ≠ Gamma |
| `test_statistics.py` | x̄, s² con n − 1, error porcentual sin dividir entre 0, medias y varianzas dentro de 4 y 5 errores estándar, tabla comparativa, convergencia |
| `test_acceptance_rejection.py` | M analítica, f ≤ M·g en todo el soporte, detección de una M inválida, contadores, tasa ≈ 1/M, muestras aceptadas con la distribución correcta |
| `test_outputs.py` | Los 9 PNG y el panel, CSV, Excel con sus 5 hojas, secciones del informe, sesión guardada y menú con entradas simuladas |

**Criterio de tolerancia.** No se exige igualdad exacta. Para la media se acepta |x̄ − E[X]| ≤ 4·σ/√n. Para la varianza, |s² − Var(X)| ≤ 5·EE(s²), con EE(s²) = σ²·√(γ2/n + 2/(n − 1)). Superar 4 errores estándar por azar tiene probabilidad de aproximadamente 6·10⁻⁵, así que un fallo indicaría un error real. Para la varianza se deja más margen porque las distribuciones de cola pesada (Johnson SU) convergen más despacio.

## Estructura del proyecto

```
APE10/
├── README.md
├── Informe/                                   Informe de la práctica
└── Simulacion_DistribucionesDeProbabilidad/
    ├── main.py                                Punto de entrada (menú o --completa)
    ├── requirements.txt
    ├── config/
    │   └── settings.py                        Semilla, n, parámetros de las 9 distribuciones y rutas
    ├── models/                                MODELO
    │   ├── distribution_base.py               Clase base: validación, generate(), soporte, fórmulas
    │   ├── uniform_model.py                   Transformada inversa
    │   ├── exponential_model.py               Transformada inversa
    │   ├── triangular_model.py                Transformada inversa por tramos
    │   ├── erlang_model.py                    Convolución de k exponenciales
    │   ├── normal_model.py                    Box-Muller
    │   ├── johnson_model.py                   scipy.stats.johnsonsu (parametrización documentada)
    │   ├── beta_model.py                      A-R con propuesta Uniforme(0, 1)
    │   ├── gamma_model.py                     A-R con propuesta Erlang(3; 1.4)
    │   ├── poisson_model.py                   A-R discreto con propuesta geométrica
    │   ├── acceptance_rejection.py            Algoritmo genérico, envolvente y registro
    │   ├── statistics_model.py                x̄, s², s, errores y errores estándar
    │   ├── applications_model.py              Aplicaciones en Computación
    │   └── control_questions_model.py         Preguntas de control
    ├── views/                                 VISTA
    │   ├── terminal_view.py                   Menú, lectura validada y mensajes
    │   ├── table_view.py                      Tablas en terminal y Markdown
    │   └── graph_view.py                      Gráficos con Matplotlib
    ├── controllers/                           CONTROLADOR
    │   ├── menu_controller.py                 Opciones del menú
    │   ├── simulation_controller.py           Generación y validez de las muestras
    │   ├── statistics_controller.py           Estadísticas, comparación y convergencia
    │   ├── graph_controller.py                Guardar y mostrar gráficos
    │   └── report_controller.py               CSV, Excel e informe Markdown
    ├── services/                              SERVICIOS compartidos
    │   ├── random_service.py                  default_rng con un flujo por distribución
    │   ├── comparison_service.py              Tablas, interpretación y experimento de tamaños
    │   └── export_service.py                  CSV, Excel y sesión guardada
    ├── tests/                                 66 pruebas
    ├── data/results/                          Muestras de la última sesión (.npz + .json)
    └── outputs/
        ├── graphs/                            uniforme.png … normal.png, panel y convergencia
        ├── tables/                            CSV y resultados_practica10.xlsx
        └── reports/                           informe_practica10.md
```

`menu_controller.py` no estaba en la estructura propuesta. Se agregó para que `main.py` solo arranque la aplicación y la lógica del menú quede en la capa de control.

## Distribuciones, modelos y parámetros

| Distribución | Parámetros | Densidad / masa | E[X] | Var(X) | Teórico |
|---|---|---|---|---|---|
| Uniforme | a = 2, b = 8 | 1/(b − a) | (a + b)/2 | (b − a)²/12 | 5 · 3 |
| Beta | α = 2, β = 5 | x^(α−1)(1 − x)^(β−1)/B(α, β) | α/(α + β) | αβ/[(α + β)²(α + β + 1)] | 2/7 · 10/392 |
| Erlang | k = 4, λ = 2 | λᵏx^(k−1)e^(−λx)/(k − 1)! | k/λ | k/λ² | 2 · 1 |
| Triangular | a = 1, c = 4, b = 9 | por tramos | (a + b + c)/3 | (a² + b² + c² − ab − ac − bc)/18 | 14/3 · **49/18** |
| Exponencial | λ = 0.5 | λe^(−λx) | 1/λ | 1/λ² | 2 · 4 |
| Gamma | α = 3.5, θ = 1.2 | x^(α−1)e^(−x/θ)/[Γ(α)θ^α] | αθ | αθ² | 4.2 · 5.04 |
| Poisson | λ = 4 | e^(−λ)λᵏ/k! | λ | λ | 4 · 4 |
| Johnson SU | a = −0.5, b = 1.2, loc = 0, scale = 1 | Z = a + b·asinh((X − loc)/scale) ~ N(0, 1) | loc − scale·e^(1/(2b²))·sinh(a/b) | (scale²/2)(e^(1/b²) − 1)(e^(1/b²)cosh(2a/b) + 1) | 0.606848 · 1.874416 |
| Normal | μ = 50, σ = 8 | e^(−(x−μ)²/(2σ²))/(σ√(2π)) | μ | σ² | 50 · 64 |

- **Triangular:** el enunciado indica una varianza de 26/9, pero su propia fórmula da (1 + 81 + 16 − 9 − 4 − 36)/18 = **49/18 ≈ 2.722222**, igual que `scipy.stats.triang`. El programa usa 49/18.
- **Johnson SU:** SciPy recibe los parámetros en el orden `johnsonsu(a, b, loc, scale)`, con b > 0 y scale > 0. Es la familia *unbounded*, distinta de SB (acotada) y SL (lognormal).
- **Erlang y Gamma:** la Erlang es una Gamma de forma **entera**. Por eso se puede generar sumando k exponenciales. La Gamma de esta práctica tiene forma 3.5, no se puede generar por convolución, y se genera con aceptación-rechazo.

## Algoritmo de aceptación-rechazo

1. Definir la densidad objetivo f(x).
2. Elegir una propuesta g(x) fácil de generar.
3. Encontrar M tal que f(x) ≤ M·g(x) en todo el soporte.
4. Generar Y ~ g.
5. Generar U ~ U(0, 1).
6. Aceptar Y si U ≤ f(Y)/(M·g(Y)).
7. Repetir hasta tener n muestras.

Cada candidato se acepta con probabilidad 1/M. **Tasa experimental** = aceptados/candidatos × 100 y **eficiencia teórica** = 1/M.

| Distribución | Propuesta g | Por qué M es válida | M | 1/M |
|---|---|---|---|---|
| Beta(2, 5) | Uniforme(0, 1) | f es unimodal y g = 1, así que M = f(moda) = f(0.2) = 30·0.2·0.8⁴ | 2.457600 | 40.69 % |
| Gamma(3.5; 1.2) | Erlang(k = 3, escala 1.4), misma media | f/g = C·x^0.5·e^(−0.119x) vale 0 en x = 0 y tiende a 0 en ∞; su único máximo está en x* = 4.2 | 1.084379 | 92.22 % |
| Poisson(4) | Geométrica(p = 0.2) en {0, 1, …} | r(k + 1)/r(k) = 5/(k + 1): r crece hasta k = 5 y luego decrece | 2.384849 | 41.93 % |

Detalles de la implementación:

- **Lotes:** los candidatos se procesan en lotes de NumPy, pero en el mismo orden que el algoritmo uno a uno. Los candidatos sobrantes después de la n-ésima aceptación no se cuentan, así que los contadores son exactos.
- **Control de la envolvente:** si algún candidato cumple f(Y)/(M·g(Y)) > 1, el algoritmo se detiene con un error.
- **Eficiencia:** no es 50 % en general. Depende de qué tan parecida es la propuesta a la objetivo.

## Resultados (semilla 42, n = 10 000)

| Distribución | Método | Media teórica | Media exp. | Error % | Varianza teórica | Varianza exp. | Error % |
|---|---|---|---|---|---|---|---|
| Uniforme | Transformada inversa | 5.000000 | 4.982730 | 0.3454 | 3.000000 | 2.990567 | 0.3144 |
| Beta | Aceptación-rechazo | 0.285714 | 0.286796 | 0.3787 | 0.025510 | 0.025648 | 0.5386 |
| Erlang | Generación directa | 2.000000 | 1.984044 | 0.7978 | 1.000000 | 0.972340 | 2.7660 |
| Triangular | Transformada inversa | 4.666667 | 4.696698 | 0.6435 | 2.722222 | 2.744036 | 0.8013 |
| Exponencial | Transformada inversa | 2.000000 | 2.019942 | 0.9971 | 4.000000 | 4.083851 | 2.0963 |
| Gamma | Aceptación-rechazo | 4.200000 | 4.187326 | 0.3018 | 5.040000 | 5.007373 | 0.6474 |
| Poisson | Aceptación-rechazo | 4.000000 | 4.004300 | 0.1075 | 4.000000 | 3.891471 | 2.7132 |
| Johnson SU | Generación directa | 0.606848 | 0.587500 | 3.1884 | 1.874416 | 1.751298 | 6.5684 |
| Normal | Generación directa | 50.000000 | 50.071436 | 0.1429 | 64.000000 | 64.629838 | 0.9841 |

| A-R | Candidatos | Aceptados | Rechazados | Tasa experimental | Eficiencia 1/M |
|---|---|---|---|---|---|
| Beta | 24 608 | 10 000 | 14 608 | 40.6372 % | 40.6901 % |
| Gamma | 10 897 | 10 000 | 897 | 91.7684 % | 92.2187 % |
| Poisson | 23 787 | 10 000 | 13 787 | 42.0398 % | 41.9314 % |

- **Medias y varianzas:** las 9 medias y las 9 varianzas quedan a menos de 2 errores estándar de su valor teórico.
- **Johnson SU:** tiene las mayores diferencias relativas. Su curtosis en exceso es de 16.87 (cola pesada), así que su varianza muestral fluctúa más.
- **Tamaños de muestra:** el error relativo promedio de la media pasa de 3.07 % (n = 100) a 0.12 % (n = 100 000).

## Ubicación de los resultados

| Archivo | Contenido |
|---|---|
| `outputs/graphs/uniforme.png` … `normal.png` | Nueve gráficos individuales |
| `outputs/graphs/panel_distribuciones.png` | Panel conjunto de 3 × 3 |
| `outputs/graphs/convergencia_*.png` | Media, varianza y error relativo frente a n |
| `outputs/tables/muestras.csv` | Las 90 000 muestras, una columna por distribución |
| `outputs/tables/comparacion_teorico_experimental.csv` | Tabla comparativa completa |
| `outputs/tables/aceptacion_rechazo.csv`, `convergencia_tamanos_muestra.csv`, `parametros.csv`, `estadisticas_experimentales.csv` | Tablas auxiliares |
| `outputs/tables/resultados_practica10.xlsx` | Hojas: Resumen estadístico, Resultados experimentales (muestras), Parámetros, Aceptación-rechazo, Comparación tamaños de muestra |
| `outputs/reports/informe_practica10.md` | Informe: introducción, objetivos, modelos, parámetros, metodología, resultados, interpretación, aplicaciones, conclusiones y preguntas de control |

### Capturas

| Panel de las nueve distribuciones |
|---|
| ![Panel](Simulacion_DistribucionesDeProbabilidad/outputs/graphs/panel_distribuciones.png) |

| Convergencia de la media | Error relativo frente a n |
|---|---|
| ![Convergencia](Simulacion_DistribucionesDeProbabilidad/outputs/graphs/convergencia_media.png) | ![Error](Simulacion_DistribucionesDeProbabilidad/outputs/graphs/convergencia_error_relativo.png) |

## Limitaciones

- **Restricciones de aceptación-rechazo:** con estas propuestas se exige α, β ≥ 1 en la Beta y α ≥ 1 en la Gamma. Con valores menores la densidad no está acotada y no existe una M finita, así que el programa rechaza esos parámetros con un error controlado.
- **Johnson SU:** se genera con `scipy.stats.johnsonsu.rvs`, como pide la práctica, en lugar de un generador escrito a mano. Las pruebas verifican que la transformación devuelva una N(0, 1).
- **Dependencia de la semilla:** los resultados cambian con la semilla. Que el error disminuya al aumentar n es una tendencia, no una garantía en cada paso.
- **Ventanas de gráficos:** mostrarlas requiere un entorno gráfico (Tkinter). Sin él, el programa avisa y deja los PNG guardados.

### Autor

**Anthony Yaguana**
