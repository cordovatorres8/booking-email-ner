"""Evaluación a nivel de entidad: una entidad cuenta como acierto solo si la
etiqueta y los límites (inicio y fin) coinciden exactamente con la anotación."""
from collections import Counter

from . import ENTIDADES


def contar(oro, pred):
    """Cuenta verdaderos positivos, predichos y reales por tipo de entidad."""
    vp, n_pred, n_oro = Counter(), Counter(), Counter()
    oro_s, pred_s = set(map(tuple, oro)), set(map(tuple, pred))
    for e, *_ in oro_s:
        n_oro[e] += 1
    for e, *_ in pred_s:
        n_pred[e] += 1
    for e, *_ in oro_s & pred_s:
        vp[e] += 1
    return vp, n_pred, n_oro


def prf(vp, n_pred, n_oro):
    p = vp / n_pred if n_pred else 0.0
    r = vp / n_oro if n_oro else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def evaluar(correos, extraer):
    """extraer(texto) -> lista de (etiqueta, inicio, fin)."""
    VP, NP, NO = Counter(), Counter(), Counter()
    correos_perfectos = 0
    for c in correos:
        pred = extraer(c["texto"])
        vp, n_pred, n_oro = contar(c["entidades"], pred)
        VP += vp
        NP += n_pred
        NO += n_oro
        if set(map(tuple, pred)) == set(map(tuple, c["entidades"])):
            correos_perfectos += 1
    por_entidad = {e: prf(VP[e], NP[e], NO[e]) for e in ENTIDADES}
    total = prf(sum(VP.values()), sum(NP.values()), sum(NO.values()))
    return {"total": total, "por_entidad": por_entidad,
            "correos_perfectos": correos_perfectos / len(correos)}
