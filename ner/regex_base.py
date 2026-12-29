"""Línea base: reglas con expresiones regulares, como las escribiría alguien
que miró unos cuantos correos formales (etiqueta: valor) y armó patrones a mano."""
import re

from .catalogos import NAVIERAS

FECHA = (r"\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}-[A-Za-z]{3}-\d{4}"
         r"|[A-Za-z]{3} \d{1,2}, \d{4}|\d{1,2} de [a-z]+ de \d{4}")
EQUIPO = r"\d+\s*x\s*\d{2}'?\s*[A-Za-z]{2,6}|\d{2}[A-Za-z]{2,6}\s*x\s*\d+|\d+ cont\. \d{2}[A-Za-z]{2,6}"
VALOR = r"([^\n|]+?)\s*(?:\n|\||$)"

REGLAS = [
    ("BOOKING", re.compile(r"(?:booking|bkg|reserva)\s*(?:no\.|n°|nro\.?|:)?\s*([A-Z0-9]{8,14})\b", re.I)),
    ("NAVE", re.compile(r"(?:vessel/voyage|vessel|nave|buque(?: / viaje)?|vsl)\s*:\s*([A-Z][A-Z ]+?[A-Z])(?=\s*(?:/|\n|\||,|$))", re.I)),
    ("POL", re.compile(r"(?:port of loading|pol|puerto de embarque|puerto de carga)\s*:\s*" + VALOR, re.I)),
    ("POD", re.compile(r"(?:port of discharge|pod|puerto de destino|puerto de descarga)\s*:\s*" + VALOR, re.I)),
    ("POL", re.compile(r"(?:desde|from)\s+([A-Z][A-Za-z ]+?)\s+(?:con destino a|hacia|to)\s", re.I)),
    ("POD", re.compile(r"(?:con destino a|hacia|\bto)\s+([A-Z][A-Za-z ]+?)(?=[.,\n]|\s\(|$)")),
    ("ETD", re.compile(r"(?:etd|fecha de zarpe|zarpe)\s*(?:\(etd\))?\s*:?\s*(" + FECHA + ")", re.I)),
    ("EQUIPO", re.compile(r"(?:equipment|contenedores|equipos|eqp|equipo)\s*:\s*(" + EQUIPO + ")", re.I)),
]
NAVIERA = re.compile(r"\b(" + "|".join(re.escape(n) for n in sorted(NAVIERAS, key=len, reverse=True)) + r")\b", re.I)


def extraer_regex(texto):
    tramos, vistos = [], set()
    for etiqueta, patron in REGLAS:
        if etiqueta in vistos:
            continue
        m = patron.search(texto)
        if m:
            a, b = m.span(1)
            tramos.append((etiqueta, a, b))
            vistos.add(etiqueta)
    m = NAVIERA.search(texto)
    if m:
        tramos.append(("NAVIERA", m.start(1), m.end(1)))
    return tramos
