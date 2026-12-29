"""Pasa el texto extraído a datos limpios y revisa que tengan sentido."""
import re
import unicodedata
from datetime import date

from .catalogos import PUERTOS, TIPOS_ISO

MESES = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8,
         "sep": 9, "oct": 10, "nov": 11, "dec": 12, "ene": 1, "abr": 4, "ago": 8, "dic": 12,
         "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
         "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def fecha_iso(texto):
    """'15/01/2027', '15-Jan-2027', 'Jan 15, 2027', '15 de enero de 2027' -> '2027-01-15'.
    Las fechas con números se leen como día/mes/año, la costumbre en Perú."""
    t = sin_tildes(texto.strip().lower())
    try:
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t):
            a, mes, d = map(int, m.groups())
        elif m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", t):
            d, mes, a = map(int, m.groups())
        elif m := re.fullmatch(r"(\d{1,2})[ -]([a-z]+)[ -](\d{4})", t):
            d, mes, a = int(m.group(1)), MESES[m.group(2)], int(m.group(3))
        elif m := re.fullmatch(r"([a-z]+) (\d{1,2}),? (\d{4})", t):
            mes, d, a = MESES[m.group(1)], int(m.group(2)), int(m.group(3))
        elif m := re.fullmatch(r"(\d{1,2}) de ([a-z]+)(?: del?)? (\d{4})", t):
            d, mes, a = int(m.group(1)), MESES[m.group(2)], int(m.group(3))
        else:
            return None
        return date(a, mes, d).isoformat()
    except (KeyError, ValueError):
        return None


def puerto(texto):
    """'CALLAO', 'Callao, Peru' -> {'nombre': 'Callao', 'locode': 'PECLL'}."""
    base = sin_tildes(texto.split(",")[0].strip().lower())
    if base in PUERTOS:
        locode, pais = PUERTOS[base]
        return {"nombre": base.title(), "locode": locode, "pais": pais}
    return {"nombre": texto.strip(), "locode": None, "pais": None}


def equipo(texto):
    """'2 x 40' HQ', '1x20GP', '40RH x 3' -> {'cantidad': 2, 'tipo': '40HC', 'iso6346': '45G1'}."""
    t = texto.upper().replace("'", " ")
    m = re.search(r"(?<!\d)(20|40)\s*(DV|GP|ST|DC|HC|HQ|RF|RH|REEFER)\b", t)
    if not m:
        return None
    tam = m.group(1)
    clase = {"GP": "DV", "ST": "DV", "DC": "DV", "HQ": "HC", "RH": "RF", "REEFER": "RF"}.get(m.group(2), m.group(2))
    resto = t[:m.start()] + " " + t[m.end():]
    n = re.search(r"(?<!\d)(\d{1,2})(?!\d)", resto)
    tipo = tam + clase
    return {"cantidad": int(n.group(1)) if n else 1, "tipo": tipo, "iso6346": TIPOS_ISO.get(tipo)}


def normalizar(texto, tramos, confianzas=None):
    """Arma el registro final del correo y la lista de observaciones para revisar."""
    reg = {"booking": None, "naviera": None, "nave": None, "pol": None, "pod": None,
           "etd": None, "equipos": []}
    obs = []
    confianzas = confianzas or [1.0] * len(tramos)
    for (etq, a, b), conf in zip(tramos, confianzas):
        valor = texto[a:b]
        if conf < 0.80:
            obs.append(f"{etq} '{valor}' con confianza baja ({conf:.2f})")
        if etq == "BOOKING":
            reg["booking"] = valor.upper()
        elif etq == "NAVIERA":
            reg["naviera"] = valor
        elif etq == "NAVE":
            reg["nave"] = valor.upper()
        elif etq in ("POL", "POD"):
            p = puerto(valor)
            if reg[etq.lower()] is not None:
                obs.append(f"hay más de un {etq}; se queda el primero")
                continue
            reg[etq.lower()] = p
            if p["locode"] is None:
                obs.append(f"{etq} '{valor}' no está en el catálogo de puertos")
        elif etq == "ETD":
            iso = fecha_iso(valor)
            reg["etd"] = iso
            if iso is None:
                obs.append(f"no se pudo leer la fecha ETD '{valor}'")
        elif etq == "EQUIPO":
            e = equipo(valor)
            if e:
                reg["equipos"].append(e)
            else:
                obs.append(f"no se pudo leer el equipo '{valor}'")
    for campo in ("booking", "naviera", "pol", "pod", "etd"):
        if reg[campo] is None:
            obs.append(f"falta {campo}")
    if not reg["equipos"]:
        obs.append("falta equipos")
    if reg["pol"] and reg["pod"] and reg["pol"]["nombre"] == reg["pod"]["nombre"]:
        obs.append("POL y POD son el mismo puerto")
    reg["revisar"] = obs
    return reg
