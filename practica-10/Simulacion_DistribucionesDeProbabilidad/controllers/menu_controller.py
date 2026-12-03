"""CONTROLADOR: menú interactivo de la terminal.

Conecta las opciones del menú con los demás controladores. Cada opción se ejecuta dentro de un
manejador de errores para que una entrada incorrecta o un fallo puntual no cierre el programa.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pandas as pd

from config.settings import MAX_SAMPLE_SIZE, MAX_SEED, MIN_SAMPLE_SIZE, SAMPLE_SIZE, SEED, SimulationSettings
from models import AcceptanceRejectionDistribution, DistributionParameterError, EnvelopeError, SampleValidationError
from models.applications_model import APPLICATIONS, GENERAL_NOTE
from models.control_questions_model import CONTROL_QUESTIONS
from views.table_view import TableView, format_cell
from views.terminal_view import EXIT_OPTION, MENU_OPTIONS, TerminalView, UserExit

from .graph_controller import GraphController
from .report_controller import ReportController
from .simulation_controller import SampleRecord, SimulationController
from .statistics_controller import StatisticsController

ALL = "__todas__"
CONTROLLED_ERRORS = (DistributionParameterError, SampleValidationError, EnvelopeError, ValueError, KeyError, OSError)


class MenuController:
    def __init__(self, settings: SimulationSettings | None = None, view: TerminalView | None = None,
                 persist: bool = True) -> None:
        self.settings = settings or SimulationSettings()
        self.settings.ensure_directories()
        self.view = view or TerminalView()
        self.tables = TableView()
        self.simulation = SimulationController(self.settings, persist=persist)
        self.statistics = StatisticsController(self.simulation)
        self.graphs = GraphController(self.simulation, self.statistics)
        self.reports = ReportController(self.simulation, self.statistics, self.graphs, tables=self.tables)
        self.actions: dict[int, Callable[[], None]] = {
            1: self.generate_all,
            2: self.generate_one,
            3: self.acceptance_rejection,
            4: self.statistical_measures,
            5: self.comparison,
            6: self.generate_graphs,
            7: self.view_graph,
            8: self.applications,
            9: self.export,
            10: self.report,
            11: self.full_simulation,
            12: self.models_and_parameters,
            13: self.control_questions,
            14: self.configuration,
        }

    # ------------------------------------------------------------------ ciclo principal
    def run(self) -> None:
        loaded = self.simulation.load_previous_session()
        if loaded:
            self.view.info(f"Se recuperaron {loaded} muestras válidas de la sesión anterior (data/results/).")
        while True:
            self.view.main_menu(self.simulation.status_text())
            try:
                option = self.view.read_option("  Seleccione una opción: ", [number for number, _ in MENU_OPTIONS])
            except (UserExit, KeyboardInterrupt):
                print()
                break
            if option == EXIT_OPTION:
                break
            if self.execute(option):
                try:
                    self.view.pause()
                except (UserExit, KeyboardInterrupt):
                    print()
                    break
        self.view.success("Programa finalizado. ¡Hasta pronto!")

    def execute(self, option: int) -> bool:
        """Ejecuta una opción; devuelve False si el usuario cerró la entrada."""
        try:
            self.actions[option]()
        except UserExit:
            return False
        except KeyboardInterrupt:
            self.view.warning("Operación interrumpida por el usuario.")
        except CONTROLLED_ERRORS as error:
            self.view.error(str(error))
        except Exception as error:  # último recurso: el menú nunca debe cerrarse por un fallo
            self.view.error(f"Error inesperado ({type(error).__name__}): {error}")
        return True

    # ------------------------------------------------------------------ utilidades
    def _name(self, key: str) -> str:
        return self.simulation.models[key].name

    def _distribution_options(self, keys: list[str] | None = None) -> list[tuple[str, str]]:
        keys = keys or self.simulation.keys
        return [(key, f"{self._name(key)} ({self.simulation.models[key].parameters_text()})") for key in keys]

    def _relative(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.settings.outputs_dir.parent))
        except ValueError:
            return str(path)

    def _list_files(self, paths: list[Path]) -> None:
        for path in paths:
            self.view.paragraph(self._relative(path), indent=4, bullet="- ")

    def _show_generation(self, records: dict[str, SampleRecord]) -> None:
        rows = []
        for key, record in records.items():
            report = record.acceptance_report
            rows.append({
                "Distribución": self._name(key),
                "Método": self.simulation.models[key].method_category,
                "n": record.n,
                "Tiempo (ms)": 1000 * record.elapsed_seconds,
                "Candidatos A-R": report.candidates if report else "—",
                "Tasa A-R (%)": report.acceptance_rate if report else "—",
            })
        self.tables.show("Muestras generadas", pd.DataFrame(rows))

    def ensure_samples(self) -> bool:
        """Garantiza que haya muestras válidas de las nueve distribuciones (pide permiso para generar)."""
        missing = self.simulation.missing_keys()
        if not missing:
            return True
        names = ", ".join(self._name(key) for key in missing)
        self.view.warning(f"Faltan muestras válidas de: {names}.")
        size = format_cell(self.settings.sample_size)
        if not self.view.confirm(f"  ¿Generarlas ahora con n = {size} y semilla {self.settings.seed}?", default=True):
            self.view.info("Operación cancelada: se necesitan las muestras de las nueve distribuciones.")
            return False
        self._show_generation(self.simulation.generate_many(missing))
        return True

    # ------------------------------------------------------------------ opción 1
    def generate_all(self) -> None:
        self.view.section("Generar muestras de las nueve distribuciones")
        size = self.settings.sample_size
        if self.simulation.all_valid():
            self.view.info(
                f"Ya existen muestras válidas de las nueve distribuciones (semilla {self.settings.seed}, "
                f"n = {format_cell(size)})."
            )
            if not self.view.confirm("  ¿Desea regenerarlas?", default=False):
                self.view.info("Se conservan las muestras existentes.")
                return
        records = self.simulation.generate_all()
        self._show_generation(records)
        total = sum(record.n for record in records.values())
        self.view.success(f"Se generaron {format_cell(total)} observaciones (9 × {format_cell(size)}).")

    # ------------------------------------------------------------------ opción 2
    def generate_one(self) -> None:
        key = self.view.choose("Generar muestras de una distribución", self._distribution_options())
        if key is None:
            return
        n = self.view.read_int("  Cantidad de muestras", MIN_SAMPLE_SIZE, MAX_SAMPLE_SIZE, self.settings.sample_size)
        if self.simulation.is_valid(key, n):
            self.view.info(f"Ya existe una muestra válida de {self._name(key)} con n = {format_cell(n)}.")
            if not self.view.confirm("  ¿Desea regenerarla?", default=False):
                self.view.info("Se conserva la muestra existente.")
                return
        record = self.simulation.generate(key, n)
        self._show_generation({key: record})
        summary = self.statistics.summary(key)
        first = ", ".join(format_cell(v) for v in record.samples[:5].tolist())
        self.view.paragraph(f"Primeros 5 valores: {first}")
        self.view.paragraph(
            f"Media experimental = {summary.mean_exp:.6f} (teórica {summary.mean_theo:.6f}); "
            f"varianza experimental = {summary.var_exp:.6f} (teórica {summary.var_theo:.6f})."
        )
        self.view.success(f"Muestra de {self._name(key)} generada.")

    # ------------------------------------------------------------------ opción 3
    def acceptance_rejection(self) -> None:
        keys = self.simulation.acceptance_rejection_keys
        key = self.view.choose(
            "Algoritmo de aceptación-rechazo",
            self._distribution_options(keys),
            extra=[(ALL, "Ejecutar las tres distribuciones")],
        )
        if key is None:
            return
        selected = keys if key == ALL else [key]
        for item in selected:
            model = self.simulation.models[item]
            assert isinstance(model, AcceptanceRejectionDistribution)
            envelope = model.envelope()
            max_grid = envelope.verify_on_grid(model.envelope_check_grid())
            print(f"\n  ▸ {model.name} ({model.parameters_text()})")
            self.view.paragraph(f"Propuesta g(x): {envelope.proposal_name}", indent=4)
            self.view.paragraph(
                f"M = {envelope.constant_m:.6f}  →  eficiencia teórica 1/M = {100 * envelope.theoretical_efficiency:.4f} %",
                indent=4,
            )
            self.view.paragraph(f"Validez de M: {envelope.justification}", indent=4)
            self.view.paragraph(
                f"Verificación numérica en {model.envelope_check_grid().size:,} puntos del soporte: "
                f"máx f(x)/(M·g(x)) = {max_grid:.6f} ≤ 1.".replace(",", " "),
                indent=4,
            )
        self.simulation.generate_many(selected)
        self.tables.show(
            "Registro de aceptación-rechazo",
            self.statistics.acceptance_table().loc[lambda t: t["Distribución"].isin([self._name(k) for k in selected])],
            ["Distribución", "Constante M", "Candidatos generados", "Aceptados", "Rechazados",
             "Tasa experimental (%)", "Eficiencia teórica 1/M (%)", "Tiempo (s)"],
        )
        others = [m.name + f" ({m.method_category})" for k, m in self.simulation.models.items() if k not in keys]
        self.view.paragraph(
            "Las demás distribuciones no usan aceptación-rechazo y por eso no tienen tasa de aceptación: "
            + ", ".join(others) + "."
        )
        self.view.success("Aceptación-rechazo ejecutado; las muestras aceptadas quedaron guardadas.")

    # ------------------------------------------------------------------ opción 4
    def statistical_measures(self) -> None:
        choice = self.view.choose(
            "Calcular medidas estadísticas",
            [("actual", "Medidas de las muestras actuales"),
             ("tamanos", "Experimento con diferentes tamaños de muestra (100, 1 000, 10 000, 100 000)")],
        )
        if choice == "actual":
            if not self.simulation.valid_records() and not self.ensure_samples():
                return
            self.tables.show("Medidas experimentales (varianza muestral con ddof = 1)", self.statistics.statistics_table())
            self.tables.show("Medidas teóricas", self.statistics.theoretical_table())
            self.view.info("Use la opción 5 para ver errores absolutos, porcentuales e interpretación.")
        elif choice == "tamanos":
            self.sample_size_experiment()

    def sample_size_experiment(self) -> None:
        reused = self.statistics.has_convergence()
        table = self.statistics.convergence_table()
        if reused:
            self.view.info("Se reutilizan los resultados ya calculados con la configuración actual.")
        self.tables.show(
            "Convergencia de las estimaciones",
            table,
            ["Distribución", "n", "Media teórica", "Media experimental", "Error % media",
             "Varianza teórica", "Varianza experimental", "Error % varianza"],
        )
        self.view.section("Interpretación (ley de los grandes números)")
        self.view.bullet_list(self.statistics.convergence_interpretation())
        paths = self.graphs.save_convergence()
        self.view.success("Gráficos de convergencia guardados:")
        self._list_files(paths)
        if self.graphs.can_show() and self.view.confirm("  ¿Desea visualizarlos ahora?", default=False):
            self.view.info("Cierre las ventanas de los gráficos para continuar.")
            self.graphs.show_convergence()

    # ------------------------------------------------------------------ opción 5
    def comparison(self) -> None:
        if not self.ensure_samples():
            return
        self.view.section("Comparación teórica vs experimental")
        self.tables.show_comparison(self.statistics.comparison_table())
        self.view.section("Interpretación automática")
        self.view.bullet_list(self.statistics.interpretation())

    # ------------------------------------------------------------------ opción 6
    def generate_graphs(self) -> None:
        if not self.ensure_samples():
            return
        self.view.info("Generando gráficos...")
        paths = self.graphs.save_all()
        self.view.success(f"Se guardaron {len(paths)} archivos PNG:")
        self._list_files(paths)
        if self.graphs.can_show() and self.view.confirm("  ¿Desea visualizar el panel conjunto ahora?", default=False):
            self.view.info("Cierre la ventana del gráfico para continuar.")
            self.graphs.show_panel()

    # ------------------------------------------------------------------ opción 7
    def view_graph(self) -> None:
        key = self.view.choose(
            "Visualizar un gráfico",
            self._distribution_options(),
            extra=[("panel", "Panel conjunto de las nueve distribuciones"),
                   ("convergencia", "Gráficos de convergencia (tamaños de muestra)")],
        )
        if key is None:
            return
        if key == "convergencia":
            paths = self.graphs.save_convergence()
        elif key == "panel":
            if not self.ensure_samples():
                return
            paths = self.graphs.save_all()[-1:]
        else:
            if not self.simulation.is_valid(key):
                self.view.info(f"No hay muestras de {self._name(key)}; se generan con n = {format_cell(self.settings.sample_size)}.")
                self.simulation.generate(key)
            paths = [self.graphs.save_distribution(key)]
        if not self.graphs.can_show():
            self.view.warning("No hay un entorno gráfico disponible para abrir ventanas. El gráfico se guardó en:")
            self._list_files(paths)
            return
        self.view.info("Cierre la ventana del gráfico para volver al menú.")
        if key == "convergencia":
            self.graphs.show_convergence()
        elif key == "panel":
            self.graphs.show_panel()
        else:
            self.graphs.show_distribution(key)
        self.view.success("Gráfico mostrado (también guardado en " + self._relative(paths[0]) + ").")

    # ------------------------------------------------------------------ opción 8
    def applications(self) -> None:
        key = self.view.choose("Aplicaciones en Computación", self._distribution_options(),
                               extra=[(ALL, "Ver todas")])
        if key is None:
            return
        self.view.section("Aplicaciones en Computación")
        self.view.paragraph(GENERAL_NOTE)
        for item in (self.simulation.keys if key == ALL else [key]):
            self.view.show_application(self._name(item), APPLICATIONS[item])

    # ------------------------------------------------------------------ opción 9
    def export(self) -> None:
        if not self.ensure_samples():
            return
        if not self.statistics.has_convergence():
            self.view.info("Calculando el experimento de tamaños de muestra para la hoja de Excel...")
        paths = self.reports.export_tables()
        self.view.success("Resultados exportados:")
        self._list_files(paths)

    # ------------------------------------------------------------------ opción 10
    def report(self) -> None:
        if not self.ensure_samples():
            return
        self.view.info("Actualizando gráficos y experimento de tamaños de muestra...")
        self.graphs.save_all()
        self.graphs.save_convergence()
        path = self.reports.generate_report()
        self.view.success(f"Informe generado: {self._relative(path)}")

    # ------------------------------------------------------------------ opción 11
    def full_simulation(self) -> None:
        self.view.section("Simulación completa")
        steps = 8
        self.view.info(f"[1/{steps}] Generación de muestras")
        if self.simulation.all_valid():
            self.view.info("Se reutilizan las muestras válidas existentes (misma semilla, parámetros y n).")
            records = self.simulation.valid_records()
        else:
            records = self.simulation.generate_all()
        self._show_generation(records)

        self.view.info(f"[2/{steps}] Aceptación-rechazo")
        self.tables.show("Registro de aceptación-rechazo", self.statistics.acceptance_table(),
                         ["Distribución", "Constante M", "Candidatos generados", "Aceptados", "Rechazados",
                          "Tasa experimental (%)", "Eficiencia teórica 1/M (%)"])

        self.view.info(f"[3/{steps}] Medidas estadísticas")
        self.tables.show("Medidas experimentales", self.statistics.statistics_table())

        self.view.info(f"[4/{steps}] Comparación teórica vs experimental")
        self.tables.show_comparison(self.statistics.comparison_table())
        self.view.section("Interpretación automática")
        self.view.bullet_list(self.statistics.interpretation())

        self.view.info(f"[5/{steps}] Gráficos de las distribuciones")
        graph_paths = self.graphs.save_all()

        self.view.info(f"[6/{steps}] Experimento con diferentes tamaños de muestra")
        self.tables.show("Convergencia de las estimaciones", self.statistics.convergence_table(),
                         ["Distribución", "n", "Media experimental", "Error % media",
                          "Varianza experimental", "Error % varianza"])
        self.view.bullet_list(self.statistics.convergence_interpretation())
        graph_paths += self.graphs.save_convergence()

        self.view.info(f"[7/{steps}] Exportación a CSV y Excel")
        table_paths = self.reports.export_tables()

        self.view.info(f"[8/{steps}] Informe en Markdown")
        report_path = self.reports.generate_report()

        self.view.section("Archivos generados")
        self._list_files(graph_paths + table_paths + [report_path])
        self.view.success("Simulación completa finalizada.")

    # ------------------------------------------------------------------ opción 12
    def models_and_parameters(self) -> None:
        self.view.section("Parámetros y modelos matemáticos")
        for model in self.simulation.models.values():
            self.view.show_formulas(
                f"{model.name} ({model.parameters_text()})",
                model.formulas(),
                {"E[X]": model.theoretical_mean(), "Var(X)": model.theoretical_variance(),
                 "σ": model.theoretical_std()},
            )
        print()
        self.view.paragraph(
            "Nota: en la Triangular (a = 1, c = 4, b = 9) la varianza correcta es 49/18 ≈ 2.722222; el "
            "enunciado indica 26/9, que no corresponde a la fórmula."
        )

    # ------------------------------------------------------------------ opción 13
    def control_questions(self) -> None:
        options = [(str(q.number), q.question) for q in CONTROL_QUESTIONS]
        choice = self.view.choose("Preguntas de control", options, extra=[(ALL, "Ver todas las respuestas")])
        if choice is None:
            return
        self.view.section("Preguntas de control")
        for item in CONTROL_QUESTIONS:
            if choice == ALL or choice == str(item.number):
                self.view.show_question(item)

    # ------------------------------------------------------------------ opción 14
    def configuration(self) -> None:
        current = f"n = {format_cell(self.settings.sample_size)}, semilla = {self.settings.seed}"
        choice = self.view.choose(
            f"Configuración actual: {current}",
            [("n", "Cambiar el tamaño de muestra"),
             ("seed", "Cambiar la semilla"),
             ("default", f"Restaurar valores de la práctica (n = {format_cell(SAMPLE_SIZE)}, semilla = {SEED})")],
        )
        if choice is None:
            return
        changed = False
        if choice == "n":
            value = self.view.read_int("  Nuevo tamaño de muestra", MIN_SAMPLE_SIZE, MAX_SAMPLE_SIZE)
            changed = self.simulation.set_sample_size(value)
        elif choice == "seed":
            value = self.view.read_int("  Nueva semilla", 0, MAX_SEED)
            changed = self.simulation.set_seed(value)
        else:
            changed = self.simulation.set_sample_size(SAMPLE_SIZE) | self.simulation.set_seed(SEED)
        if changed:
            self.view.success(f"Nueva configuración: n = {format_cell(self.settings.sample_size)}, "
                              f"semilla = {self.settings.seed}.")
            self.view.info("Las muestras generadas con la configuración anterior ya no se usan; "
                           "se generarán de nuevo cuando las necesite.")
        else:
            self.view.info("La configuración no cambió.")
