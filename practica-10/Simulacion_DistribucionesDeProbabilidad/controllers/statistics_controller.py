"""CONTROLADOR: medidas estadísticas, comparación y experimento de tamaños de muestra."""
from __future__ import annotations

import json

import pandas as pd

from models.statistics_model import StatisticalSummary, StatisticsCalculator
from services.comparison_service import ComparisonService

from .simulation_controller import SimulationController


class StatisticsController:
    def __init__(self, simulation: SimulationController) -> None:
        self.simulation = simulation
        self.comparison = ComparisonService()
        self._convergence: pd.DataFrame | None = None
        self._convergence_key: str | None = None

    def summaries(self) -> list[StatisticalSummary]:
        """Resumen estadístico de cada muestra válida, en el orden de la práctica."""
        return [
            StatisticsCalculator.summarize(self.simulation.models[key], record.samples)
            for key, record in self.simulation.valid_records().items()
        ]

    def summary(self, key: str) -> StatisticalSummary:
        return StatisticsCalculator.summarize(self.simulation.models[key], self.simulation.record(key).samples)

    def statistics_table(self) -> pd.DataFrame:
        return self.comparison.statistics_table(self.summaries())

    def theoretical_table(self) -> pd.DataFrame:
        return self.comparison.parameters_table(self.simulation.models)[
            ["Distribución", "Parámetros", "Media teórica", "Varianza teórica", "Desv. estándar teórica"]
        ]

    def parameters_table(self) -> pd.DataFrame:
        return self.comparison.parameters_table(self.simulation.models)

    def comparison_table(self) -> pd.DataFrame:
        return self.comparison.comparison_table(
            self.simulation.models, self.summaries(), self.simulation.acceptance_reports()
        )

    def acceptance_table(self) -> pd.DataFrame:
        return self.comparison.acceptance_table(self.simulation.acceptance_reports())

    def interpretation(self) -> list[str]:
        return self.comparison.interpret(self.summaries())

    # ------------------------------------------------------------------ convergencia
    def _current_convergence_key(self) -> str:
        settings = self.simulation.settings
        return json.dumps(
            {"seed": settings.seed, "params": settings.parameters, "sizes": list(settings.convergence_sizes)},
            sort_keys=True,
        )

    def has_convergence(self) -> bool:
        return self._convergence is not None and self._convergence_key == self._current_convergence_key()

    def convergence_table(self, force: bool = False) -> pd.DataFrame:
        """Resultados para n = 100, 1 000, 10 000 y 100 000 (se reutilizan si nada cambió)."""
        if force or not self.has_convergence():
            self._convergence = self.comparison.convergence_experiment(
                self.simulation.models, self.simulation.random_service, self.simulation.settings.convergence_sizes
            )
            self._convergence_key = self._current_convergence_key()
        return self._convergence

    def convergence_interpretation(self) -> list[str]:
        return self.comparison.interpret_convergence(self.convergence_table())
