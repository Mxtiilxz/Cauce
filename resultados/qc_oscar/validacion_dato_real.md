# Validación de la vista "Dato real" del visor (O7, Oscar)

Pedido: validar que la vista "Dato real" y la tabla "Gemelo vs dato real" usen bien la evidencia (horas, tramos, cortes 80/60/40).
Reproducir: `python -m gemelo.todo` y luego `python evidence/scripts/validar_dato_real.py` -> `validacion_dato_real.csv` (16 franjas de 15 min × 11 enlaces, escenario actual de Kennedy × Manquehue).

## Resultado: la evidencia está bien usada
| Qué se revisó | Estado |
|---|---|
| Horas: franja = hora local, día 0 = lunes 5 oct 2026, promedio lun–vie (días 0–4) | Correcto |
| Valores reales por enlace (`gemelo/export_evidencia.py`) vs calibración O3 (`calibracion/velocidades_observadas.csv`) | Correcto: máx. diferencia 0,001 |
| Tramos: mapeo enlace CTM → tramos OSM = `MAPEO` de `evidence/scripts/calibrar_ctm.py` | Correcto (mismo mapeo) |
| Cortes 0,8 / 0,6 / 0,4 en `visor/src/colors.js` y `evidence/viewer/template.html` | Correcto (idénticos) |
| Fuente: Mapbox en 66 de 67 tramos de Kennedy y 53 de 53 de Vespucio; el tramo restante sin dato sale gris | Correcto (la leyenda "Mapbox" es exacta) |

## Lo que hay que corregir o explicar en la tabla "Gemelo vs dato real"
1. **La tabla se ve casi toda en rojo, pero no por un error de datos.** El CTM es triangular: marca 100 % de la velocidad libre mientras no hay fila. En la ventana 06:30–10:30 el gemelo está a 100 % en el 86 % de las filas, y ahí lo medido está bajo 80 % en el 61 % (bajo 60 % en el 17 %): la velocidad real baja con el volumen y los semáforos antes de que exista fila. Por eso coincide la clase de color sólo en el 36 % de las filas y el error medio es 27 pts. **Propuesta (visor, Matii):** marcar en rojo sólo cuando uno de los dos tiene fila (< 40 %) y el otro no (≥ 60 %), y agregar a la nota: "el gemelo marca 100 % mientras no hay fila; compare dónde hay taco".
2. **Donde importa (minutos con congestión < 40 %):**

   | Enlace | Gemelo (actual) | Real |
   |---|---|---|
   | MQS_mid (Manquehue sur, entre cruces) | 60 min | 60 min |
   | R_off (salida Kennedy → Manquehue) | 150 min | 0 min |
   | K_up (Kennedy antes de la salida) | 60 min | 0 min |

   El gemelo acierta la fila escolar en Manquehue sur, pero pone una fila en la salida de Kennedy (y su derrame a Kennedy) que la evidencia no muestra: es el "taco fantasma" de O3 (`calibracion.md`). Se corrige con el mejor ajuste en C2, no en el visor.
3. **Menor:** el visor promedia la razón de las celdas de un enlace en forma aritmética (`linkR` en `App.jsx`); el dato real es una media armónica por largo (velocidad media espacial). Cambia la clase en 5 de 176 filas. Propuesta: `ks.length / ks.reduce((a, k) => a + 1 / Math.max(0.02, ratio(k, e.kc, e.kj)), 0)`.

No se cambió el visor (`visor/`, área de Matii); sólo se reporta en `TAREAS.md` (O7).
