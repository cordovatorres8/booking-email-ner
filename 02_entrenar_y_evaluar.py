"""Paso 2: entrena el extractor, lo compara con las reglas regex y guarda reportes."""
import json
import os
import random

import joblib

from ner import ENTIDADES
from ner.datos import leer_jsonl, leer_manuales
from ner.evaluacion import evaluar
from ner.graficos import correo_resaltado, curva_aprendizaje, f1_por_entidad
from ner.modelo import ExtractorNER
from ner.normalizar import normalizar
from ner.regex_base import extraer_regex

os.makedirs("reports", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("modelos", exist_ok=True)

conocidos = leer_jsonl("data/correos_sinteticos.jsonl")
nuevas = leer_jsonl("data/correos_plantillas_nuevas.jsonl")
manuales = leer_manuales("data/correos_manuales.txt")

# 80 % entrenamiento / 20 % prueba dentro de cada plantilla conocida
r = random.Random(7)
entreno, prueba = [], []
for p in sorted({c["plantilla"] for c in conocidos}):
    grupo = [c for c in conocidos if c["plantilla"] == p]
    r.shuffle(grupo)
    corte = int(0.8 * len(grupo))
    entreno += grupo[:corte]
    prueba += grupo[corte:]
# Si anotaste correos propios en data/mis_correos.txt (mismo formato que los manuales), se suman al entrenamiento
if os.path.exists("data/mis_correos.txt"):
    propios = leer_manuales("data/mis_correos.txt")
    entreno += propios
    print(f"Se agregaron {len(propios)} correos propios al entrenamiento")
print(f"Entrenamiento: {len(entreno)} correos | prueba: {len(prueba)} | "
      f"plantillas nuevas: {len(nuevas)} | manuales: {len(manuales)}")

modelo = ExtractorNER().entrenar(entreno)
joblib.dump(modelo, "modelos/extractor.joblib")

metodos = {
    "regex": extraer_regex,
    "token": lambda t: modelo.extraer(t, "token")[0],
    "viterbi": lambda t: modelo.extraer(t, "viterbi")[0],
}
conjuntos = {"prueba": prueba, "nuevas": nuevas, "manuales": manuales}
resultados = {c: {m: evaluar(datos, f) for m, f in metodos.items()} for c, datos in conjuntos.items()}

# Tabla resumen
nombres = {"prueba": "Plantillas conocidas (prueba)", "nuevas": "Plantillas nuevas", "manuales": "Correos a mano"}
lineas = ["## F1 total a nivel de entidad", "",
          "| Conjunto | Correos | Reglas (regex) | Modelo token a token | Modelo + Viterbi |",
          "|---|---:|---:|---:|---:|"]
for c, datos in conjuntos.items():
    fila = " | ".join(f"{resultados[c][m]['total'][2]:.3f}" for m in metodos)
    lineas.append(f"| {nombres[c]} | {len(datos)} | {fila} |")
lineas += ["", "## Correos con todas las entidades exactas", "",
           "| Conjunto | Reglas (regex) | Modelo token a token | Modelo + Viterbi |", "|---|---:|---:|---:|"]
for c in conjuntos:
    fila = " | ".join(f"{100 * resultados[c][m]['correos_perfectos']:.1f} %" for m in metodos)
    lineas.append(f"| {nombres[c]} | {fila} |")
for c in ("nuevas", "manuales"):
    lineas += ["", f"## F1 por entidad: {nombres[c].lower()}", "",
               "| Entidad | Reglas (regex) | Modelo token a token | Modelo + Viterbi |", "|---|---:|---:|---:|"]
    for e in ENTIDADES:
        fila = " | ".join(f"{resultados[c][m]['por_entidad'][e][2]:.3f}" for m in metodos)
        lineas.append(f"| {e} | {fila} |")

# ¿Las observaciones de revisión atrapan los correos con errores? (umbral de confianza 0.80)
lineas += ["", "## Revisión humana: correos que el sistema marca para revisar", "",
           "| Conjunto | Correos con algún error | De esos, marcados | Correos sin errores | De esos, marcados |",
           "|---|---:|---:|---:|---:|"]
revision = {}
for c, datos in conjuntos.items():
    malos = marcados_malos = buenos = marcados_buenos = 0
    for correo in datos:
        tramos, conf = modelo.extraer(correo["texto"])
        marcado = bool(normalizar(correo["texto"], tramos, conf)["revisar"])
        if set(tramos) == set(map(tuple, correo["entidades"])):
            buenos += 1
            marcados_buenos += marcado
        else:
            malos += 1
            marcados_malos += marcado
    revision[c] = {"con_error": malos, "con_error_marcados": marcados_malos,
                   "sin_error": buenos, "sin_error_marcados": marcados_buenos}
    lineas.append(f"| {nombres[c]} | {malos} | {marcados_malos} | {buenos} | {marcados_buenos} |")

# Errores del modelo en los correos escritos a mano
errores = ["", "## Errores del modelo + Viterbi en los correos escritos a mano", ""]
for c in manuales:
    pred = set(modelo.extraer(c["texto"])[0])
    oro = set(map(tuple, c["entidades"]))
    for e, a, b in sorted(oro - pred, key=lambda x: x[1]):
        errores.append(f"- {c['id']}: faltó {e} `{c['texto'][a:b]}`")
    for e, a, b in sorted(pred - oro, key=lambda x: x[1]):
        errores.append(f"- {c['id']}: sobra {e} `{c['texto'][a:b]}`")
if len(errores) == 3:
    errores.append("- Ninguno")

with open("reports/metricas.md", "w", encoding="utf-8") as f:
    f.write("# Resultados\n\n" + "\n".join(lineas + errores) + "\n")
with open("reports/metricas.json", "w", encoding="utf-8") as f:
    json.dump({"metricas": resultados, "revision": revision}, f, indent=2, ensure_ascii=False)

# Curva de aprendizaje
tamanos = [10, 25, 50, 100, 200, 400, len(entreno)]
r2 = random.Random(11)
orden = entreno[:]
r2.shuffle(orden)
curvas = {"prueba": [], "nuevas": [], "manuales": []}
for n in tamanos:
    m = ExtractorNER().entrenar(orden[:n])
    for c in curvas:
        curvas[c].append(evaluar(conjuntos[c], lambda t: m.extraer(t)[0])["total"][2])
with open("reports/curva_aprendizaje.json", "w", encoding="utf-8") as f:
    json.dump({"tamanos": tamanos, **curvas}, f, indent=2)

f1_por_entidad(resultados, "reports/f1_por_entidad.png")
curva_aprendizaje(tamanos, curvas, "reports/curva_aprendizaje.png")
ejemplo = manuales[1]
correo_resaltado(ejemplo["texto"], modelo.extraer(ejemplo["texto"])[0], "reports/ejemplo_resaltado.png",
                 "Lo que el modelo encontró en un correo escrito a mano")

# Registros limpios de los correos escritos a mano
registros = []
for c in manuales:
    tramos, conf = modelo.extraer(c["texto"])
    registros.append({"id": c["id"], **normalizar(c["texto"], tramos, conf)})
with open("outputs/extracciones_manuales.json", "w", encoding="utf-8") as f:
    json.dump(registros, f, indent=2, ensure_ascii=False)

print("\n".join(lineas[:8]))
print("\n".join(errores))
print("Curva de aprendizaje (nuevas):", [round(v, 3) for v in curvas["nuevas"]])
print("Listo: reports/ y outputs/")
