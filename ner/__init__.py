"""Laboratorio: extracción de datos de correos de booking con NER (etiquetado BIO)."""

ENTIDADES = ["BOOKING", "NAVIERA", "NAVE", "POL", "POD", "ETD", "EQUIPO"]
ETIQUETAS = ["O"] + [f"{p}-{e}" for e in ENTIDADES for p in ("B", "I")]
