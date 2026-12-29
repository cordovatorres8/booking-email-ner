import numpy as np

from ner import ETIQUETAS
from ner.modelo import matriz_permitidas, viterbi


def test_viterbi_respeta_bio():
    permitidas, inicio_ok = matriz_permitidas(ETIQUETAS)
    rng = np.random.default_rng(1)
    for _ in range(200):
        p = rng.dirichlet(np.ones(len(ETIQUETAS)), size=12)
        ruta = [ETIQUETAS[k] for k in viterbi(np.log(p), permitidas, inicio_ok)]
        assert not ruta[0].startswith("I-")
        for a, b in zip(ruta, ruta[1:]):
            if b.startswith("I-"):
                assert a in ("B-" + b[2:], b)


def test_viterbi_igual_a_fuerza_bruta():
    """En secuencias cortas, Viterbi encuentra la misma ruta que probar todas."""
    import itertools
    etq = ["O", "B-POL", "I-POL"]
    permitidas, inicio_ok = matriz_permitidas(etq)
    rng = np.random.default_rng(2)
    for _ in range(50):
        lp = np.log(rng.dirichlet(np.ones(3), size=4))
        mejor, mejor_ruta = -np.inf, None
        for ruta in itertools.product(range(3), repeat=4):
            if not inicio_ok[ruta[0]] or not all(permitidas[a, b] for a, b in zip(ruta, ruta[1:])):
                continue
            s = sum(lp[t, k] for t, k in enumerate(ruta))
            if s > mejor:
                mejor, mejor_ruta = s, list(ruta)
        assert viterbi(lp, permitidas, inicio_ok) == mejor_ruta


def test_modelo_aprende_plantillas_conocidas():
    import random

    from ner.evaluacion import evaluar
    from ner.generador import generar_correo
    from ner.modelo import ExtractorNER

    r = random.Random(3)
    entreno = [generar_correo(r, p, i) for p in range(7) for i in range(25)]
    prueba = [generar_correo(r, p, 100 + i) for p in range(7) for i in range(5)]
    modelo = ExtractorNER().entrenar(entreno)
    assert evaluar(prueba, lambda t: modelo.extraer(t)[0])["total"][2] > 0.95
