"""Genera correos sintéticos de confirmación de booking con sus entidades anotadas.

Cada correo sale de una plantilla. Las plantillas 0 a 6 se usan para entrenar y probar;
las 7 a 9 se guardan aparte para ver qué pasa con formatos que el modelo nunca vio.
"""
import random
from datetime import date, timedelta

from .catalogos import (ALIAS_CLASE, NAVES, NAVIERAS, PUERTOS_MUNDO, PUERTOS_PERU,
                        PUERTOS_TRANSBORDO)
from .datos import quitar_marcas

MESES_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre"]

PLANTILLAS = {
    0: ["Dear customer,\nWe are pleased to confirm booking no. {b} with {n}.\nVessel/Voyage: {v} / {voy}\n"
        "Port of Loading: {pol}\nPort of Discharge: {pod}\nETD: {etd}   ETA: {eta}\nEquipment: {eq}\n"
        "Documentation cut-off: {cut}\nBest regards,\nCustomer Service",
        "Dear Sirs,\nPlease find below the confirmation of booking {b} ({n}).\nVessel: {v} voy. {voy}\n"
        "POL: {pol}\nPOD: {pod}\nETD: {etd} / ETA: {eta}\nEquipment: {eq}\nCut-off: {cut}\nKind regards"],
    1: ["Estimado cliente:\nConfirmamos la reserva {b} de {n} para el embarque de {eq} desde {pol} "
        "con destino a {pod}.\nNave: {v}, viaje {voy}. Zarpe estimado (ETD): {etd}. Llegada estimada: {eta}.\n"
        "Cierre documentario: {cut}.\nSaludos cordiales",
        "Buenos días:\nLe confirmamos el booking {b} con {n}: {eq} desde {pol} hacia {pod}.\n"
        "Nave {v} viaje {voy}, ETD {etd}, ETA {eta}.\nEl cierre documentario es el {cut}.\nAtentamente"],
    2: ["hi team, bkg {b} ok. {n} {v} etd {etd} {pol} -> {pod}, {eq}. cut off {cut}. thx",
        "hello, booking {b} confirmed w/ {n}, vsl {v}, etd {etd}, {pol} to {pod}, {eq}. vgm cut {cut}. br"],
    3: ["N° Booking: {b}\nLínea naviera: {n}\nBuque: {v}\nPuerto de embarque: {pol}\n"
        "Puerto de destino: {pod}\nTransbordo: {tr}\nFecha de zarpe: {etd}\nFecha de arribo: {eta}\n"
        "Contenedores: {eq}\nRef. cliente: {po}",
        "Booking N°: {b}\nNaviera: {n}\nBuque / Viaje: {v} / {voy}\nPuerto de carga: {pol}\n"
        "Puerto de descarga: {pod}\nZarpe: {etd}\nArribo: {eta}\nEquipos: {eq}\nOrden de compra: {po}"],
    4: ["Booking {b} has been confirmed by {n}. Your cargo ({eq}) will load at {pol} on board {v} "
        "sailing {etd}, transshipping at {tr} before arriving at {pod} on {eta}. Please submit the VGM before {cut}.",
        "We confirm that {n} accepted booking {b}. The {eq} will be loaded at {pol} on the {v}, departing {etd}, "
        "with transshipment in {tr} and arrival at {pod} around {eta}."],
    5: ["Asunto: Modificación booking {b}\nSe informa que {n} cambió la nave a {v}. Nuevo ETD {etd}. "
        "Ruta {pol} - {pod} sin cambios. Equipo: {eq}. La fecha anterior era {cut}.",
        "Asunto: Cambio de nave - reserva {b}\n{n} comunica que el embarque pasa a la nave {v} con zarpe {etd}. "
        "Se mantiene la ruta {pol} - {pod} con transbordo en {tr}. Equipo: {eq}. El zarpe original era {cut}."],
    6: ["BOOKING CONFIRMATION\nCarrier: {n} | Booking: {b}\nRoute: {pol} to {pod} via {tr}\n"
        "Vsl: {v} | ETD {etd} | ETA {eta}\nEqp: {eq}\nVGM cut-off: {cut}\nCustomer ref: {po}",
        "BOOKING CONFIRMED\nLine: {n}\nRef: {b}\nFrom {pol} to {pod} (T/S {tr})\nVessel {v} - ETD {etd} - ETA {eta}\n"
        "Units: {eq}\nCY cut-off: {cut}"],
    # Plantillas nuevas: solo se usan para la prueba de generalización
    7: ["Hola Ana, te paso los datos: {n} nos dio el booking {b}. Sale de {pol} el {etd} en la {v} "
        "y llega a {pod} aprox. el {eta}. Son {eq}. Ojo que el cut-off es el {cut}.",
        "Hola Luis, ya tenemos espacio: booking {b} con {n}. Embarcamos {eq} en {pol} el {etd}, nave {v}, "
        "llegada a {pod} el {eta}. Hay que entregar el VGM hasta el {cut}."],
    8: ["Please note your reservation {b} ({n}) is booked on {v}. Loading port {pol}, destination {pod}. "
        "Departure {etd}. Containers requested: {eq}. Free time at destination: 14 days.",
        "Your reservation {b} with {n} is now confirmed on {v}. Loading at {pol}, discharge at {pod} "
        "via {tr}. Departure date {etd}, estimated arrival {eta}. Containers: {eq}."],
    9: ["RESERVA={b}; LINEA={n}; MN={v}; ORIGEN={pol}; DESTINO={pod}; SALIDA={etd}; EQUIPOS={eq}; ETA={eta}",
        "RESERVA:{b} | LINEA:{n} | MN:{v} | ORIGEN:{pol} | DESTINO:{pod} | TRANSBORDO:{tr} | SALIDA:{etd} | EQUIPOS:{eq}"],
}
PLANTILLAS_CONOCIDAS = [0, 1, 2, 3, 4, 5, 6]
PLANTILLAS_NUEVAS = [7, 8, 9]
ESPANOL = {1, 3, 5, 7, 9}


def _numero_booking(r):
    d = lambda k: "".join(r.choice("0123456789") for _ in range(k))
    L = lambda k: "".join(r.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(k))
    return r.choice([d(9), L(3) + d(7), "EBKG" + d(8), d(3) + L(3) + d(6)])


def _fecha(r, f, espanol):
    formatos_en = [f"{f.day:02d}/{f.month:02d}/{f.year}", f"{f.day:02d}-{MESES_EN[f.month - 1]}-{f.year}",
                   f"{MESES_EN[f.month - 1]} {f.day}, {f.year}", f.isoformat()]
    formatos_es = [f"{f.day:02d}/{f.month:02d}/{f.year}", f"{f.day} de {MESES_ES[f.month - 1]} de {f.year}",
                   f"{f.day:02d}.{f.month:02d}.{f.year}", f.isoformat()]
    return r.choice(formatos_es if espanol else formatos_en)


def _equipo(r, espanol):
    n = r.choice([1, 1, 2, 2, 3, 4, 5])
    tipo = r.choice(["20DV", "40DV", "40HC", "40HC", "20RF", "40RF"])
    tam, clase = tipo[:2], tipo[2:]
    alias = r.choice(ALIAS_CLASE[clase])
    opciones = [f"{n} x {tam}{alias}", f"{n}x{tam}{alias}", f"{n} x {tam}' {alias}", f"{tam}{alias} x {n}"]
    if espanol:
        opciones.append(f"{n} cont. {tam}{alias}")
    return r.choice(opciones)


def _puerto(r, nombre):
    pais = {"Callao": "Peru", "Paita": "Peru", "Matarani": "Peru", "Chancay": "Peru"}.get(nombre)
    opciones = [nombre, nombre.upper()]
    if pais:
        opciones.append(f"{nombre}, {pais}")
    return r.choice(opciones)


def generar_correo(r, plantilla, idx):
    espanol = plantilla in ESPANOL
    minusculas = plantilla == 2
    exporta = r.random() < 0.6
    peru, mundo = r.choice(PUERTOS_PERU), r.choice(PUERTOS_MUNDO)
    pol, pod = (peru, mundo) if exporta else (mundo, peru)
    tr = r.choice([p for p in PUERTOS_TRANSBORDO if p not in (pol, pod)])
    etd = date(2027, 1, 1) + timedelta(days=r.randrange(0, 300))
    eta = etd + timedelta(days=r.randrange(12, 40))
    cut = etd - timedelta(days=r.randrange(2, 6))

    valores = {
        "b": ("BOOKING", _numero_booking(r)),
        "n": ("NAVIERA", r.choice(NAVIERAS)),
        "v": ("NAVE", r.choice(NAVES)),
        "pol": ("POL", _puerto(r, pol)),
        "pod": ("POD", _puerto(r, pod)),
        "etd": ("ETD", _fecha(r, etd, espanol)),
        "eq": ("EQUIPO", _equipo(r, espanol)),
    }
    distractores = {
        "eta": _fecha(r, eta, espanol), "cut": _fecha(r, cut, espanol), "tr": _puerto(r, tr),
        "voy": f"{r.randrange(100, 999)}{r.choice('NSEW')}", "po": f"PO-{r.randrange(10000, 99999)}",
    }
    campos = {}
    for k, (etq, val) in valores.items():
        val = val.lower() if minusculas else val
        campos[k] = f"[[{etq}|{val}]]"
    for k, val in distractores.items():
        campos[k] = val.lower() if minusculas else val

    texto_plantilla = r.choice(PLANTILLAS[plantilla])
    if minusculas:
        texto_plantilla = texto_plantilla.lower()
    marcado = texto_plantilla.format(**campos)
    texto, entidades = quitar_marcas(marcado)
    return {"id": f"t{plantilla}-{idx:04d}", "plantilla": plantilla, "texto": texto,
            "entidades": entidades}


def generar(n_por_plantilla=110, n_nuevas=70, semilla=2027):
    r = random.Random(semilla)
    conocidos, nuevos = [], []
    for p in PLANTILLAS_CONOCIDAS:
        conocidos += [generar_correo(r, p, i) for i in range(n_por_plantilla)]
    for p in PLANTILLAS_NUEVAS:
        nuevos += [generar_correo(r, p, i) for i in range(n_nuevas)]
    return conocidos, nuevos
