"""CONTROLADOR: generación de muestras y estado de la simulación.

Guarda las muestras generadas junto con la semilla y los parámetros con que se obtuvieron.
Una muestra es VÁLIDA mientras la semilla y los parámetros actuales sean los mismos; así el menú
puede reutilizarla en lugar de generarla otra vez.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from config.settings import SimulationSettings
from models import (
    AcceptanceRejectionDistribution,
    AcceptanceRejectionReport,
    DistributionModel,
    SampleValidationError,
    create_models,
)
from services.export_service import SessionStore
from services.random_service import RandomService


@dataclass(frozen=True)
class SampleRecord:
    """Muestra generada y las condiciones en que se generó."""

    samples: np.ndarray
    seed: int
    parameters: dict
    elapsed_seconds: float
    acceptance_report: AcceptanceRejectionReport | None = None

    @property
    def n(self) -> int:
        return int(self.samples.size)

    def metadata(self) -> dict:
        return {
            "seed": self.seed,
            "n": self.n,
            "parameters": self.parameters,
            "elapsed_seconds": self.elapsed_seconds,
            "acceptance_report": self.acceptance_report.to_dict() if self.acceptance_report else None,
        }


class SimulationController:
    def __init__(self, settings: SimulationSettings | None = None, persist: bool = True) -> None:
        self.settings = settings or SimulationSettings()
        self.models: dict[str, DistributionModel] = create_models(self.settings.parameters)
        self.random_service = RandomService(self.settings.seed)
        self.store = SessionStore(self.settings.data_dir)
        self.persist = persist
        self._records: dict[str, SampleRecord] = {}

    # ------------------------------------------------------------------ consultas
    @property
    def keys(self) -> list[str]:
        return list(self.models)

    @property
    def acceptance_rejection_keys(self) -> list[str]:
        return [key for key, model in self.models.items() if isinstance(model, AcceptanceRejectionDistribution)]

    def is_valid(self, key: str, n: int | None = None) -> bool:
        """La muestra existe y fue generada con la semilla y parámetros actuales (y n, si se indica)."""
        record = self._records.get(key)
        if record is None:
            return False
        same_conditions = record.seed == self.settings.seed and record.parameters == self.models[key].params
        return same_conditions and (n is None or record.n == n)

    def valid_records(self) -> dict[str, SampleRecord]:
        return {key: self._records[key] for key in self.keys if self.is_valid(key)}

    def missing_keys(self) -> list[str]:
        return [key for key in self.keys if not self.is_valid(key)]

    def all_valid(self, n: int | None = None) -> bool:
        size = self.settings.sample_size if n is None else n
        return all(self.is_valid(key, size) for key in self.keys)

    def record(self, key: str) -> SampleRecord:
        if not self.is_valid(key):
            raise KeyError(f"No hay muestras válidas de {self.models[key].name}.")
        return self._records[key]

    def acceptance_reports(self) -> dict[str, AcceptanceRejectionReport]:
        return {
            key: record.acceptance_report
            for key, record in self.valid_records().items()
            if record.acceptance_report is not None
        }

    def status_text(self) -> str:
        valid = len(self.valid_records())
        size = f"{self.settings.sample_size:,}".replace(",", " ")
        return f"Semilla: {self.settings.seed} | n por distribución: {size} | Muestras válidas: {valid}/{len(self.keys)}"

    # ------------------------------------------------------------------ generación
    def generate(self, key: str, n: int | None = None, save: bool = True) -> SampleRecord:
        """Genera (siempre) la muestra de una distribución y la guarda."""
        if key not in self.models:
            raise KeyError(f"Distribución desconocida: {key!r}.")
        size = self.settings.sample_size if n is None else n
        model = self.models[key]
        result = model.generate(self.random_service.generator(key), size)
        record = SampleRecord(
            samples=result.samples,
            seed=self.settings.seed,
            parameters=dict(model.params),
            elapsed_seconds=result.elapsed_seconds,
            acceptance_report=result.acceptance_report,
        )
        self._records[key] = record
        if save:
            self._save_session()
        return record

    def generate_many(self, keys: list[str], n: int | None = None) -> dict[str, SampleRecord]:
        records = {key: self.generate(key, n, save=False) for key in keys}
        self._save_session()
        return records

    def generate_all(self, n: int | None = None) -> dict[str, SampleRecord]:
        return self.generate_many(self.keys, n)

    # ------------------------------------------------------------------ configuración
    def set_seed(self, seed: int) -> bool:
        """Cambia la semilla; devuelve True si cambió (las muestras anteriores dejan de ser válidas)."""
        seed = SimulationSettings.validate_seed(seed)
        if seed == self.settings.seed:
            return False
        self.settings.seed = seed
        self.random_service = RandomService(seed)
        self._records.clear()
        return True

    def set_sample_size(self, n: int) -> bool:
        """Cambia n; devuelve True si cambió (se descartan las muestras en memoria)."""
        n = SimulationSettings.validate_sample_size(n)
        if n == self.settings.sample_size:
            return False
        self.settings.sample_size = n
        self._records.clear()
        return True

    # ------------------------------------------------------------------ persistencia
    def _save_session(self) -> None:
        if not self.persist:
            return
        self.store.save(
            {key: record.samples for key, record in self._records.items()},
            {key: record.metadata() for key, record in self._records.items()},
        )

    def load_previous_session(self) -> int:
        """Recupera las muestras guardadas que coinciden con la semilla y parámetros actuales."""
        if not self.persist:
            return 0
        samples, metadata = self.store.load()
        loaded = 0
        for key, values in samples.items():
            info = metadata.get(key, {})
            model = self.models.get(key)
            if model is None or info.get("seed") != self.settings.seed or info.get("parameters") != model.params:
                continue
            try:
                model.validate_samples(values, int(info.get("n", -1)))
            except SampleValidationError:
                continue
            report = info.get("acceptance_report")
            self._records[key] = SampleRecord(
                samples=values,
                seed=info["seed"],
                parameters=info["parameters"],
                elapsed_seconds=float(info.get("elapsed_seconds", 0.0)),
                acceptance_report=AcceptanceRejectionReport.from_dict(report) if report else None,
            )
            loaded += 1
        return loaded
