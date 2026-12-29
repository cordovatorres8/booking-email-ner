"""Paso 3: extrae los datos de un correo nuevo.

Uso:
    python 03_extraer.py ejemplos/correo.txt
    python 03_extraer.py --texto "Booking 123456789 con Maersk ..."
"""
import argparse
import json

import joblib

from ner.normalizar import normalizar

parser = argparse.ArgumentParser(description="Extrae booking, naviera, nave, puertos, ETD y equipos de un correo")
parser.add_argument("archivo", nargs="?", help="archivo .txt con el correo")
parser.add_argument("--texto", help="texto del correo (en lugar de un archivo)")
args = parser.parse_args()
if not args.archivo and not args.texto:
    parser.error("indica un archivo o --texto")
texto = args.texto if args.texto else open(args.archivo, encoding="utf-8").read()

modelo = joblib.load("modelos/extractor.joblib")
tramos, conf = modelo.extraer(texto)
print("Entidades encontradas:")
for (etq, a, b), c in zip(tramos, conf):
    print(f"  {etq:<8} {texto[a:b]!r:<28} confianza {c:.2f}")
print("\nRegistro normalizado:")
print(json.dumps(normalizar(texto, tramos, conf), indent=2, ensure_ascii=False))
