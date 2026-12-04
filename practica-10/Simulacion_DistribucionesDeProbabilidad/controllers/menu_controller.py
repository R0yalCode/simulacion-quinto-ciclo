"""
Archivo: controllers/menu_controller.py

Descripción:
Controla la interacción del menú principal. Lee la opción elegida, ejecuta la operación
correspondiente en SimulationController y envía los resultados a la vista de terminal.

    1. Generar muestras de las nueve distribuciones.
    2. Generar muestras de una distribución específica.
    3. Ejecutar algoritmo de aceptación-rechazo.
    4. Calcular medidas estadísticas.
    5. Mostrar comparación teórica vs experimental.
    6. Generar los nueve gráficos.
    7. Visualizar un gráfico individual.
    8. Ejecutar simulación completa.
    9. Configurar tamaño de muestra y semilla.
   10. Salir.

Entradas:
- Opciones y números escritos por el usuario (a través de views/terminal_view.py).

Salidas:
- Tablas y mensajes en la terminal y gráficos PNG en outputs/graphs/.

Relación con otros módulos:
- Usa controllers/simulation_controller.py, views/terminal_view.py y config/settings.py.
- Lo crea y ejecuta main.py.
"""
from pathlib import Path

from config.settings import CONTROL_CASE_PARAMETERS, GUIDE_EFFICIENCY, MAX_SAMPLE_SIZE, MAX_SEED, MIN_SAMPLE_SIZE
from models.acceptance_rejection import verify_envelope
from models.distributions import BetaModel
from models.statistics_model import average_errors
from views import graph_view
from views import terminal_view as view

from .simulation_controller import CONTROL_CASE_NAME, SimulationController

EXIT_OPTION = 10
PROJECT_DIR = Path(__file__).resolve().parent.parent


def short_path(path):
    """Ruta relativa a la carpeta del proyecto (no depende del computador)."""
    try:
        return str(path.relative_to(PROJECT_DIR))
    except ValueError:
        return str(path)


class MenuController:
    def __init__(self, simulation=None):
        self.sim = simulation or SimulationController()
        # Relación número de opción → método que la ejecuta.
        self.actions = {
            1: self.generate_all, 2: self.generate_one, 3: self.acceptance_rejection,
            4: self.statistics, 5: self.comparison, 6: self.generate_graphs,
            7: self.view_graph, 8: self.full_simulation, 9: self.configuration,
        }

    # ------------------------------------------------------------ ciclo del menú
    def run(self):
        while True:
            status = (f"Semilla: {self.sim.seed} | n por distribución: {self.sim.sample_size} | "
                      f"Muestras válidas: {9 - len(self.sim.missing_keys())}/9")
            view.show_menu(status)
            try:
                option = view.read_int("Seleccione una opción", 1, EXIT_OPTION)
                if option == EXIT_OPTION:
                    break
                self.actions[option]()
                input("\n  Presione Enter para volver al menú...")
            except (EOFError, KeyboardInterrupt):     # Ctrl+D o Ctrl+C: termina el programa
                print()
                break
            except ValueError as error:               # p. ej. una envolvente M no válida
                view.message(str(error), "ERROR")
        view.message("Programa finalizado.", "OK")

    def name(self, key):
        return self.sim.models[key].name

    def labels(self, keys):
        return [f"{self.name(k)} ({self.sim.models[k].parameters_text()})" for k in keys]

    def ensure_samples(self):
        generated = self.sim.ensure_samples()
        if generated:
            view.message(f"Se generaron las muestras que faltaban: {', '.join(map(self.name, generated))}.")

    # ------------------------------------------------------------ opción 1
    def generate_all(self):
        view.section("Generar muestras de las nueve distribuciones")
        self.sim.generate_all()
        self.show_generation(self.sim.keys)
        view.message(f"Se generaron {9 * self.sim.sample_size} observaciones (9 × {self.sim.sample_size}).", "OK")

    def show_generation(self, keys):
        rows = []
        for key in keys:
            report = self.sim.reports.get(key)
            rows.append([self.name(key), self.sim.models[key].method, self.sim.samples[key].size,
                         1000 * self.sim.times[key],
                         report["candidates"] if report else None, report["rate"] if report else None])
        view.table("Muestras generadas", ["Distribución", "Método", "n", "Tiempo (ms)",
                                          "Candidatos A-R", "Tasa A-R (%)"], rows)

    # ------------------------------------------------------------ opción 2
    def generate_one(self):
        index = view.choose("Generar muestras de una distribución", self.labels(self.sim.keys))
        if index is None:
            return
        key = self.sim.keys[index]
        n = view.read_int("Cantidad de muestras", MIN_SAMPLE_SIZE, MAX_SAMPLE_SIZE, self.sim.sample_size)
        samples = self.sim.generate(key, n)
        self.show_generation([key])
        s = self.sim.summary(key)
        print(f"\n  Primeros 5 valores: {', '.join(f'{v:.6f}' for v in samples[:5])}")
        print(f"  Media experimental = {s['mean']:.6f} (teórica {s['mean_theo']:.6f})")
        print(f"  Varianza experimental = {s['var']:.6f} (teórica {s['var_theo']:.6f})")

    # ------------------------------------------------------------ opción 3
    def acceptance_rejection(self):
        ar_keys = ["beta", "gamma", "poisson"]
        labels = self.labels(ar_keys) + ["Caso de control de la guía: Beta(2, 1), M = 2 (eficiencia 50 %)",
                                         "Ejecutar las tres distribuciones y el caso de control"]
        index = view.choose("Algoritmo de aceptación-rechazo", labels)
        if index is None:
            return
        selected = ar_keys if index == 4 else ar_keys[index:index + 1]
        for key in selected:
            self.sim.generate(key)
        reports = [(self.name(k), self.sim.reports[k]) for k in selected]
        models = [(self.name(k), self.sim.models[k]) for k in selected]
        if index >= 3:
            reports.append((CONTROL_CASE_NAME, self.sim.control_case()))
            models.append((CONTROL_CASE_NAME, BetaModel(**CONTROL_CASE_PARAMETERS)))
        self.show_acceptance(reports)
        print("\n  Verificación numérica de la envolvente (f(x) ≤ M·g(x) en una malla del soporte):")
        for name, model in models:
            f, g, _, m, _ = model.envelope()
            grid = model.grid()
            print(f"    - {name}: máx f/(M·g) en {grid.size} puntos = {verify_envelope(f, g, m, grid):.6f} ≤ 1")

    def show_acceptance(self, reports):
        rows = [[name, r["proposal"], r["M"], r["candidates"], r["accepted"], r["rejected"],
                 r["rate"], r["efficiency"], r["rate"] - GUIDE_EFFICIENCY] for name, r in reports]
        view.table("Registro de aceptación-rechazo",
                   ["Distribución", "Propuesta g(x)", "M", "Candidatos", "Aceptados", "Rechazados",
                    "Tasa exp. (%)", "Eficiencia 1/M (%)", "Dif. con 50 %"], rows)
        print("\n  La tasa experimental se aproxima a la eficiencia teórica 1/M de cada envolvente.")
        print(f"  Solo coincide con el {GUIDE_EFFICIENCY:g} % de la guía cuando M = 2 (caso de control).")

    # ------------------------------------------------------------ opción 4
    def statistics(self):
        index = view.choose("Calcular medidas estadísticas",
                            ["Medidas de las muestras actuales",
                             "Experimento con diferentes tamaños de muestra (100, 1 000, 10 000, 100 000)"])
        if index == 0:
            self.ensure_samples()
            self.show_statistics()
        elif index == 1:
            self.show_convergence()

    def show_statistics(self):
        rows = []
        for key in self.sim.keys:
            s = self.sim.summary(key)
            rows.append([self.name(key), s["n"], s["mean"], s["var"], s["std"], s["min"], s["max"]])
        view.table("Medidas experimentales (varianza con n − 1)",
                   ["Distribución", "n", "Media", "Varianza", "Desv. estándar", "Mínimo", "Máximo"], rows)

    def show_convergence(self):
        results = self.sim.convergence()
        rows = [[name, n, s["mean_theo"], s["mean"], s["pct_err_mean"], s["var_theo"], s["var"], s["pct_err_var"]]
                for name, n, s in results]
        view.table("Convergencia de las estimaciones",
                   ["Distribución", "n", "Media teórica", "Media exp.", "Error % media",
                    "Varianza teórica", "Varianza exp.", "Error % varianza"], rows)
        print("\n  Ley de los grandes números: al crecer n, la media y la varianza experimentales")
        print("  se acercan a las teóricas; el error típico de la media disminuye como σ/√n.")
        averages = [[n, mean_err, var_err] for n, (mean_err, var_err) in average_errors(results).items()]
        view.table("Error porcentual promedio de las nueve distribuciones",
                   ["n", "Error % media", "Error % varianza"], averages)

    # ------------------------------------------------------------ opción 5
    def comparison(self):
        self.ensure_samples()
        view.section("Comparación teórica vs experimental")
        means, variances, outside = [], [], []
        for key in self.sim.keys:
            s = self.sim.summary(key)
            means.append([self.name(key), s["mean_theo"], s["mean"], s["abs_err_mean"], s["pct_err_mean"], s["z_mean"]])
            variances.append([self.name(key), s["var_theo"], s["var"], s["abs_err_var"], s["pct_err_var"], s["z_var"]])
            # |z| ≤ 2: la diferencia se explica por la fluctuación aleatoria de la muestra.
            if abs(s["z_mean"]) > 2 or abs(s["z_var"]) > 2:
                outside.append(self.name(key))
        view.table("Comparación de medias", ["Distribución", "Media teórica", "Media experimental",
                                             "Error absoluto", "Error %", "z"], means)
        view.table("Comparación de varianzas", ["Distribución", "Varianza teórica", "Varianza experimental",
                                                "Error absoluto", "Error %", "z"], variances)
        print("\n  z = (experimental − teórico)/error estándar. Con |z| ≤ 2 la diferencia es compatible")
        print("  con el azar de una muestra finita (ocurre en ~95 % de los casos).")
        if outside:
            print(f"  Fuera de ±2 errores estándar: {', '.join(outside)} "
                  "(con 18 comparaciones es esperable que alguna quede fuera solo por azar).")

    # ------------------------------------------------------------ opción 6
    def generate_graphs(self):
        self.ensure_samples()
        view.message("Generando gráficos...")
        for key in self.sim.keys:
            print(f"    - {short_path(self.sim.save_graph(key))}")
        view.message("Se guardaron los nueve gráficos.", "OK")

    # ------------------------------------------------------------ opción 7
    def view_graph(self):
        index = view.choose("Visualizar un gráfico", self.labels(self.sim.keys))
        if index is None:
            return
        key = self.sim.keys[index]
        if key in self.sim.missing_keys():
            self.sim.generate(key)
        if graph_view.can_show():
            view.message("Cierre la ventana del gráfico para volver al menú.")
        else:
            view.message("No hay entorno gráfico para abrir ventanas; el gráfico solo se guarda.", "!")
        view.message(f"Gráfico guardado en {short_path(self.sim.save_graph(key, show=True))}", "OK")

    # ------------------------------------------------------------ opción 8
    def full_simulation(self):
        view.section("Simulación completa")
        view.message("[1/5] Generación de muestras (se reutilizan las que ya son válidas)")
        self.ensure_samples()
        self.show_generation(self.sim.keys)
        view.message("[2/5] Aceptación-rechazo (incluye el caso de control del 50 %)")
        reports = [(self.name(k), self.sim.reports[k]) for k in ("beta", "gamma", "poisson")]
        self.show_acceptance(reports + [(CONTROL_CASE_NAME, self.sim.control_case())])
        view.message("[3/5] Medidas estadísticas")
        self.show_statistics()
        view.message("[4/5] Comparación teórica vs experimental")
        self.comparison()
        view.message("[5/5] Gráficos")
        self.generate_graphs()
        view.message("Simulación completa finalizada.", "OK")

    # ------------------------------------------------------------ opción 9
    def configuration(self):
        index = view.choose(f"Configuración actual: n = {self.sim.sample_size}, semilla = {self.sim.seed}",
                            ["Cambiar el tamaño de muestra", "Cambiar la semilla"])
        if index == 0:
            self.sim.set_sample_size(view.read_int("Nuevo tamaño de muestra", MIN_SAMPLE_SIZE, MAX_SAMPLE_SIZE))
        elif index == 1:
            self.sim.set_seed(view.read_int("Nueva semilla", 0, MAX_SEED))
        if index is not None:
            view.message(f"Nueva configuración: n = {self.sim.sample_size}, semilla = {self.sim.seed}. "
                         "Las muestras anteriores se descartaron.", "OK")
