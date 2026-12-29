# Resultados

## F1 total a nivel de entidad

| Conjunto | Correos | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|---:|
| Plantillas conocidas (prueba) | 154 | 0.750 | 0.993 | 0.999 |
| Plantillas nuevas | 210 | 0.365 | 0.800 | 0.858 |
| Correos a mano | 12 | 0.634 | 0.824 | 0.861 |

## Correos con todas las entidades exactas

| Conjunto | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|
| Plantillas conocidas (prueba) | 16.2 % | 95.5 % | 99.4 % |
| Plantillas nuevas | 0.0 % | 17.6 % | 26.2 % |
| Correos a mano | 8.3 % | 25.0 % | 33.3 % |

## F1 por entidad: plantillas nuevas

| Entidad | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|
| BOOKING | 0.586 | 0.920 | 0.920 |
| NAVIERA | 1.000 | 0.910 | 0.910 |
| NAVE | 0.000 | 0.977 | 0.988 |
| POL | 0.000 | 0.618 | 0.748 |
| POD | 0.000 | 0.763 | 0.839 |
| ETD | 0.000 | 0.353 | 0.545 |
| EQUIPO | 0.228 | 0.943 | 0.945 |

## F1 por entidad: correos a mano

| Entidad | Reglas (regex) | Modelo token a token | Modelo + Viterbi |
|---|---:|---:|---:|
| BOOKING | 0.727 | 0.909 | 0.909 |
| NAVIERA | 1.000 | 0.800 | 0.833 |
| NAVE | 0.364 | 0.750 | 0.875 |
| POL | 0.400 | 0.800 | 0.800 |
| POD | 0.588 | 0.917 | 0.917 |
| ETD | 0.667 | 0.667 | 0.700 |
| EQUIPO | 0.375 | 0.880 | 0.960 |

## Revisión humana: correos que el sistema marca para revisar

| Conjunto | Correos con algún error | De esos, marcados | Correos sin errores | De esos, marcados |
|---|---:|---:|---:|---:|
| Plantillas conocidas (prueba) | 1 | 1 | 153 | 5 |
| Plantillas nuevas | 155 | 155 | 55 | 55 |
| Correos a mano | 8 | 8 | 4 | 4 |

## Errores del modelo + Viterbi en los correos escritos a mano

- manual-03: faltó NAVIERA `maersk`
- manual-03: faltó ETD `05-may-2027`
- manual-03: faltó POL `matarani`
- manual-03: faltó EQUIPO `2x20dv`
- manual-04: faltó POL `Busan`
- manual-04: faltó NAVE `CMA CGM BELEM`
- manual-04: faltó ETD `2 de febrero de 2027`
- manual-04: sobra NAVIERA `CMA CGM`
- manual-04: sobra ETD `2 de`
- manual-05: faltó POD `Yokohama`
- manual-05: sobra POD `Busan`
- manual-06: faltó NAVE `MSC AGRIGENTO`
- manual-06: sobra NAVIERA `MSC`
- manual-07: faltó BOOKING `COSU6390112`
- manual-07: faltó NAVIERA `COSCO`
- manual-07: faltó POL `Ningbo`
- manual-07: faltó ETD `30/09/2027`
- manual-08: faltó BOOKING `ZIMU2093374`
- manual-09: faltó POL `Lirquen`
- manual-09: faltó ETD `7 de octubre de 2027`
- manual-12: faltó ETD `Aug 22, 2027`
