"""
Archivo: views/terminal_view.py

Descripción:
Contiene toda la interacción con la terminal: muestra el menú principal, lee y
valida los números que escribe el usuario e imprime mensajes y tablas.

Entradas:
- Texto escrito por el usuario (input) y los datos que el controlador quiere mostrar
  (títulos, encabezados y filas de tablas, mensajes).

Salidas:
- Opciones y números enteros ya validados.
- Texto formateado en la pantalla.

Relación con otros módulos:
- Lo usa controllers/menu_controller.py. No realiza cálculos.
"""
MENU_OPTIONS = (
    "Generar muestras de las nueve distribuciones.",
    "Generar muestras de una distribución específica.",
    "Ejecutar algoritmo de aceptación-rechazo.",
    "Calcular medidas estadísticas.",
    "Mostrar comparación teórica vs experimental.",
    "Generar los nueve gráficos.",
    "Visualizar un gráfico individual.",
    "Ejecutar simulación completa.",
    "Configurar tamaño de muestra y semilla.",
    "Salir.",
)
LINE = "=" * 60


def show_menu(status):
    print(f"\n{LINE}\n   PRÁCTICA 10 - SIMULACIÓN DE DISTRIBUCIONES DE PROBABILIDAD\n{LINE}")
    print(f" {status}\n{'-' * 60}")
    for number, label in enumerate(MENU_OPTIONS, start=1):
        print(f" {number:>2}. {label}")
    print(LINE)


def read_int(prompt, minimum, maximum, default=None):
    """Pide un entero dentro de [minimum, maximum]; repite la pregunta si no es válido."""
    suffix = f" [Enter = {default}]" if default is not None else ""
    while True:
        text = input(f"  {prompt}{suffix}: ").strip()
        if not text and default is not None:
            return default
        if text.lstrip("-").isdigit() and minimum <= int(text) <= maximum:
            return int(text)
        print(f"  [ERROR] Ingrese un número entero entre {minimum} y {maximum}.")


def choose(title, labels):
    """Submenú numerado; devuelve el índice elegido (desde 0) o None si se elige 0 (volver)."""
    section(title)
    for number, label in enumerate(labels, start=1):
        print(f"  {number:>2}. {label}")
    print("   0. Volver al menú principal")
    choice = read_int("Seleccione una opción", 0, len(labels))
    return None if choice == 0 else choice - 1


def section(title):
    print(f"\n{'-' * 60}\n  {title.upper()}\n{'-' * 60}")


def message(text, kind="i"):
    print(f"  [{kind}] {text}")


def _cell(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def table(title, headers, rows):
    """Imprime una tabla alineada: los reales con 6 decimales y None como «—»."""
    cells = [[_cell(v) for v in row] for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) for i, h in enumerate(headers)]
    print(f"\n  {title}\n  {'-' * len(title)}")
    print("  " + "  ".join(h.rjust(w) for h, w in zip(headers, widths)))
    for row in cells:
        print("  " + "  ".join(c.rjust(w) for c, w in zip(row, widths)))
