"""Gráficos del README, a partir de exportado/. Uso: python herramientas/graficos.py

Requiere matplotlib: pip install -e ".[graficos]"
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "docs" / "img"
AZUL, TINTA, GRIS, REJILLA = "#257de0", "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": TINTA, "axes.edgecolor": REJILLA,
                     "xtick.color": GRIS, "ytick.color": TINTA, "svg.fonttype": "none"})  # fmt: skip


def cargar(nombre):
    return json.loads((RAIZ / "exportado" / f"{nombre}.json").read_text(encoding="utf-8"))


def rotular(fig, titulo, subtitulo, fuente):
    fig.text(0.02, 0.955, titulo, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitulo, fontsize=10, color=GRIS, va="top")
    fig.text(0.02, 0.02, fuente, fontsize=8, color=GRIS)


def limpiar(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def por_habitante():
    doc = cargar("r1_registro_municipios")
    filas = sorted(doc["datos"], key=lambda f: f["inscritas_por_1000_hab"], reverse=True)[:12][::-1]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    fig.subplots_adjust(left=0.36, right=0.94, top=0.82, bottom=0.09)
    valores = [f["inscritas_por_1000_hab"] for f in filas]
    ax.barh([f"{f['municipio']}  ({f['isla']})" for f in filas], valores, color=AZUL, height=0.62)
    for i, v in enumerate(valores):
        ax.text(v + 1.5, i, f"{v:.0f}", va="center")
    limpiar(ax)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    rotular(
        fig,
        "Registered holiday rentals per 1,000 inhabitants",
        f"Top 12 of 88 municipalities, {doc['periodo']['fecha']}. Registered does not mean active.",
        "Source: Gobierno de Canarias (tourism register) and ISTAC (population). Own elaboration.",
    )
    fig.savefig(DESTINO / "registered-per-1000.png", dpi=160)


def evolucion():
    doc = cargar("h1_evolucion")
    serie = [f for f in doc["datos"] if f["nivel"] == "canarias"]
    meses = [mdates.datestr2num(f["mes"]) for f in serie]
    valores = [f["viviendas"] for f in serie]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=0.07, right=0.93, top=0.8, bottom=0.14)
    ax.plot(meses, valores, color=AZUL, linewidth=2, solid_capstyle="round")
    limpiar(ax)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="y", color=REJILLA, linewidth=0.8)
    ax.set_ylim(0, max(valores) * 1.18)
    ax.plot(meses[-1], valores[-1], "o", color=AZUL, markersize=7, markeredgecolor="white", markeredgewidth=1.5)
    ax.annotate(f"{valores[-1]:,}", (meses[-1], valores[-1]), xytext=(8, 0), textcoords="offset points", va="center")
    for f, x in zip(serie, meses, strict=True):
        if "viviendas" in (f["salto_en"] or ""):
            ax.axvline(x, color=GRIS, linewidth=1, linestyle=(0, (3, 3)))
            ax.annotate("unconfirmed\nseries break", (x, max(valores) * 1.16), xytext=(-6, 0), va="top",
                        textcoords="offset points", ha="right", fontsize=8.5, color=GRIS)  # fmt: skip
    rotular(
        fig,
        "Holiday rentals with recent bookings, Canary Islands",
        f"Homes booked at least once in the month or the previous one, monthly to {doc['periodo']['hasta']}",
        "Source: ISTAC, experimental holiday-rental statistics. Own elaboration.",
    )
    fig.savefig(DESTINO / "available-homes.png", dpi=160)


if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    por_habitante()
    evolucion()
