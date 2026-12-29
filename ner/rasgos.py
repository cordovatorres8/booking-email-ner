"""Rasgos (features) de cada token para el clasificador.

El modelo no conoce listas de puertos ni de navieras: aprende de la forma de la palabra
y de las palabras que la rodean (ventana de 3 tokens a cada lado).
"""
import re


def forma(tok):
    """Resume la forma de la palabra: 'Callao' -> 'Xx', 'EBKG123' -> 'Xd', '2027' -> 'd'."""
    f = re.sub(r"[A-ZÁÉÍÓÚÑ]", "X", tok)
    f = re.sub(r"[a-záéíóúñ]", "x", f)
    f = re.sub(r"\d", "d", f)
    return re.sub(r"(.)\1+", r"\1", f)


def palabra(tok):
    """Minúsculas y cada dígito cambiado por 0: '18' y '04' se ven igual ('00')."""
    return re.sub(r"\d", "0", tok.lower())


def rasgos_token(toks, i, texto):
    tok = toks[i][0]
    low = palabra(tok)
    r = {
        "sesgo": 1.0,
        "w=" + low: 1.0,
        "forma=" + forma(tok): 1.0,
        "suf3=" + low[-3:]: 1.0,
        "pre3=" + low[:3]: 1.0,
        "largo=" + str(min(len(tok), 12)): 1.0,
    }
    if tok.isdigit():
        r["digitos=" + str(len(tok))] = 1.0
    if tok.isupper() and tok.isalpha():
        r["mayusculas"] = 1.0
    # Signo entre dos números, como las barras de 18/04/2027
    if not tok.isalnum() and 0 < i < len(toks) - 1 and toks[i - 1][0].isdigit() and toks[i + 1][0].isdigit():
        r["signo_entre_numeros"] = 1.0
    if tok[:1].isupper():
        r["inicial_mayuscula"] = 1.0
    # ¿Empieza una línea nueva? (útil en correos tipo formulario)
    ini = toks[i][1]
    if ini == 0 or texto[:ini].rstrip(" ").endswith("\n"):
        r["inicio_linea"] = 1.0
    for d in (-3, -2, -1, 1, 2, 3):
        j = i + d
        if 0 <= j < len(toks):
            r[f"w[{d}]=" + palabra(toks[j][0])] = 1.0
            if abs(d) <= 2:
                r[f"forma[{d}]=" + forma(toks[j][0])] = 1.0
        else:
            r[f"w[{d}]=<borde>"] = 1.0
    # Las dos palabras anteriores juntas ("port of", "de carga", "booking no")
    if i >= 2:
        r["w[-2:-1]=" + palabra(toks[i - 2][0]) + "_" + palabra(toks[i - 1][0])] = 1.0
    return r


def rasgos_correo(toks, texto):
    return [rasgos_token(toks, i, texto) for i in range(len(toks))]
