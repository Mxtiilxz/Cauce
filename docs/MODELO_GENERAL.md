# Modelo general: Kennedy y cualquier cruce, según la fuente de cada dato

CeroTaco aplica un solo método. Kennedy x Manquehue es el caso hecho a mano y calibrado; "Explorar Santiago"
repite los mismos pasos en automático para cualquier cruce semaforizado a nivel de Gran Santiago. Lo que cambia
entre uno y otro es de dónde sale cada dato, no el modelo.

## Pasos del método

| Paso | Kennedy x Manquehue | Cualquier cruce (Explorar) |
|---|---|---|
| 1. Red | YAML a mano (`configs/kennedy_manquehue.yaml`), dibujo sobre OSM (`gemelo/trazados_osm.py`) | OSM automático (`gemelo/red_osm.py`): nudo, brazos, pistas y velocidad máxima |
| 2. Demanda base | Supuesta y ajustada al mejor calce O3 (Kennedy 4.800 veh/h, salida 10 %) | Por clase de vía y pista, tomada de Kennedy y Vespucio (`gemelo/autoconfig.py`) |
| 3. Calibración | Velocidades típicas Mapbox/TomTom 5–11 oct 2026, razón v/v libre por enlace (O3, `evidence/`) | Velocidades típicas Mapbox por acceso (martes 03:00 vs 08:00) y demanda despejada con Webster (`gemelo/evidencia_cruce.py`, requiere `MAPBOX_TOKEN`) |
| 4. Semáforo | Ciclo y fases supuestos (sin dato UOCT) | Plantilla de 2 fases, ciclo 100 s supuesto |
| 5. Simulación | CTM punta AM y 24 h, Monte Carlo 10 réplicas, SUMO micro | CTM 24 h más espera en rojo (Webster, `gemelo/espera_semaforo.py`) |
| 6. Propuestas | C2: max-pressure (peso 2,5, verde mín. 35 s), bahía escolar, entrada escalonada | Max-pressure con 3 variantes (6 en estudio profundo) y reprogramación de ciclo; bahía si hay colegio a < 300 m |
| 7. Prueba de no traslado | Misma regla: demora +5 % o 5 veh-h, o fila +50 m en calles aledañas, falla | Igual; solo se recomienda una propuesta que no traslada |
| 8. Ficha | Costos M6, permisos y concesión en `docs/FICHA.md` | Catálogo `configs/catalogo_medidas.yaml` (cifras con fuente) redactado por IA o plantilla |

## Precisión frente a lo medido

Detalle en `resultados/precision_modelo.md` (PR 50). Kennedy se compara con Mapbox usando la razón v / v libre por tramo:

| Variante | RMSE | Sesgo |
|---|---|---|
| CTM sin espera de Webster | 0,287 | +0,17 |
| CTM con espera de Webster | 0,265 | −0,01 |

- La espera de Webster es lo que más acerca el modelo a lo medido en calles con semáforo, y Explorar ya la usa.
- En Kennedy y Vespucio es opcional (`parametros.espera_semaforo`, en false) hasta que Matii decida.
- Mover la demanda dentro de sus rangos no mejora el ajuste.
- El límite que queda viene del diagrama triangular (no da velocidades intermedias), de la falta de conteos y de la geometría de la rotonda.
- La recalibración no deja parámetros nuevos que Explorar deba heredar.

## Fuente de cada dato

| Dato | Fuente | Estado |
|---|---|---|
| Geometría, pistas, velocidad máxima, sentidos | OpenStreetMap (extracto Gran Santiago, ODbL) | Observado; si falta `lanes` o `maxspeed`, por clase de vía [SUPUESTO] |
| Semáforos y colegios | OpenStreetMap | Observado; puede faltar un semáforo en OSM |
| Comunas y autopista concesionada | OSM (límites comunales, nombre de la vía, pórticos) | Observado |
| Velocidades en punta y flujo libre | Mapbox driving-traffic (patrón típico) | Observado en Kennedy; en Explorar solo si el servidor tiene token |
| Demanda por acceso | Despejada de las velocidades (Webster) o por clase de vía | Estimada, no contada |
| Giros | 70 / 15 / 15 | [SUPUESTO] |
| Perfil horario 24 h | Forma de Kennedy | [SUPUESTO] |
| Matrícula escolar | MINEDUC, directorio 2025 (Kennedy) | Observado solo en Kennedy |
| Programación de semáforos | n/d, pedir a UOCT | Falta |
| Conteos por movimiento | n/d, pedir a la Dirección de Tránsito, SECTRA o conteo con video | Falta |
| Costos | Catálogo con fuente por cifra (M6, SERVIU Valparaíso 2025 como proxy) | Estimado; OPEX n/d |
| Valor social del tiempo | MDSF 2025, 3.126 CLP/h-pasajero | Precio social oficial |

Con cada dato que falta, el estudio sigue corriendo y la ficha dice qué dato es y a quién pedirlo
(`datos_del_estudio` en `servidor/pipeline.py`).

## Criterios para elegir las calles cuando el círculo abarca muchas

Se muestran en la app ("Calles simuladas" > "Cómo se eligen las calles") y salen de `CRITERIOS_SELECCION`
en `servidor/pipeline.py`:

1. Solo entran autopistas, avenidas principales y secundarias del extracto OSM. Las calles locales no entran.
2. Nudo: el cruce a nivel entre dos calles distintas más cercano al centro, dentro del 80 % del radio. Se prefiere el que tiene un semáforo OSM a menos de 35 m.
3. Calzadas separadas: las intersecciones a menos de 45 m forman un mismo nudo, y los tramos con rumbo a menos de 40° forman un mismo brazo. Si quedan más de 4 brazos, se juntan las calzadas de la misma calle con rumbo a menos de 50° (`servidor/profundo.py`).
4. En cada brazo y sentido se toma el tramo de mayor jerarquía que no sea ramal, luego el de más pistas y luego el más largo.
5. El eje principal del semáforo es la vía de mayor jerarquía OSM. Si empatan, es la de más pistas de entrada.
6. Las demás calles del cruce son aledañas: la prueba de no traslado vigila que su demora y su fila no suban.
7. Las velocidades medidas no cambian qué calles se eligen: fijan la demanda de cada acceso.
8. Un colegio a menos de 300 m no agrega calles: activa la punta escolar y la bahía en la calle secundaria.

Las calles del círculo que no llegan al cruce simulado se listan como "fuera del cruce simulado". Para
estudiarlas se centra el círculo en su propio cruce. El modelo simula un cruce por círculo; una red de varios
cruces queda para después del hackathon.

## Límites

- Solo cruces semaforizados a nivel de 3 o 4 brazos. Rotondas y enlaces de autopista responden con el motivo.
- La demanda no es un conteo: sin conteos, las cifras de Explorar son exploratorias y la app lo indica.
- El ahorro de la reprogramación depende del ciclo actual supuesto (100 s).
