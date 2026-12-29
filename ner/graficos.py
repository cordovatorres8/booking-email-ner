"""Gráficos del laboratorio (se guardan como PNG en reports/)."""
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from . import ENTIDADES

COLORES = {"BOOKING": "#f4a261", "NAVIERA": "#2a9d8f", "NAVE": "#8ab17d", "POL": "#4c8bf5",
           "POD": "#e76f51", "ETD": "#b388eb", "EQUIPO": "#e9c46a"}
METODOS = {"regex": ("Reglas (regex)", "#9e9e9e"), "token": ("Modelo token a token", "#7fb3d5"),
           "viterbi": ("Modelo + Viterbi", "#1f4e79")}


def f1_por_entidad(resultados, ruta):
    conjuntos = [("nuevas", "Plantillas que el modelo nunca vio"), ("manuales", "Correos escritos a mano")]
    fig, ejes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    x = np.arange(len(ENTIDADES) + 1)
    ancho = 0.27
    for eje, (clave, titulo) in zip(ejes, conjuntos):
        for k, (m, (nombre, color)) in enumerate(METODOS.items()):
            res = resultados[clave][m]
            valores = [res["por_entidad"][e][2] for e in ENTIDADES] + [res["total"][2]]
            eje.bar(x + (k - 1) * ancho, valores, ancho, label=nombre, color=color)
        eje.set_xticks(x, ENTIDADES + ["TOTAL"], rotation=30)
        eje.set_ylim(0, 1.05)
        eje.set_title(titulo)
        eje.grid(axis="y", alpha=0.3)
        eje.axvline(len(ENTIDADES) - 0.5, color="#cccccc", lw=1)
    ejes[0].set_ylabel("F1 por entidad")
    ejes[1].legend(loc="lower left", fontsize=9)
    fig.suptitle("F1 a nivel de entidad (etiqueta y límites exactos)", fontsize=13)
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def curva_aprendizaje(tamanos, curvas, ruta):
    fig, eje = plt.subplots(figsize=(8, 4.6))
    estilos = {"prueba": ("Plantillas conocidas (prueba)", "#1f4e79", "o"),
               "nuevas": ("Plantillas nuevas", "#e76f51", "s"),
               "manuales": ("Correos escritos a mano", "#2a9d8f", "^")}
    for clave, (nombre, color, marca) in estilos.items():
        eje.plot(tamanos, curvas[clave], marker=marca, color=color, label=nombre)
    eje.set_xscale("log")
    eje.set_xticks(tamanos, [str(t) for t in tamanos])
    eje.set_xlabel("Correos de entrenamiento (escala logarítmica)")
    eje.set_ylabel("F1 total (modelo + Viterbi)")
    eje.set_ylim(0, 1.02)
    eje.grid(alpha=0.3)
    eje.legend(loc="lower right")
    eje.set_title("¿Cuántos correos anotados hacen falta?")
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def correo_resaltado(texto, tramos, ruta, titulo, ancho_linea=78):
    """Dibuja el correo con cada entidad pintada de su color."""
    # Partimos el texto en líneas cortas, recordando la posición de cada carácter
    lineas, pos = [], 0
    for parrafo in texto.split("\n"):
        partes = textwrap.wrap(parrafo, ancho_linea) or [""]
        inicio = pos
        for parte in partes:
            k = texto.find(parte, inicio) if parte else inicio
            lineas.append((parte, k))
            inicio = k + len(parte)
        pos += len(parrafo) + 1
    paso_pulg = 0.42
    alto = 1.0 + (len(lineas) - 1) * paso_pulg + 1.0
    fig = plt.figure(figsize=(11, alto))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    renderer = fig.canvas.get_renderer()
    paso = paso_pulg / alto
    ax.text(0.02, 1 - 0.45 / alto, titulo, fontsize=12, weight="bold", va="center")
    y = 1 - 1.0 / alto + paso
    for linea, k0 in lineas:
        y -= paso
        x = 0.02
        cortes = sorted({0, len(linea)} | {max(0, min(len(linea), a - k0)) for _, a, b in tramos}
                        | {max(0, min(len(linea), b - k0)) for _, a, b in tramos})
        for c1, c2 in zip(cortes, cortes[1:]):
            trozo = linea[c1:c2]
            if not trozo:
                continue
            etq = next((e for e, a, b in tramos if a <= k0 + c1 and k0 + c2 <= b), None)
            caja = dict(boxstyle="round,pad=0.15", fc=COLORES[etq], ec="none", alpha=0.85) if etq else None
            t = ax.text(x, y, trozo, fontsize=10.5, family="DejaVu Sans Mono", va="center", bbox=caja)
            ext = t.get_window_extent(renderer=renderer)
            x += ext.width / fig.bbox.width
    # Leyenda
    xl = 0.02
    for e in ENTIDADES:
        t = ax.text(xl, 0.4 / alto, f" {e} ", fontsize=9, va="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc=COLORES[e], ec="none"))
        xl += t.get_window_extent(renderer=renderer).width / fig.bbox.width + 0.012
    fig.savefig(ruta, dpi=130)
    plt.close(fig)
