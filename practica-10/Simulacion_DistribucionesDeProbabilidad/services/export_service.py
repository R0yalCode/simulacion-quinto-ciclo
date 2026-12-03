"""Exportación de resultados (CSV, Excel, Markdown) y persistencia de la sesión.

* CSV: separador coma, codificación UTF-8 con BOM (se abre bien en Excel/LibreOffice) y 6 decimales.
* Excel: un libro con varias hojas, encabezados en negrita, primera fila fija y anchos ajustados.
* Sesión: las muestras se guardan en data/results/ (archivo .npz + metadatos .json) para no tener
  que regenerarlas al volver a abrir el programa, siempre que la semilla y los parámetros coincidan.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from config.settings import DECIMALS

EXCEL_SHEET_MAX = 31          # límite de caracteres del nombre de una hoja de Excel
EXCEL_COLUMN_MAX_WIDTH = 60


class ExportService:
    """Escribe tablas y textos en disco."""

    @staticmethod
    def samples_dataframe(samples: Mapping[str, np.ndarray], names: Mapping[str, str]) -> pd.DataFrame:
        """Muestras en formato ancho: una columna por distribución (huecos si n difiere)."""
        return pd.DataFrame({names[key]: pd.Series(values) for key, values in samples.items()})

    @staticmethod
    def to_csv(table: pd.DataFrame, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(path, index=False, float_format=f"%.{DECIMALS}f", encoding="utf-8-sig")
        return path

    @staticmethod
    def to_excel(sheets: Mapping[str, pd.DataFrame], path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="1F4E78")
        number_format = "0." + "0" * DECIMALS
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for sheet_name, table in sheets.items():
                name = sheet_name[:EXCEL_SHEET_MAX]
                table.to_excel(writer, sheet_name=name, index=False)
                sheet = writer.sheets[name]
                sheet.freeze_panes = "A2"
                for cell in sheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = Alignment(wrap_text=True, vertical="center")
                for index, column in enumerate(table.columns, start=1):
                    letter = get_column_letter(index)
                    longest = max([len(str(column))] + [len(str(v)) for v in table[column].head(200)])
                    sheet.column_dimensions[letter].width = min(EXCEL_COLUMN_MAX_WIDTH, longest + 2)
                    if pd.api.types.is_float_dtype(table[column]):
                        for cell in sheet[letter][1:]:
                            cell.number_format = number_format
        return path

    @staticmethod
    def write_text(text: str, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class SessionStore:
    """Guarda y recupera las muestras generadas y sus metadatos."""

    SAMPLES_FILE = "muestras_sesion.npz"
    METADATA_FILE = "muestras_sesion.json"

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    @property
    def samples_path(self) -> Path:
        return self.folder / self.SAMPLES_FILE

    @property
    def metadata_path(self) -> Path:
        return self.folder / self.METADATA_FILE

    def save(self, samples: Mapping[str, np.ndarray], metadata: Mapping[str, dict]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.samples_path, **samples)
        self.metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> tuple[dict[str, np.ndarray], dict[str, dict]]:
        """Devuelve (muestras, metadatos); vacíos si no hay sesión guardada o está dañada."""
        if not (self.samples_path.exists() and self.metadata_path.exists()):
            return {}, {}
        try:
            metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            with np.load(self.samples_path) as data:
                samples = {key: data[key] for key in data.files if key in metadata}
        except (OSError, ValueError, KeyError):
            return {}, {}
        return samples, {key: metadata[key] for key in samples}
