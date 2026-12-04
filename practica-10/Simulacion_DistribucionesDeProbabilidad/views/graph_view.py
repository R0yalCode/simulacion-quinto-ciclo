"""
Archivo: views/graph_view.py

Descripción:
Construye con Matplotlib el gráfico de una distribución: el histograma normalizado de
las muestras (o las frecuencias relativas, si es discreta), la densidad o función de
masa teórica y las líneas de la media experimental y la media teórica.

Entradas:
- model: distribución de models/distributions.py.
- samples: muestras generadas; summary: resumen de models/statistics_model.py.
- path: archivo PNG de salida; show: si se abre además una ventana.

Salidas:
- build_figure: la figura de Matplotlib (se usa también en las pruebas).
- plot_distribution: un archivo PNG en outputs/graphs/ y, si se pide y hay entorno
  gráfico, una ventana.

Relación con otros módulos:
- Lo usa controllers/simulation_controller.py.
"""
import matplotlib.pyplot as plt
import numpy as np

VISIBLE_MASS = 0.9995     # en soportes no acotados se muestra el 99.9 % central


def can_show():
    """True si Matplotlib puede abrir ventanas (backend interactivo)."""
    return plt.get_backend().lower() not in ("agg", "pdf", "ps", "svg", "cairo", "template")


def build_figure(model, samples, summary):
    """Construye el gráfico de una distribución y devuelve (figura, ejes)."""
    fig, ax = plt.subplots(figsize=(10, 6))
    dist = model.scipy_dist()
    n = summary["n"]

    if model.discrete:
        # Frecuencia relativa observada de cada valor k frente a P(X = k) teórica.
        ks = np.arange(0, int(max(samples.max(), dist.ppf(VISIBLE_MASS))) + 1)
        observed = np.bincount(samples.astype(np.int64), minlength=ks.size)[: ks.size] / n
        ax.bar(ks, observed, width=0.6, alpha=0.6, label=f"Frecuencia relativa observada (n = {n})")
        ax.vlines(ks, 0, model.density(ks), color="C3")
        ax.plot(ks, model.density(ks), "o", color="C3", label="P(X = k) teórica")
        ax.set_xlim(-0.6, ks[-1] + 0.6)
        ax.set_xlabel("k (número de eventos)")
        ax.set_ylabel("Probabilidad P(X = k)")
    else:
        # Zona visible del eje X: el soporte si es finito; si no, el 99.9 % central.
        low, high = dist.support()
        lo = low if np.isfinite(low) else float(dist.ppf(1 - VISIBLE_MASS))
        hi = high if np.isfinite(high) else float(dist.ppf(VISIBLE_MASS))
        # Las líneas de la media experimental y teórica deben quedar siempre dentro del gráfico.
        lo = min(lo, summary["mean"], summary["mean_theo"])
        hi = max(hi, summary["mean"], summary["mean_theo"])
        # Barras de igual ancho sobre TODOS los datos, para que density=True use las n muestras.
        width = (hi - lo) / 60
        bins = np.arange(samples.min(), samples.max() + width, width)
        # Genera el histograma normalizado de las muestras obtenidas.
        ax.hist(samples, bins=bins, density=True, alpha=0.55, edgecolor="white",
                label=f"Histograma (n = {n})")
        # Evalúa y dibuja la densidad teórica f(x).
        x = np.linspace(lo, hi, 600)
        ax.plot(x, model.density(x), color="C3", linewidth=2, label="Densidad teórica f(x)")
        ax.set_xlim(lo, hi)
        ax.set_xlabel("x (valor de la variable aleatoria)")
        ax.set_ylabel("Densidad de probabilidad")

    # Líneas verticales de la media experimental y de la media teórica.
    ax.axvline(summary["mean"], color="C1", linestyle="--", linewidth=1.8,
               label=f"Media experimental = {summary['mean']:.6f}")
    ax.axvline(summary["mean_theo"], color="C2", linestyle=":", linewidth=2.2,
               label=f"Media teórica = {summary['mean_theo']:.6f}")
    ax.plot([], [], " ", label=f"Varianza experimental = {summary['var']:.6f}")
    ax.plot([], [], " ", label=f"Varianza teórica = {summary['var_theo']:.6f}")

    ax.set_title(f"Distribución {model.name} ({model.parameters_text()})\n"
                 f"Método: {model.method} · n = {n}")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.35)          # espacio libre para la leyenda
    ax.legend(fontsize=8.5, loc="upper right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig, ax


def plot_distribution(model, samples, summary, path, show=False):
    """Guarda el gráfico en `path` y, si show es True y hay entorno gráfico, lo muestra."""
    fig, _ = build_figure(model, samples, summary)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    if show and can_show():
        plt.show()                                   # bloquea hasta cerrar la ventana
    plt.close(fig)
