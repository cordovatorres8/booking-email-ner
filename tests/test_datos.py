import random

from ner.datos import etiquetas_bio, quitar_marcas, tokenizar, tramos_desde_bio
from ner.generador import PLANTILLAS, generar_correo


def test_quitar_marcas_posiciones():
    texto, ent = quitar_marcas("Booking [[BOOKING|253814907]] con [[NAVIERA|CMA CGM]].")
    assert texto == "Booking 253814907 con CMA CGM."
    assert [(e, texto[a:b]) for e, a, b in ent] == [("BOOKING", "253814907"), ("NAVIERA", "CMA CGM")]


def test_fecha_es_un_solo_token():
    toks = [t for t, *_ in tokenizar("ETD 18/04/2027, ETA 2027-05-02 o 07-Jul-2027")]
    assert "18/04/2027" in toks and "2027-05-02" in toks and "07-Jul-2027" in toks


def test_bio_ida_y_vuelta_en_todas_las_plantillas():
    r = random.Random(0)
    for p in PLANTILLAS:
        for i in range(20):
            c = generar_correo(r, p, i)
            toks = tokenizar(c["texto"])
            etq = etiquetas_bio(toks, c["entidades"])
            assert sorted(tramos_desde_bio(toks, etq), key=lambda x: x[1]) == \
                sorted(map(tuple, c["entidades"]), key=lambda x: x[1])
