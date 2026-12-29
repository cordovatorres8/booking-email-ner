from ner.evaluacion import evaluar, prf
from ner.normalizar import equipo, fecha_iso, normalizar, puerto


def test_fechas():
    for t in ["15/01/2027", "15-Jan-2027", "Jan 15, 2027", "15 de enero de 2027", "2027-01-15", "15.01.2027"]:
        assert fecha_iso(t) == "2027-01-15"
    assert fecha_iso("31/02/2027") is None


def test_equipos():
    assert equipo("2 x 40' HQ") == {"cantidad": 2, "tipo": "40HC", "iso6346": "45G1"}
    assert equipo("1x20GP") == {"cantidad": 1, "tipo": "20DV", "iso6346": "22G1"}
    assert equipo("40RH x 3") == {"cantidad": 3, "tipo": "40RF", "iso6346": "45R1"}


def test_puertos():
    assert puerto("Callao, Peru")["locode"] == "PECLL"
    assert puerto("SAN ANTONIO")["locode"] == "CLSAI"
    assert puerto("Puerto Inventado")["locode"] is None


def test_normalizar_marca_lo_raro():
    texto = "Booking ABC1234567 de Puerto X a Puerto X"
    reg = normalizar(texto, [("BOOKING", 8, 18), ("POL", 22, 30), ("POD", 33, 41)])
    assert reg["booking"] == "ABC1234567"
    assert "POL y POD son el mismo puerto" in reg["revisar"]
    assert "falta etd" in reg["revisar"]


def test_prf_y_evaluar():
    assert prf(1, 2, 2) == (0.5, 0.5, 0.5)
    correos = [{"texto": "x", "entidades": [("POL", 0, 5), ("POD", 6, 9)]}]
    res = evaluar(correos, lambda t: [("POL", 0, 5), ("POD", 6, 8)])  # POD con un límite mal
    assert res["por_entidad"]["POL"][2] == 1.0 and res["por_entidad"]["POD"][2] == 0.0
