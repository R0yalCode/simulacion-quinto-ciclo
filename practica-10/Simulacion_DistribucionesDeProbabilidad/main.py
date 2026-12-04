"""
Archivo: main.py

Descripción:
Punto de entrada del programa. Crea el controlador del menú y lo ejecuta.

Entradas:
- Ninguna por línea de comandos: todo se elige en el menú de la terminal.
  Uso:  python3 main.py

Salidas:
- El menú interactivo con sus resultados en la terminal y los gráficos en outputs/graphs/.

Relación con otros módulos:
- Usa controllers/menu_controller.py (que coordina el modelo y las vistas).
- Si config/settings.py contiene parámetros inválidos, muestra el error y termina.
"""
from controllers.menu_controller import MenuController

if __name__ == "__main__":
    try:
        MenuController().run()
    except ValueError as error:          # parámetros inválidos en config/settings.py
        print(f"[ERROR] Configuración no válida: {error}")
