"""CONTROLADOR: genera, guarda y muestra los gráficos."""
from __future__ import annotations

from pathlib import Path

from views.graph_view import GraphView

from .simulation_controller import SimulationController
from .statistics_controller import StatisticsController

PANEL_FILE = "panel_distribuciones.png"
CONVERGENCE_FILES = {
    "media": "convergencia_media.png",
    "varianza": "convergencia_varianza.png",
    "error": "convergencia_error_relativo.png",
}


class GraphController:
    def __init__(self, simulation: SimulationController, statistics: StatisticsController,
                 view: GraphView | None = None) -> None:
        self.simulation = simulation
        self.statistics = statistics
        self.view = view or GraphView()

    @property
    def folder(self) -> Path:
        return self.simulation.settings.graphs_dir

    def path_for(self, key: str) -> Path:
        """uniforme.png, beta.png, ..., johnson_su.png, normal.png"""
        return self.folder / f"{key}.png"

    def _distribution_figure(self, key: str, interactive: bool):
        model = self.simulation.models[key]
        record = self.simulation.record(key)
        return self.view.distribution_figure(model, record.samples, self.statistics.summary(key), interactive)

    def _panel_figure(self, interactive: bool):
        items = [
            (self.simulation.models[key], record.samples, self.statistics.summary(key))
            for key, record in self.simulation.valid_records().items()
        ]
        return self.view.panel_figure(items, interactive)

    # ------------------------------------------------------------------ guardar
    def save_distribution(self, key: str) -> Path:
        return self.view.save(self._distribution_figure(key, interactive=False), self.path_for(key))

    def save_all(self) -> list[Path]:
        """Guarda los gráficos individuales de las muestras válidas y el panel conjunto."""
        paths = [self.save_distribution(key) for key in self.simulation.valid_records()]
        paths.append(self.view.save(self._panel_figure(interactive=False), self.folder / PANEL_FILE))
        return paths

    def save_convergence(self) -> list[Path]:
        table = self.statistics.convergence_table()
        models = self.simulation.models
        return [
            self.view.save(self.view.convergence_figure(table, models, "media"), self.folder / CONVERGENCE_FILES["media"]),
            self.view.save(self.view.convergence_figure(table, models, "varianza"), self.folder / CONVERGENCE_FILES["varianza"]),
            self.view.save(self.view.relative_error_figure(table), self.folder / CONVERGENCE_FILES["error"]),
        ]

    # ------------------------------------------------------------------ mostrar en ventana
    def can_show(self) -> bool:
        return self.view.can_show()

    def show_distribution(self, key: str) -> None:
        self._distribution_figure(key, interactive=True)
        self.view.show()

    def show_panel(self) -> None:
        self._panel_figure(interactive=True)
        self.view.show()

    def show_convergence(self) -> None:
        table = self.statistics.convergence_table()
        self.view.convergence_figure(table, self.simulation.models, "media", interactive=True)
        self.view.convergence_figure(table, self.simulation.models, "varianza", interactive=True)
        self.view.relative_error_figure(table, interactive=True)
        self.view.show()
