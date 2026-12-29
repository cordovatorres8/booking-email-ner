"""Clasificador de tokens (regresión logística) y decodificación BIO con Viterbi."""
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from .datos import etiquetas_bio, tokenizar, tramos_desde_bio
from .rasgos import rasgos_correo


def preparar(correos):
    X, y, grupos = [], [], []
    for c in correos:
        toks = tokenizar(c["texto"])
        X += rasgos_correo(toks, c["texto"])
        y += etiquetas_bio(toks, c["entidades"])
        grupos.append(len(toks))
    return X, y, grupos


def matriz_permitidas(etiquetas):
    """permitida[a, b] = True si la etiqueta b puede venir después de a en BIO.

    Regla: I-X solo puede seguir a B-X o a I-X. Todo lo demás está permitido.
    """
    n = len(etiquetas)
    ok = np.ones((n, n), dtype=bool)
    for b, eb in enumerate(etiquetas):
        if eb.startswith("I-"):
            tipo = eb[2:]
            for a, ea in enumerate(etiquetas):
                ok[a, b] = ea in (f"B-{tipo}", f"I-{tipo}")
    inicio_ok = np.array([not e.startswith("I-") for e in etiquetas])
    return ok, inicio_ok


def viterbi(log_p, permitidas, inicio_ok):
    """Secuencia de etiquetas válida (BIO) con mayor suma de log-probabilidades.

    log_p: matriz (tokens x etiquetas) con log P(etiqueta | token).
    """
    T, K = log_p.shape
    menos_inf = -1e18
    trans = np.where(permitidas, 0.0, menos_inf)
    puntaje = np.where(inicio_ok, log_p[0], menos_inf)
    atras = np.zeros((T, K), dtype=int)
    for t in range(1, T):
        cand = puntaje[:, None] + trans          # (anterior, actual)
        atras[t] = cand.argmax(axis=0)
        puntaje = cand.max(axis=0) + log_p[t]
    ruta = [int(puntaje.argmax())]
    for t in range(T - 1, 0, -1):
        ruta.append(int(atras[t, ruta[-1]]))
    return ruta[::-1]


class ExtractorNER:
    def __init__(self):
        self.vec = DictVectorizer()
        # Regresión logística multiclase con la regularización por defecto de scikit-learn
        self.clf = LogisticRegression(max_iter=2000)

    def entrenar(self, correos):
        X, y, _ = preparar(correos)
        self.clf.fit(self.vec.fit_transform(X), y)
        self.clases = list(self.clf.classes_)
        self.permitidas, self.inicio_ok = matriz_permitidas(self.clases)
        return self

    def etiquetar(self, texto, metodo="viterbi"):
        toks = tokenizar(texto)
        if not toks:
            return toks, [], None
        p = self.clf.predict_proba(self.vec.transform(rasgos_correo(toks, texto)))
        if metodo == "token":
            idx = p.argmax(axis=1)
        else:
            idx = viterbi(np.log(np.clip(p, 1e-12, 1)), self.permitidas, self.inicio_ok)
        return toks, [self.clases[i] for i in idx], p

    def extraer(self, texto, metodo="viterbi"):
        """Entidades (etiqueta, inicio, fin) y confianza media de cada una."""
        toks, etqs, p = self.etiquetar(texto, metodo)
        tramos = tramos_desde_bio(toks, etqs)
        conf = []
        col = {e: i for i, e in enumerate(self.clases)}
        for tipo, a, b in tramos:
            ids = [k for k, (_, ta, tb) in enumerate(toks) if ta >= a and tb <= b]
            conf.append(float(np.mean([p[k, col[etqs[k]]] for k in ids])))
        return tramos, conf

