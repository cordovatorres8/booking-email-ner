"""Lectura de correos anotados, tokenización y etiquetas BIO.

Las anotaciones van dentro del texto con la forma [[ETIQUETA|valor]], por ejemplo:
"Booking [[BOOKING|253814907]] con [[NAVIERA|Maersk]]".
"""
import json
import re

MARCA = re.compile(r"\[\[([A-Z]+)\|(.+?)\]\]")
# Las fechas con números (18/04/2027, 2027-04-18, 18-Apr-2027) quedan como un solo token;
# el resto se corta en palabras y signos.
TOKEN = re.compile(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}-[A-Za-z]{3}-\d{4}|\w+|[^\w\s]")


def quitar_marcas(texto_marcado):
    """Devuelve el texto limpio y la lista de entidades (etiqueta, inicio, fin)."""
    limpio, entidades, pos = [], [], 0
    largo = 0
    for m in MARCA.finditer(texto_marcado):
        antes = texto_marcado[pos:m.start()]
        limpio.append(antes)
        largo += len(antes)
        valor = m.group(2)
        entidades.append((m.group(1), largo, largo + len(valor)))
        limpio.append(valor)
        largo += len(valor)
        pos = m.end()
    limpio.append(texto_marcado[pos:])
    return "".join(limpio), entidades


def tokenizar(texto):
    """Lista de (token, inicio, fin) con posiciones de caracteres."""
    return [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(texto)]


def etiquetas_bio(tokens, entidades):
    """Asigna B-/I-/O a cada token según los tramos de caracteres anotados."""
    etiquetas = ["O"] * len(tokens)
    for etiqueta, ini, fin in entidades:
        dentro = [i for i, (_, a, b) in enumerate(tokens) if a >= ini and b <= fin]
        for k, i in enumerate(dentro):
            etiquetas[i] = ("B-" if k == 0 else "I-") + etiqueta
    return etiquetas


def tramos_desde_bio(tokens, etiquetas):
    """Convierte etiquetas BIO en entidades (etiqueta, inicio, fin) en caracteres.

    Un I- que no sigue a su B- abre una entidad nueva (criterio de conlleval).
    """
    tramos, actual = [], None
    for (tok, a, b), et in zip(tokens, etiquetas):
        if et == "O":
            if actual:
                tramos.append(tuple(actual))
            actual = None
            continue
        pref, tipo = et.split("-", 1)
        if pref == "I" and actual and actual[0] == tipo:
            actual[2] = b
        else:
            if actual:
                tramos.append(tuple(actual))
            actual = [tipo, a, b]
    if actual:
        tramos.append(tuple(actual))
    return tramos


def leer_jsonl(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def escribir_jsonl(ruta, filas):
    with open(ruta, "w", encoding="utf-8") as f:
        for fila in filas:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")


def leer_manuales(ruta):
    """Correos escritos a mano, separados por una línea con '---'."""
    with open(ruta, encoding="utf-8") as f:
        bloques = [b.strip("\n") for b in f.read().split("\n---\n")]
    filas = []
    for i, bloque in enumerate(b for b in bloques if b.strip()):
        texto, entidades = quitar_marcas(bloque)
        filas.append({"id": f"manual-{i + 1:02d}", "plantilla": "manual",
                      "texto": texto, "entidades": entidades})
    return filas
