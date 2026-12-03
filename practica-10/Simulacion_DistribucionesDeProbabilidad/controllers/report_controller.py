"""CONTROLADOR: exportación de tablas (CSV/Excel) e informe en Markdown.

El informe se arma con los resultados REALES de la ejecución: tablas, interpretación y
conclusiones se calculan a partir de las muestras; no hay valores escritos a mano.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pandas as pd

from models import AcceptanceRejectionDistribution
from models.applications_model import APPLICATIONS, GENERAL_NOTE
from models.control_questions_model import CONTROL_QUESTIONS
from services.comparison_service import Z_EXPECTED
from services.export_service import ExportService
from views.table_view import TableView, format_cell

from .graph_controller import CONVERGENCE_FILES, PANEL_FILE, GraphController
from .simulation_controller import SimulationController
from .statistics_controller import StatisticsController

EXCEL_FILE = "resultados_practica10.xlsx"
REPORT_FILE = "informe_practica10.md"
CSV_FILES = {
    "muestras": "muestras.csv",
    "comparacion": "comparacion_teorico_experimental.csv",
    "estadisticas": "estadisticas_experimentales.csv",
    "parametros": "parametros.csv",
    "aceptacion": "aceptacion_rechazo.csv",
    "convergencia": "convergencia_tamanos_muestra.csv",
}

COURSE_INFO = {
    "Institución": "Universidad Nacional de Loja",
    "Facultad": "FEIRNNR",
    "Carrera": "Computación",
    "Asignatura": "Simulación",
    "Ciclo": "Quinto",
    "Práctica": "N.º 10 — Análisis y generación computacional de distribuciones de probabilidad",
    "Unidad": "U2 — Generación de números pseudoaleatorios y generación de variables aleatorias",
    "Docente": "José O. Guamán Q.",
    "Fecha de la práctica": "03 y 04 de diciembre de 2026",
}

GENERAL_OBJECTIVE = (
    "Analizar e implementar computacionalmente diferentes distribuciones de probabilidad mediante la "
    "generación de variables aleatorias, el cálculo de medidas estadísticas y la representación gráfica "
    "de sus comportamientos, con la finalidad de comprender su aplicación en el modelado y la simulación "
    "de sistemas reales."
)
SPECIFIC_OBJECTIVES = (
    "Implementar la generación de muestras aleatorias correspondientes a diferentes distribuciones de "
    "probabilidad mediante Python.",
    "Calcular las medidas estadísticas de tendencia central y dispersión, incluyendo esperanza matemática, "
    "varianza y desviación estándar.",
    "Representar gráficamente el comportamiento de las distribuciones mediante histogramas y funciones de "
    "densidad o masa de probabilidad.",
    "Comparar los resultados experimentales obtenidos mediante simulación con los valores teóricos de cada "
    "distribución.",
    "Identificar escenarios y problemas reales de Computación en los que puedan aplicarse las diferentes "
    "distribuciones.",
)


class ReportController:
    def __init__(self, simulation: SimulationController, statistics: StatisticsController,
                 graphs: GraphController, exporter: ExportService | None = None,
                 tables: TableView | None = None) -> None:
        self.simulation = simulation
        self.statistics = statistics
        self.graphs = graphs
        self.exporter = exporter or ExportService()
        self.tables = tables or TableView()

    @property
    def tables_dir(self) -> Path:
        return self.simulation.settings.tables_dir

    @property
    def report_path(self) -> Path:
        return self.simulation.settings.reports_dir / REPORT_FILE

    # ------------------------------------------------------------------ CSV y Excel
    def samples_table(self) -> pd.DataFrame:
        records = self.simulation.valid_records()
        names = {key: self.simulation.models[key].name for key in records}
        return self.exporter.samples_dataframe({k: r.samples for k, r in records.items()}, names)

    def export_tables(self) -> list[Path]:
        """Escribe los CSV y el libro de Excel; devuelve las rutas creadas."""
        comparison = self.statistics.comparison_table()
        parameters = self.statistics.parameters_table()
        acceptance = self.statistics.acceptance_table()
        convergence = self.statistics.convergence_table()
        samples = self.samples_table()
        folder = self.tables_dir
        paths = [
            self.exporter.to_csv(samples, folder / CSV_FILES["muestras"]),
            self.exporter.to_csv(comparison, folder / CSV_FILES["comparacion"]),
            self.exporter.to_csv(self.statistics.statistics_table(), folder / CSV_FILES["estadisticas"]),
            self.exporter.to_csv(parameters, folder / CSV_FILES["parametros"]),
            self.exporter.to_csv(acceptance, folder / CSV_FILES["aceptacion"]),
            self.exporter.to_csv(convergence, folder / CSV_FILES["convergencia"]),
        ]
        paths.append(
            self.exporter.to_excel(
                {
                    "Resumen estadístico": comparison,
                    "Resultados experimentales": samples,
                    "Parámetros": parameters,
                    "Aceptación-rechazo": acceptance,
                    "Comparación tamaños de muestra": convergence,
                },
                folder / EXCEL_FILE,
            )
        )
        return paths

    # ------------------------------------------------------------------ informe Markdown
    def _image(self, path: Path, caption: str) -> str:
        relative = os.path.relpath(path, self.report_path.parent)
        return f"![{caption}]({relative})\n\n*{caption}*"

    def _section_models(self) -> list[str]:
        lines = ["## 3. Modelos matemáticos", ""]
        for model in self.simulation.models.values():
            lines.append(f"### {model.name}")
            lines.append("")
            for label, text in model.formulas().items():
                lines.append(f"- **{label}:** {text}")
            lines.append("")
        return lines

    def _section_parameters(self) -> list[str]:
        table = self.statistics.parameters_table()
        return [
            "## 4. Parámetros utilizados",
            "",
            f"- Semilla: **{self.simulation.settings.seed}** (`numpy.random.default_rng`, un flujo por distribución).",
            f"- Tamaño de muestra configurado: **{format_cell(self.simulation.settings.sample_size)}** por distribución.",
            "",
            self.tables.to_markdown(
                table, ["Distribución", "Parámetros", "Tipo", "Media teórica", "Varianza teórica", "Desv. estándar teórica"]
            ),
            "",
            "> **Corrección al enunciado (Triangular):** con a = 1, c = 4, b = 9 la fórmula "
            "(a² + b² + c² − ab − ac − bc)/18 da 49/18 ≈ 2.722222, no 26/9 ≈ 2.888889. El programa usa 49/18, "
            "valor que coincide con `scipy.stats.triang`.",
            "",
            "> **Johnson SU:** se usa `scipy.stats.johnsonsu(a, b, loc, scale)` (en ese orden) con "
            "Z = a + b·asinh((X − loc)/scale) ~ N(0, 1); a controla la asimetría (a < 0: cola a la derecha) y "
            "b el peso de las colas (b menor: colas más pesadas).",
            "",
        ]

    def _section_methodology(self) -> list[str]:
        lines = [
            "## 5. Metodología",
            "",
            "1. Se generaron muestras de cada distribución con `numpy.random.default_rng([semilla, id])`.",
            "2. Se calcularon la media x̄ = Σxᵢ/n, la varianza muestral insesgada s² = Σ(xᵢ − x̄)²/(n − 1) "
            "(`ddof = 1`) y la desviación s = √s².",
            "3. Se compararon con E[X] y Var(X) teóricas (fórmulas verificadas con SciPy), con error absoluto y "
            "porcentual (este último no se calcula si el valor teórico es 0).",
            "4. Para juzgar si una diferencia es grande se usa el error estándar: EE(x̄) = σ/√n y "
            "EE(s²) = σ²·√(γ2/n + 2/(n − 1)), con γ2 = curtosis en exceso. "
            f"|z| ≤ {Z_EXPECTED:g} indica una diferencia compatible con el azar.",
            "5. Se repitió la generación con n = "
            + ", ".join(format_cell(n) for n in self.simulation.settings.convergence_sizes)
            + " para observar la convergencia.",
            "",
            "### 5.1 Métodos de generación",
            "",
            "| Distribución | Categoría | Detalle |",
            "|---|---|---|",
        ]
        for model in self.simulation.models.values():
            lines.append(f"| {model.name} | {model.method_category} | {model.method_detail} |")
        lines += [
            "",
            "### 5.2 Algoritmo de aceptación-rechazo",
            "",
            "1. Definir la densidad (o masa) objetivo f(x).",
            "2. Elegir una propuesta g(x) fácil de generar.",
            "3. Encontrar M tal que f(x) ≤ M·g(x) en todo el soporte.",
            "4. Generar Y ~ g(x).",
            "5. Generar U ~ U(0, 1).",
            "6. Aceptar Y si U ≤ f(Y)/(M·g(Y)); si no, rechazarlo.",
            "7. Repetir hasta obtener n muestras.",
            "",
            "Cada candidato se acepta con probabilidad 1/M (eficiencia teórica). Tasa experimental = "
            "aceptados/candidatos × 100. El programa detiene la ejecución si encuentra f(Y)/(M·g(Y)) > 1.",
            "",
        ]
        for key in self.simulation.acceptance_rejection_keys:
            model = self.simulation.models[key]
            if not isinstance(model, AcceptanceRejectionDistribution):
                continue
            envelope = model.envelope()
            lines += [
                f"**{model.name}** — propuesta: {envelope.proposal_name}; M = {envelope.constant_m:.6f}; "
                f"eficiencia teórica 1/M = {100 * envelope.theoretical_efficiency:.4f} %.",
                "",
                f"*Validez de M:* {envelope.justification}",
                "",
            ]
        return lines

    def _section_results(self) -> list[str]:
        comparison = self.statistics.comparison_table()
        acceptance = self.statistics.acceptance_table()
        convergence = self.statistics.convergence_table()
        lines = [
            "## 6. Resultados",
            "",
            "### 6.1 Comparación teórica vs experimental",
            "",
            self.tables.to_markdown(
                comparison,
                ["Distribución", "Método de generación", "n", "Media teórica", "Media experimental",
                 "Error absoluto media", "Error % media"],
            ),
            "",
            self.tables.to_markdown(
                comparison,
                ["Distribución", "Varianza teórica", "Varianza experimental", "Error absoluto varianza",
                 "Error % varianza", "Desv. estándar teórica", "Desv. estándar experimental"],
            ),
            "",
            "### 6.2 Aceptación-rechazo",
            "",
        ]
        if acceptance.empty:
            lines.append("No se ejecutó aceptación-rechazo con la configuración actual.")
        else:
            lines.append(self.tables.to_markdown(
                acceptance,
                ["Distribución", "Distribución propuesta", "Constante M", "Candidatos generados", "Aceptados",
                 "Rechazados", "Tasa experimental (%)", "Eficiencia teórica 1/M (%)", "Tiempo (s)"],
            ))
        lines += [
            "",
            "Las demás distribuciones se generan por transformada inversa o generación directa, por lo que no "
            "tienen tasa de aceptación.",
            "",
            "### 6.3 Gráficos de las distribuciones",
            "",
            self._image(self.graphs.folder / PANEL_FILE, "Panel conjunto de las nueve distribuciones"),
            "",
        ]
        for key in self.simulation.valid_records():
            lines += [self._image(self.graphs.path_for(key), f"Distribución {self.simulation.models[key].name}"), ""]
        lines += [
            "### 6.4 Experimento con diferentes tamaños de muestra",
            "",
            self.tables.to_markdown(
                convergence,
                ["Distribución", "n", "Media teórica", "Media experimental", "Error % media",
                 "Varianza teórica", "Varianza experimental", "Error % varianza"],
            ),
            "",
            self._image(self.graphs.folder / CONVERGENCE_FILES["media"], "Convergencia de la media"),
            "",
            self._image(self.graphs.folder / CONVERGENCE_FILES["varianza"], "Convergencia de la varianza"),
            "",
            self._image(self.graphs.folder / CONVERGENCE_FILES["error"], "Error relativo frente a n"),
            "",
        ]
        return lines

    def _conclusions(self) -> list[str]:
        summaries = self.statistics.summaries()
        reports = self.simulation.acceptance_reports()
        convergence = self.statistics.convergence_table()
        total = sum(s.n for s in summaries)
        worst_mean = max(summaries, key=lambda s: s.pct_error_mean or 0.0)
        worst_var = max(summaries, key=lambda s: s.pct_error_var or 0.0)
        mean_ok = sum(abs(s.z_mean) <= Z_EXPECTED for s in summaries)
        var_ok = sum(abs(s.z_var) <= Z_EXPECTED for s in summaries)
        sizes = sorted(convergence["n"].unique())
        per_n = convergence.groupby("n")["Error % media"].mean()
        items = [
            f"Se generaron {format_cell(total)} observaciones de {len(summaries)} distribuciones con la semilla "
            f"{self.simulation.settings.seed}; volver a ejecutar con la misma semilla reproduce los mismos valores.",
            f"Los valores experimentales se aproximan a los teóricos sin coincidir exactamente: el mayor error "
            f"relativo de la media fue {worst_mean.pct_error_mean:.4f} % ({worst_mean.name}) y el de la varianza "
            f"{worst_var.pct_error_var:.4f} % ({worst_var.name}). {mean_ok} de {len(summaries)} medias y {var_ok} de "
            f"{len(summaries)} varianzas quedaron dentro de ±{Z_EXPECTED:g} errores estándar.",
        ]
        if reports:
            detail = "; ".join(
                f"{r.distribution}: {r.acceptance_rate:.4f} % frente a 1/M = {r.theoretical_efficiency:.4f} %"
                for r in reports.values()
            )
            items.append(
                f"En aceptación-rechazo la tasa experimental se acercó a la eficiencia teórica ({detail}). "
                "La eficiencia depende de qué tan parecida es la propuesta a la objetivo: no es 50 % en general."
            )
        items.append(
            f"Al aumentar n el error relativo promedio de la media pasó de {per_n[sizes[0]]:.4f} % "
            f"(n = {format_cell(sizes[0])}) a {per_n[sizes[-1]]:.4f} % (n = {format_cell(sizes[-1])}), como predice "
            "la ley de los grandes números (error típico ∝ 1/√n)."
        )
        gamma_shape = self.simulation.models["gamma"].params["alpha"]
        items.append(
            "Gamma y Erlang comparten la misma familia, pero solo la Erlang (forma entera) se puede generar "
            f"por convolución; la Gamma de forma {gamma_shape:g} se generó por aceptación-rechazo con una "
            "propuesta Erlang. Poisson, al ser discreta, se representó con barras y su función de masa, no con "
            "una curva de densidad."
        )
        items.append(
            "Las distribuciones con colas pesadas (Johnson SU) necesitan muestras más grandes para estimar "
            "su varianza con la misma precisión. La elección de una distribución para un sistema real debe "
            "basarse en datos y pruebas de bondad de ajuste."
        )
        return [f"{number}. {text}" for number, text in enumerate(items, start=1)]

    def build_report(self) -> str:
        settings = self.simulation.settings
        lines = [
            "# Informe — Práctica 10: Análisis y generación computacional de distribuciones de probabilidad",
            "",
        ]
        lines += [f"- **{label}:** {value}" for label, value in COURSE_INFO.items()]
        lines += [
            f"- **Generado:** {datetime.now():%Y-%m-%d %H:%M} · semilla {settings.seed} · "
            f"n = {format_cell(settings.sample_size)} por distribución",
            "",
            "## 1. Introducción",
            "",
            "En simulación, los modelos necesitan valores aleatorios que sigan distribuciones concretas: "
            "tiempos entre llegadas, duraciones de servicio, cantidades de eventos o errores de medición. "
            "Esta práctica genera computacionalmente nueve distribuciones de probabilidad con tres familias "
            "de métodos (transformada inversa, generación directa y aceptación-rechazo), calcula sus medidas "
            "estadísticas, las compara con los valores teóricos y las representa gráficamente.",
            "",
            "## 2. Objetivos",
            "",
            f"**Objetivo general.** {GENERAL_OBJECTIVE}",
            "",
            "**Objetivos específicos.**",
            "",
        ]
        lines += [f"{i}. {text}" for i, text in enumerate(SPECIFIC_OBJECTIVES, start=1)]
        lines.append("")
        lines += self._section_models()
        lines += self._section_parameters()
        lines += self._section_methodology()
        lines += self._section_results()
        lines += ["## 7. Interpretación", ""]
        lines += [f"- {text}" for text in self.statistics.interpretation()]
        lines += ["", "**Tamaños de muestra.**", ""]
        lines += [f"- {text}" for text in self.statistics.convergence_interpretation()]
        lines += ["", "## 8. Aplicaciones en Computación", "", f"> {GENERAL_NOTE}", ""]
        for key, model in self.simulation.models.items():
            app = APPLICATIONS[key]
            lines += [
                f"### {model.name}: {app.title}",
                "",
                f"- **Fenómeno:** {app.phenomenon}",
                f"- **Por qué esta distribución:** {app.justification}",
                f"- **Variable aleatoria:** {app.random_variable}",
                f"- **Parámetros:** {app.parameters}",
                "",
            ]
        lines += ["## 9. Conclusiones", ""]
        lines += self._conclusions()
        lines += ["", "## Anexo A. Preguntas de control", ""]
        for item in CONTROL_QUESTIONS:
            lines += [f"**{item.number}. {item.question}**", "", item.answer, ""]
        lines += [
            "## Anexo B. Archivos generados",
            "",
            f"- Gráficos: `{os.path.relpath(self.graphs.folder, settings.outputs_dir.parent)}/`",
            f"- Tablas CSV y Excel: `{os.path.relpath(self.tables_dir, settings.outputs_dir.parent)}/`",
            f"- Informe: `{os.path.relpath(self.report_path, settings.outputs_dir.parent)}`",
            "",
        ]
        return "\n".join(lines)

    def generate_report(self) -> Path:
        return self.exporter.write_text(self.build_report(), self.report_path)
