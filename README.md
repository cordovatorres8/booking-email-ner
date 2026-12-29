# booking-email-ner

**Extraer los datos de un correo de booking con un modelo de reconocimiento de entidades (NER), paso a paso y sin claves de API.**

Quien trabaja en comercio exterior recibe todos los días confirmaciones de reserva (booking) de las navieras: unas en inglés, otras en español, unas ordenadas como formulario y otras escritas como un chat. Copiar a mano el número de booking, la naviera, la nave, los puertos, la fecha de zarpe y los contenedores a un Excel o al sistema toma tiempo y se presta a errores.

En este proyecto entrenamos un modelo pequeño que lee el correo y marca cada dato, lo comparamos con reglas hechas a mano (expresiones regulares) y medimos con honestidad cuándo funciona y cuándo no.

![Correo con las entidades que encontró el modelo](reports/ejemplo_resaltado.png)

## Qué vas a aprender

- Qué es **NER** (reconocimiento de entidades con nombre) y cómo se convierte en un problema de clasificación con etiquetas **BIO**.
- Cómo armar **rasgos** (features) de texto sin listas de palabras: forma de la palabra, sufijos y palabras vecinas.
- Entrenar una **regresión logística** que decide la etiqueta de cada palabra.
- Usar el algoritmo de **Viterbi** para que las etiquetas formen entidades válidas.
- Evaluar como se hace en NER: **F1 a nivel de entidad**, con límites exactos.
- Medir la **generalización**: el modelo se prueba con formatos de correo que nunca vio y con correos escritos a mano.
- Pasar lo extraído a datos limpios: fecha ISO, código de puerto **UN/LOCODE** y tipo de contenedor **ISO 6346**, con una lista de cosas para revisar.

## Cómo funciona

```mermaid
flowchart LR
    S["Generador de correos<br/>10 plantillas"] --> T["Correos anotados<br/>etiquetas BIO"]
    T --> D
    A["Correo nuevo<br/>texto libre"] --> B["Tokenizar<br/>palabras, signos y fechas"]
    B --> C["Rasgos de cada token<br/>forma, sufijos, vecinos"]
    C --> D["Regresión logística<br/>probabilidad de cada etiqueta"]
    D --> E["Viterbi<br/>secuencia BIO válida"]
    E --> F["Entidades<br/>BOOKING, POL, ETD..."]
    F --> G["Normalizar y validar<br/>fecha ISO, UN/LOCODE, ISO 6346"]
    G --> H["Registro JSON<br/>y lista para revisar"]
```

## Los datos

Los correos son **sintéticos**: los genera `ner/generador.py` con números de booking, naves y fechas inventados (los formatos se parecen a los reales, pero no son de ninguna naviera). Cada correo trae sus respuestas anotadas, así sabemos qué debió encontrar el modelo.

| Conjunto | Correos | Para qué sirve |
|---|---:|---|
| Plantillas conocidas | 770 (7 plantillas x 110) | 616 para entrenar y 154 para probar |
| Plantillas nuevas | 210 (3 plantillas x 70) | Probar con formatos que el modelo nunca vio |
| Correos escritos a mano | 12 (82 entidades) | Probar con correos más parecidos a la vida real |

Las 7 entidades que buscamos:

| Entidad | Qué es | Ejemplo |
|---|---|---|
| `BOOKING` | Número de reserva | `EBKG90311275` |
| `NAVIERA` | Línea naviera | `Hapag-Lloyd` |
| `NAVE` | Nombre del buque | `PACIFIC DAWN` |
| `POL` | Puerto de carga (*port of loading*) | `Callao, Peru` |
| `POD` | Puerto de descarga (*port of discharge*) | `Rotterdam` |
| `ETD` | Fecha estimada de zarpe | `18/04/2027` |
| `EQUIPO` | Cantidad y tipo de contenedor | `3 x 40' RH` |

Para que no sea un juego de "buscar la única fecha", los correos traen **distractores**: la fecha de llegada (ETA), el cierre documentario o *cut-off*, el puerto de transbordo, el número de viaje y la orden de compra. Todos esos deben quedar sin marcar.

Los correos escritos a mano están en `data/correos_manuales.txt` con este formato, que también puedes usar para anotar los tuyos:

```text
Te confirmo que [[NAVIERA|Hapag-Lloyd]] aceptó la reserva [[BOOKING|HLC7204418]].
```

## El método, paso a paso

### 1. De entidades a etiquetas BIO

Cada palabra (token) recibe una etiqueta: `B-` si **empieza** una entidad, `I-` si **sigue dentro** de ella y `O` si está **fuera**.

| Token | `desde` | `San` | `Antonio` | `con` | `destino` | `a` | `Callao` |
|---|---|---|---|---|---|---|---|
| Etiqueta | `O` | `B-POL` | `I-POL` | `O` | `O` | `O` | `B-POD` |

Con 7 entidades salen 15 etiquetas (`O` más un `B-` y un `I-` por entidad). Así, encontrar entidades se vuelve clasificar cada token.

### 2. Tokenizar

`ner/datos.py` corta el texto en palabras y signos, con una excepción útil: las fechas con números (`18/04/2027`, `2027-04-18`, `18-Apr-2027`) quedan como **un solo token**. En una primera versión las fechas se partían en `18`, `/`, `04`, `/`, `2027` y el modelo a veces se quedaba con `18/04` sin el año.

### 3. Rasgos de cada token

`ner/rasgos.py` describe cada token con un diccionario de rasgos:

- la palabra en minúsculas, con los dígitos cambiados por `0` (así `18` y `04` se ven igual);
- su **forma**: `Callao` es `Xx`, `EBKG90311275` es `Xd`, `18/04/2027` es `d/d/d`;
- prefijo y sufijo de 3 letras, largo, si está en mayúsculas o empieza una línea;
- las 3 palabras de cada lado y la forma de las 2 más cercanas de cada lado.

El modelo **no tiene listas de puertos ni de navieras**: aprende del contexto (`Port of Loading:`, `desde`, `con destino a`, `ETD`).

### 4. Regresión logística

`ner/modelo.py` entrena una regresión logística multiclase de scikit-learn sobre esos rasgos. Para cada token calcula la probabilidad de cada etiqueta:

$$
P(y_t = k \mid x_t) = \frac{\exp\left(w_k^\top \phi(x_t)\right)}{\sum_{j} \exp\left(w_j^\top \phi(x_t)\right)}
$$

donde $\phi(x_t)$ son los rasgos del token $t$ y $w_k$ los pesos aprendidos para la etiqueta $k$.

### 5. Viterbi: etiquetas que tengan sentido juntas

Si elegimos la etiqueta más probable de cada token por separado ("token a token"), pueden salir secuencias imposibles, como un `I-ETD` después de una `O`. La regla BIO dice que `I-X` solo puede venir después de `B-X` o de `I-X`.

Viterbi busca, entre todas las secuencias que respetan esa regla, la de mayor probabilidad total:

$$
\hat{y}_{1:T} = \arg\max_{y_{1:T} \text{ que respeta BIO}} \sum_{t=1}^{T} \log P(y_t \mid x_t)
$$

No hace falta probar todas las combinaciones. Se avanza token por token guardando el mejor puntaje para llegar a cada etiqueta:

$$
\delta_t(k) = \log P(y_t = k \mid x_t) + \max_{j \to k \text{ permitida}} \delta_{t-1}(j)
$$

y al final se recorre el camino hacia atrás. La prueba `tests/test_modelo.py` comprueba que da la misma respuesta que probar todas las combinaciones en secuencias cortas.

### 6. Normalizar y validar

`ner/normalizar.py` convierte lo extraído en un registro limpio:

- fechas en cualquier formato a `AAAA-MM-DD` (las fechas con números se leen como día/mes/año);
- puertos a su código UN/LOCODE (`Callao` es `PECLL`, `Rotterdam` es `NLRTM`);
- contenedores a cantidad, tipo y código ISO 6346 (`2 x 40' HQ` es 2 contenedores `40HC`, código `45G1`).

Además arma una lista `revisar` cuando falta un campo, cuando una entidad salió con confianza menor a 0.80 (promedio de la probabilidad de sus tokens), cuando el puerto no está en el catálogo o cuando el puerto de carga y el de descarga son el mismo.

### 7. Evaluar a nivel de entidad

Una entidad cuenta como acierto solo si la etiqueta **y** los límites coinciden exactamente. Marcar `18/04` cuando la respuesta era `18/04/2027` es un error.

$$
P = \frac{VP}{\text{entidades predichas}}, \qquad R = \frac{VP}{\text{entidades reales}}, \qquad F_1 = \frac{2PR}{P + R}
$$

donde $VP$ son las entidades acertadas.

La línea base son reglas regex (`ner/regex_base.py`), escritas como lo haría alguien que revisó algunos correos tipo formulario (`Port of Loading: ...`, `desde ... con destino a ...`) más una lista de navieras.

## Resultados

F1 total a nivel de entidad (`reports/metricas.md`):

| Conjunto | Correos | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|---:|
| Plantillas conocidas (prueba) | 154 | 0.750 | 0.993 | 0.999 |
| Plantillas nuevas | 210 | 0.365 | 0.800 | 0.858 |
| Correos escritos a mano | 12 | 0.634 | 0.824 | 0.861 |

Porcentaje de correos con **todas** las entidades exactas:

| Conjunto | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|
| Plantillas conocidas (prueba) | 16.2 % | 95.5 % | 99.4 % |
| Plantillas nuevas | 0.0 % | 17.6 % | 26.2 % |
| Correos escritos a mano | 8.3 % | 25.0 % | 33.3 % |

![F1 por entidad y método](reports/f1_por_entidad.png)

Qué nos dicen los números:

- **Con formatos conocidos el modelo es casi perfecto** (F1 0.999). Pero eso solo demuestra que aprendió esas plantillas.
- **Con formatos nuevos baja a 0.858**, y apenas 26.2 % de los correos sale completo. Esta es la cifra que importa si lo vas a usar con correos reales.
- **Viterbi mejora o iguala al modelo token a token en todas las entidades**: sube el F1 total de 0.800 a 0.858 en plantillas nuevas, sobre todo en `ETD`, `POL` y `POD`, donde el modelo token a token deja entidades cortadas o etiquetas sueltas.
- **Las reglas regex se caen fuera de su formato**: en plantillas nuevas no aciertan ni una nave, ni un puerto, ni un ETD. La excepción es `NAVIERA`, donde la lista cerrada de navieras da F1 1.000 y supera al modelo. Cuando existe una lista confiable, conviene combinarla con el modelo.
- **La fecha de zarpe es lo más difícil** (F1 0.545 en plantillas nuevas), porque el correo trae varias fechas y lo que distingue al ETD es la palabra que lo acompaña (`sale el`, `SALIDA=`, `Departure`), que el modelo no vio al entrenar.

### ¿Cuántos correos hace falta anotar?

![Curva de aprendizaje](reports/curva_aprendizaje.png)

Con 100 correos el modelo ya llega a F1 0.978 en las plantillas conocidas. En las plantillas nuevas sube hasta unos 400 correos (0.856) y luego casi no se mueve (0.858 con 616). **Más correos del mismo estilo no ayudan: hace falta variedad.** Si lo aplicas en tu trabajo, anota pocos correos de muchas navieras y clientes distintos antes que muchos de uno solo.

### Errores en los correos escritos a mano

La lista completa está al final de `reports/metricas.md`. Los errores caen en pocos grupos:

- **Palabras guía que nunca vio**: `Origen:`, `ORIGEN=`, `Salida de Lirquen el ...`. El modelo no marca el puerto ni la fecha.
- **Nombres que contienen otro nombre**: en `Nave: CMA CGM BELEM` el modelo marca `CMA CGM` como naviera en vez de la nave completa.
- **Transbordo y destino**: en "transshipping in Busan, final destination Yokohama" toma Busan como destino.
- **Fechas escritas con palabras**: de `2 de febrero de 2027` solo marca `2 de`.
- **Correos informales en minúsculas** como "la maersk me dice que sale el 05-may-2027 de matarani": se pierden varias entidades.

### ¿El sistema avisa cuando se equivoca?

| Conjunto | Correos con algún error | De esos, marcados para revisar | Correos sin errores | De esos, marcados para revisar |
|---|---:|---:|---:|---:|
| Plantillas conocidas (prueba) | 1 | 1 | 153 | 5 |
| Plantillas nuevas | 155 | 155 | 55 | 55 |
| Correos escritos a mano | 8 | 8 | 4 | 4 |

Ningún correo con errores pasó sin aviso. En los formatos conocidos casi no hay falsas alarmas (5 de 153). En los formatos nuevos el modelo duda de todo y pide revisar todos los correos, incluso los que sacó bien. Eso es útil: la lista `revisar` funciona como una alarma de "este formato es nuevo para mí", que es justo cuando conviene anotar algunos de esos correos y volver a entrenar.

Ejemplo de registro limpio (`outputs/extracciones_manuales.json`):

```json
{
  "id": "manual-01",
  "booking": "HLC7204418",
  "naviera": "Hapag-Lloyd",
  "nave": "AURORA CHALLENGER",
  "pol": {"nombre": "Paita", "locode": "PEPAI", "pais": "Perú"},
  "pod": {"nombre": "Rotterdam", "locode": "NLRTM", "pais": "Países Bajos"},
  "etd": "2027-04-18",
  "equipos": [{"cantidad": 3, "tipo": "40RF", "iso6346": "45R1"}],
  "revisar": ["POL 'Paita' con confianza baja (0.53)", "ETD '18/04/2027' con confianza baja (0.52)"]
}
```

## Cómo replicarlo

1. Clona el repositorio y entra a la carpeta.

   ```bash
   git clone https://github.com/cordovatorres8/booking-email-ner.git
   cd booking-email-ner
   ```

2. Crea un entorno virtual e instala las librerías. Necesitas Python 3.10 o más reciente.

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # Mac o Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Genera los correos sintéticos.

   ```bash
   python 01_generar_datos.py
   ```

4. Entrena, evalúa y genera los reportes y gráficos (tarda alrededor de un minuto).

   ```bash
   python 02_entrenar_y_evaluar.py
   ```

5. Prueba el extractor con un correo.

   ```bash
   python 03_extraer.py ejemplos/correo.txt
   python 03_extraer.py --texto "hola, booking 482915736 con MSC, sale de Paita el 12/05/2027 a Rotterdam, 1 x 40HC"
   ```

   El primer correo se parece a los de entrenamiento y sale completo. El segundo está escrito como chat: el modelo toma Paita como destino y no encuentra la fecha, y la lista `revisar` lo avisa (falta `pol`, falta `etd`, hay más de un POD).

6. Corre las pruebas.

   ```bash
   pytest
   ```

## Estructura

```text
booking-email-ner/
├── 01_generar_datos.py          # crea data/*.jsonl
├── 02_entrenar_y_evaluar.py     # entrena, compara métodos, guarda reports/ y outputs/
├── 03_extraer.py                # extrae los datos de un correo nuevo
├── requirements.txt
├── pytest.ini
├── ner/
│   ├── catalogos.py             # puertos (UN/LOCODE), navieras, naves y tipos ISO 6346
│   ├── generador.py             # plantillas y generador de correos anotados
│   ├── datos.py                 # anotaciones, tokenizador y etiquetas BIO
│   ├── rasgos.py                # rasgos de cada token
│   ├── modelo.py                # regresión logística y Viterbi
│   ├── regex_base.py            # línea base con reglas
│   ├── normalizar.py            # fechas, puertos, equipos y validaciones
│   ├── evaluacion.py            # precisión, recall y F1 por entidad
│   └── graficos.py              # imágenes de reports/
├── data/                        # correos sintéticos y correos escritos a mano
├── ejemplos/correo.txt
├── reports/                     # métricas y gráficos
├── outputs/                     # registros JSON de los correos escritos a mano
└── tests/
```

## Cómo llevarlo a tu trabajo

1. Junta 30 a 50 correos reales de distintas navieras y quítales los datos sensibles.
2. Anótalos en `data/mis_correos.txt` con el formato `[[ETIQUETA|valor]]`, separando cada correo con una línea `---`. El archivo está en `.gitignore` para que no se suba por error.
3. Vuelve a correr `python 02_entrenar_y_evaluar.py`: si el archivo existe, sus correos se suman al entrenamiento.
4. Usa `03_extraer.py` y revisa a mano todo lo que salga en la lista `revisar`.

## Ideas para seguir

- Cambiar la regresión logística por un **CRF** (campo aleatorio condicional), que aprende también qué etiqueta suele seguir a otra.
- Probar un modelo preentrenado (spaCy o un transformer multilingüe) y ver cuánto mejora con formatos nuevos.
- Combinar el modelo con listas cerradas (navieras, puertos) donde las reglas ganan.
- Comparar con un modelo de lenguaje grande que devuelva JSON, usando este mismo conjunto de prueba para medirlo.

## Glosario

- **Booking**: reserva de espacio en un buque que confirma la naviera.
- **POL / POD**: puerto de carga y puerto de descarga.
- **ETD / ETA**: fecha estimada de zarpe y de llegada.
- **Cut-off**: fecha límite para entregar documentos o la carga antes del zarpe.
- **VGM**: peso bruto verificado del contenedor, obligatorio antes de embarcar.
- **Transbordo**: puerto intermedio donde la carga cambia de buque.
- **UN/LOCODE**: código de 5 caracteres de Naciones Unidas para puertos y ciudades (país + lugar).
- **ISO 6346**: norma de contenedores; su código de tamaño y tipo dice, por ejemplo, que `45G1` es un contenedor de 40 pies *high cube* de uso general.
- **NER**: reconocimiento de entidades con nombre; encontrar y clasificar trozos de texto.
- **F1**: media armónica entre precisión (cuánto de lo marcado es correcto) y recall (cuánto de lo correcto se marcó).
