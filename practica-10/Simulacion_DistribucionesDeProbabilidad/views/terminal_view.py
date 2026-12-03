"""VISTA: menú, lectura validada de datos y mensajes en la terminal."""
from __future__ import annotations

import textwrap
from typing import Iterable, Mapping, Sequence

from models.applications_model import Application
from models.control_questions_model import ControlQuestion

LINE = "=" * 53
THIN = "-" * 53
TEXT_WIDTH = 96

MENU_OPTIONS: tuple[tuple[int, str], ...] = (
    (1, "Generar muestras de las nueve distribuciones."),
    (2, "Generar muestras de una distribución específica."),
    (3, "Ejecutar algoritmo de aceptación-rechazo."),
    (4, "Calcular medidas estadísticas."),
    (5, "Mostrar comparación teórica vs experimental."),
    (6, "Generar los nueve gráficos."),
    (7, "Visualizar un gráfico individual."),
    (8, "Consultar aplicaciones en Computación."),
    (9, "Exportar resultados a CSV y Excel."),
    (10, "Generar informe completo."),
    (11, "Ejecutar simulación completa."),
    (12, "Mostrar parámetros y modelos matemáticos."),
    (13, "Preguntas de control."),
    (14, "Configurar tamaño de muestra y semilla."),
    (15, "Salir."),
)
EXIT_OPTION = 15


class UserExit(Exception):
    """El usuario cerró la entrada estándar (Ctrl+D) o pidió salir."""


class TerminalView:
    """Toda la interacción con el usuario pasa por esta clase."""

    # ------------------------------------------------------------------ lectura de datos
    @staticmethod
    def _input(prompt: str) -> str:
        try:
            return input(prompt).strip()
        except EOFError as error:
            raise UserExit from error

    def read_option(self, prompt: str, valid: Iterable[int]) -> int:
        """Pide un número hasta que pertenezca a `valid`; nunca termina el programa por error."""
        valid = sorted(set(valid))
        while True:
            text = self._input(prompt)
            if text.lstrip("-").isdigit() and int(text) in valid:
                return int(text)
            self.error(f"Opción no válida: «{text}». Ingrese uno de estos valores: {self._ranges(valid)}.")

    @staticmethod
    def _ranges(values: Sequence[int]) -> str:
        if values == list(range(values[0], values[-1] + 1)):
            return f"{values[0]} a {values[-1]}"
        return ", ".join(map(str, values))

    def read_int(self, prompt: str, minimum: int, maximum: int, default: int | None = None) -> int:
        suffix = f" [Enter = {default}]" if default is not None else ""
        while True:
            text = self._input(f"{prompt}{suffix}: ").replace(" ", "").replace("_", "")
            if not text and default is not None:
                return default
            if text.lstrip("-").isdigit() and minimum <= int(text) <= maximum:
                return int(text)
            self.error(f"Ingrese un número entero entre {minimum:,} y {maximum:,}.".replace(",", " "))

    def confirm(self, prompt: str, default: bool = False) -> bool:
        hint = "S/n" if default else "s/N"
        while True:
            text = self._input(f"{prompt} ({hint}): ").lower()
            if not text:
                return default
            if text in ("s", "si", "sí", "y", "yes"):
                return True
            if text in ("n", "no"):
                return False
            self.error("Responda 's' (sí) o 'n' (no).")

    def choose(self, title: str, options: Sequence[tuple[str, str]], extra: Sequence[tuple[str, str]] = ()) -> str | None:
        """Menú numerado de opciones (clave, etiqueta). Devuelve la clave elegida o None (0 = volver)."""
        self.section(title)
        entries = list(options) + list(extra)
        for number, (_, label) in enumerate(entries, start=1):
            print(f"  {number:>2}. {label}")
        print("   0. Volver al menú principal")
        choice = self.read_option("\n  Seleccione una opción: ", range(0, len(entries) + 1))
        return None if choice == 0 else entries[choice - 1][0]

    def pause(self) -> None:
        self._input("\n  Presione Enter para volver al menú principal...")

    # ------------------------------------------------------------------ mensajes
    @staticmethod
    def header() -> None:
        print("\n" + LINE)
        print("       PRÁCTICA 10 - SIMULACIÓN COMPUTACIONAL")
        print("       ANÁLISIS DE DISTRIBUCIONES DE PROBABILIDAD")
        print("       UNIVERSIDAD NACIONAL DE LOJA")
        print("       CARRERA DE COMPUTACIÓN")
        print(LINE)

    def main_menu(self, status: str) -> None:
        self.header()
        print(f" {status}")
        print(THIN)
        for number, label in MENU_OPTIONS:
            print(f" {number:>2}. {label}")
        print(LINE)

    @staticmethod
    def section(title: str) -> None:
        print(f"\n{THIN}\n  {title.upper()}\n{THIN}")

    @staticmethod
    def info(message: str) -> None:
        print(f"  [i] {message}")

    @staticmethod
    def success(message: str) -> None:
        print(f"  [OK] {message}")

    @staticmethod
    def warning(message: str) -> None:
        print(f"  [!] {message}")

    @staticmethod
    def error(message: str) -> None:
        print(f"  [ERROR] {message}")

    @staticmethod
    def paragraph(text: str, indent: int = 2, bullet: str = "") -> None:
        prefix = " " * indent
        print(textwrap.fill(text, width=TEXT_WIDTH, initial_indent=prefix + bullet,
                            subsequent_indent=prefix + " " * len(bullet)))

    def bullet_list(self, lines: Iterable[str]) -> None:
        for line in lines:
            self.paragraph(line, bullet="• ")

    # ------------------------------------------------------------------ contenidos
    def show_formulas(self, title: str, formulas: Mapping[str, str], theory: Mapping[str, float]) -> None:
        print(f"\n  ▸ {title}")
        for label, text in formulas.items():
            self.paragraph(f"{label}: {text}", indent=4)
        values = " | ".join(f"{name} = {value:.6f}" for name, value in theory.items())
        self.paragraph(f"Valores teóricos: {values}", indent=4)

    def show_application(self, name: str, app: Application) -> None:
        print(f"\n  ▸ {name}: {app.title}")
        self.paragraph(f"Fenómeno: {app.phenomenon}", indent=4)
        self.paragraph(f"Por qué esta distribución: {app.justification}", indent=4)
        self.paragraph(f"Variable aleatoria: {app.random_variable}", indent=4)
        self.paragraph(f"Parámetros: {app.parameters}", indent=4)

    def show_question(self, item: ControlQuestion) -> None:
        print()
        self.paragraph(f"{item.number}. {item.question}")
        self.paragraph(item.answer, indent=5)
