# Precisión del gemelo contra lo medido (repaso dom 6 dic 2026)

Pedido: subir la precisión del modelo contra la evidencia solo si se puede sin bajar la calidad de los datos. Si no se puede, dejar escrito que este es nuestro límite.

- **Métrica:** razón v/v_libre del CTM contra Mapbox (promedio lun–vie, 5–9 oct 2026). Son 12 franjas de 15 min, de 06:30 a 09:15, en los 11 enlaces de Kennedy × Manquehue.
- **Fuente de la métrica:** `evidence/scripts/calibrar_ctm.py`, el mismo `MAPEO` y los mismos indicadores que O3.
- **Vespucio:** no tiene ningún enlace del CTM con dato medido (`evidence_vespucio...json`: 0 enlaces), así que no se puede validar ahí.

## Resultado
| Variante | RMSE razón | Sesgo | RMSE km/h | Taco que el modelo inventa (franjas) | Taco que el modelo no ve (franjas) |
|---|---|---|---|---|---|
| **Modelo vigente (C2, en main)** | **0,287** | **+0,17** | **21,4** | 4 | 16 |
| + espera en rojo de Webster (`parametros.espera_semaforo: true`) | 0,265 | −0,01 | 20,4 | 8 | 9 |
| Apoderados en el máximo de su rango (O_ESC 1.058 veh/h) | 0,285 | +0,10 | 21,3 | 12 | 9 |

RMSE por tramo (razón v/v_libre; más bajo es mejor):

| Enlace | Medido (media) | Gemelo (media) | Vigente | + Webster | O_ESC 1.058 |
|---|---|---|---|---|---|
| K_up, Kennedy oriente | 0,85 | 0,81 | 0,20 | 0,20 | 0,23 |
| K_mid, Kennedy bajo Manquehue | 0,80 | 0,67 | 0,25 | 0,25 | 0,28 |
| K_dn, Kennedy poniente | 0,77 | 0,69 | 0,15 | 0,15 | 0,17 |
| R_off, salida a Manquehue | 0,72 | 1,00 | 0,28 | 0,31 | 0,28 |
| R_on, entrada a Kennedy | 0,73 | 1,00 | 0,29 | 0,29 | 0,29 |
| MQS_up, Manquehue sur, acceso | 0,66 | 0,97 | 0,33 | **0,14** | 0,33 |
| MQS_mid, Manquehue sur, puente | 0,56 | 0,75 | 0,37 | 0,32 | 0,30 |
| MQS_out, Manquehue sur, salida | 0,61 | 1,00 | 0,40 | 0,40 | 0,40 |
| MQN_up, Manquehue norte, acceso | 0,71 | 1,00 | 0,30 | **0,06** | 0,30 |
| MQN_mid, Manquehue norte, puente | 0,81 | 1,00 | 0,22 | 0,32 | 0,22 |
| MQN_out, Manquehue norte, salida | 0,74 | 1,00 | 0,27 | 0,27 | 0,27 |

### Ajustes de demanda probados (54 combinaciones)
Se probaron solo valores dentro de los rangos que ya tienen respaldo:
- O_K: 4.400–4.800.
- Salida: 0,10–0,15.
- O_ESC: 165–1.058.
- D_K: 5.200–5.600.

Ninguna combinación baja el RMSE de 0,271. La mejor usa D_K = 5.400, que no tiene fuente. Mover un supuesto al borde de su rango gana menos de 0,02 y no se justifica.

### Espera en rojo de Webster: por qué no se adopta en las cifras oficiales
- **Lo que mejora.** Con la espera, el gemelo deja de ir más rápido que lo medido en las calles con semáforo: el sesgo baja de +0,17 a −0,01. Los accesos MQS_up y MQN_up quedan casi exactos.
- **Lo que empeora.** Empeoran los tramos cortos: los puentes de 150 m y la salida R_off. El RMSE global solo baja un 8 %.
- **Las conclusiones cambian en lugares que no podemos validar.** Con la espera incluida (`python -m gemelo.todo` con el flag en true):
  - **Kennedy AM:** actual 528 veh-h y propuesta 510 (−3,6 %), sin traslado. "Solo semáforos" sigue trasladando.
  - **Kennedy PM:** la propuesta pasa a +0,5 %. El ahorro diario baja de 20 a 11 veh-h y la inversión se recupera en unos 24 meses.
  - **Vespucio:** "integral" y "metering + semáforo" pasan a trasladar la espera a la calzada lateral (CAL_up, +13 veh-h), sin fila. Ese tramo no tiene dato medido.
- **Decisión pendiente de Matii.** El código queda listo y el flag queda en false: cifras sin cambio.

## Límite del modelo con los datos que tenemos
- **El diagrama fundamental triangular no produce velocidades intermedias.** Un enlace va libre (1,0) o atascado. Lo medido baja a 0,6–0,8 con el volumen antes de que se forme una fila. De ahí salen la mayor parte del error y las 16 franjas de taco que el modelo no ve.
- **Faltan conteos de flujo.** Sin ellos, las velocidades no identifican la demanda bajo capacidad (O3). Subir la demanda de Manquehue para "frenar" el gemelo sería inventar datos.
- **Geometría.** Manquehue norte va a 0,65–0,70 toda la mañana por la rotonda y los semáforos reales, que el diamante esquemático no tiene.

**Conclusión:** con los datos actuales, el modelo vigente está en su mejor forma defendible. La única mejora física disponible es la espera de Webster, que ya usa Explorar. Esa mejora quita el sesgo, pero no baja el error de forma clara.

Para subir la precisión hacen falta, en orden:
1. Conteos de flujo por acceso, de la UOCT o con video.
2. Una curva velocidad-flujo en los enlaces urbanos (por ejemplo, BPR), calibrada con esos conteos.
3. La geometría real de la rotonda.

## Reproducir
```bash
python evidence/scripts/calibrar_ctm.py --out /tmp/cal/base                    # modelo vigente
python evidence/scripts/calibrar_ctm.py --out /tmp/cal/grid \
 --param "origenes.O_K.punta_vehh=4400,4600,4800" \
 --param "nodos.N1.giros.K_up={K_mid: 0.9, R_off: 0.1};{K_mid: 0.85, R_off: 0.15}" \
 --param "nodos.D_K.cap_vehh=5200,5400,5600" --param "origenes.O_ESC.punta_vehh=165,484,1058"
python evidence/scripts/calibrar_ctm.py --out /tmp/cal/webster --espera   # + Webster
# Cifras con Webster: parametros.espera_semaforo: true en configs/<nudo>.yaml y python -m gemelo.todo
```
