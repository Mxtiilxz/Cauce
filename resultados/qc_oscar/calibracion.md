# O3 – Calibración del CTM de Kennedy x Manquehue con velocidades observadas (Oscar)
Fecha: sáb 5 dic 2026, noche. Commit evaluado: `c9a82c7` (main). Rama: `oscar/qc`.
No se modificó `configs/` ni `gemelo/`: todos los valores alternativos se aplican en memoria.

## Resumen para el equipo
1. **La demanda de Kennedy (`O_K`) no se puede calibrar con velocidades.** Bajo la capacidad, la velocidad es la libre con cualquier flujo. Lo observado (Kennedy expresa a 0,52–0,68 de su velocidad libre a las 08:30) es compatible con 4.400–4.800 veh/h. **No hay evidencia para bajarla a 4.000.**
2. **El CTM pone el taco en un lugar donde no lo hay.** En el escenario actual, la salida Kennedy→Manquehue (`R_off`) queda atascada (0,10 de su velocidad libre) de 06:45 a 09:15, y la fila se devuelve a Kennedy oriente (0,27). Lo observado en esa salida (tramo OSM `c2-s062`) es 64–72 km/h con libre de 69 km/h: **no hay fila en la punta AM.** El cuello real de Kennedy está al **poniente** de Manquehue (`K_dn`, 0,52), donde el CTM va a flujo libre.
3. **Con una salida que no se atasca, la propuesta deja de ganar.** Con `R_off` = 10 % de Kennedy (el ajuste que elimina el taco que no existe), la propuesta queda en **+12 % de demora (mediana MC) y no pasa la prueba de no traslado en 0/10 réplicas**. El −36 % sólo aparece con 20 % de salida, es decir, con el atasco que los datos no muestran (Spearman −0,51 entre "taco fantasma" en Kennedy/ramales y ganancia de la propuesta, 120 combinaciones).
4. **La hora punta observada es 08:15–08:45, no 07:30–08:00.** Correr la forma horaria 2 franjas más tarde (general y escolar) hace coincidir el mínimo de velocidad de Manquehue sur con lo observado (08:30).
5. **Manquehue tiene congestión que el CTM no reproduce:** al norte (`MQN_*`) va a 0,65–0,70 toda la mañana en lo observado y libre en el CTM. Faltan la rotonda y los semáforos reales (G1, O5). Es una limitación de geometría, no de demanda.

**Riesgo para el pitch:** el −36 % depende de un mecanismo (salida a Manquehue que se atasca y se devuelve a Kennedy) que las velocidades reales contradicen en la punta AM. Hay que decidir antes de las 09:00 si se rediseña la propuesta hacia el cuello observado (Manquehue al sur y Kennedy al poniente) o se presenta con esta advertencia. Ver "Propuestas" al final.

### Relación con el QC de Benjamín (`resultados/qc_benjamin.md`, PR #2)
- **Punto 3 ("si la demanda de Kennedy está sobrestimada, la propuesta empeora"):**
  - Se mantiene la mecánica: con menos carga en Kennedy, la propuesta pierde.
  - Cambia la premisa. Ese punto citaba el TTI 1,75 de `evidence/HALLAZGOS.md` como indicio de que 4.800 veh/h es alto. Comparando por franja y enlace, ese TTI no indica sobrestimación: Kennedy opera cerca de su capacidad sin quebrarse, y eso es compatible con 4.400–4.800.
  - **Respuesta a "¿la demanda calibrada está cerca de 4.000?": no hay evidencia de eso.**
- **Se suma a sus hallazgos.**
  - Benjamín mostró que el −36 % depende de la caída de capacidad, de la densidad de atasco y de `O_K`.
  - O3 agrega una cuarta condición: **que la salida Kennedy→Manquehue se sature**, que es lo que los datos de la punta AM no muestran.
  - Por la regla del prompt común, la cifra se presenta como rango y con la condición en que vale.
- **Hallazgo R1 (O_ESC=300):** con el mejor ajuste la propuesta ya falla la prueba de no traslado con `O_ESC`=600, el valor del YAML. Ahora la fila aparece en Manquehue norte (`MQN_up`) y no en el puente. El barrido de B2 (`peso_aledana`, metering) habría que repetirlo sobre el mejor ajuste, no sobre la base.
- **Punto 4 (la bahía escolar no aporta en el CTM):**
  - Con la forma escolar corrida a la hora observada, el mínimo de Manquehue sur cae a las 08:30, igual que en los datos.
  - Esto no cambia la conclusión de Benjamín sobre la bahía, que no se re-evaluó aquí.

![velocidades](calibracion/calibracion_velocidades.png)

## Método
- **Observado:** perfil típico Mapbox `driving-traffic` (`evidence/data/case2.json`), promedio lun–vie de la semana 5–11 oct 2026, franjas de 15 min 06:30–09:15. Por enlace del CTM se agrupan los tramos OSM del mismo sentido (`MAPEO` en `evidence/scripts/calibrar_ctm.py`) y se toma la velocidad media armónica ponderada por largo.
- **CTM:** velocidad por enlace y franja = VKT / VHT del enlace, a partir de los acumuladores del motor (`vht`, `fft`), sin cambiar `engine.py`.
- **Comparación:** razón velocidad / velocidad libre de cada fuente, porque la velocidad libre de Mapbox en la expresa (≈95 km/h) no es la del CTM (80 km/h). Indicadores:
  - `rmse_razon`: global y por grupo (Kennedy, Manquehue sur, Manquehue norte, ramales).
  - `fantasma_kennedy_ramales`: franjas×enlace en que el CTM tiene taco fuerte (< 0,35) y lo observado no (> 0,55).
  - `franjas_taco_faltante`: al revés (CTM > 0,9 y observado < 0,6).
- **Barrido (120 combinaciones, determinista):**
  - `O_K` = 3.600–5.200
  - fracción a la salida `N1.giros.K_up.R_off` = 0,10 / 0,15 / 0,20
  - forma horaria general y escolar: base o corrida 2 franjas más tarde
  - `D_K.cap_vehh` = 5.200 / 4.400
- **Monte Carlo:** 10 réplicas de los 6 candidatos finales y de la base.

## Resultados
### Base (YAML actual) vs observado (razón v/v_libre, 08:30)
| Enlace | Observado | CTM base | CTM mejor ajuste |
|---|---|---|---|
| K_up (Kennedy oriente) | 0,68 | 0,27 | 0,38 |
| K_dn (Kennedy poniente) | 0,52 | 1,00 | 0,41 |
| R_off (salida a Manquehue) | 0,66 | 0,10 | 1,00 |
| MQS_mid (Manquehue sur, puente) | 0,32 | 1,00 (mínimo 0,16 a las 07:45–08:00) | 0,16 |
| MQN_up (Manquehue norte) | 0,70 | 1,00 | 1,00 |

**Mejor ajuste:** `O_K` 4.800 (sin cambio), `R_off` 0,10, forma general y escolar corridas 2 franjas, `D_K` 5.200.
- Taco fantasma en Kennedy/ramales: 16 → 4 franjas.
- Mínimo de Manquehue sur: 08:00 → 08:30, igual que lo observado.
- RMSE de la razón global: 0,353 → 0,278.

El error global sigue alto por Manquehue norte (punto 5 del resumen).

### Efecto en los escenarios (Monte Carlo 10 réplicas, forma corrida, `D_K` 5.200)
| `O_K` | `R_off` | Taco fantasma K+ramales | Actual veh-h (det.) | Propuesta Δ mediana (p10–p90) | Propuesta sin traslado | Semáforos Δ mediana | Semáforos sin traslado |
|---|---|---|---|---|---|---|---|
| 4.800 | 0,20 (base, forma original) | 16 | 522 | −36 % (−42 a −29) | 10/10 | −25 % | 0/10 |
| 4.800 | 0,20 | 16 | 760 | −36 % (−52 a −28) | 10/10 | −32 % | 0/10 |
| 4.800 | 0,15 | 11 | 496 | −8 % (−17 a −1) | **0/10** | −24 % | 0/10 |
| **4.800** | **0,10 (mejor ajuste)** | **4** | **513** | **+12 % (+6 a +16)** | **0/10** | +2 % | 0/10 |
| 4.400 | 0,20 | 9 | 192 | −28 % (−34 a −7) | 10/10 | −24 % | 0/10 |
| 4.400 | 0,15 | 7 | 168 | −6 % (−18 a +11) | 5/10 | −14 % | 0/10 |
| 4.400 | 0,10 | 0 | 112 | +28 % (+10 a +61) | 4/10 | +7 % | 0/10 |

CSV: `calibracion/error.csv` (barrido), `calibracion/mc_base/error.csv`, `calibracion/mc_candidatos/error.csv`. Velocidades por franja: `calibracion/velocidades_*.csv*`.

### Por qué la propuesta pierde con el mejor ajuste (determinista, veh-h por elemento)
| Elemento | Actual | Semáforos | Propuesta |
|---|---|---|---|
| K_up + K_mid + K_dn | 422 | 394 | 414 |
| R_off | 0 | 1 | 57 |
| R_on | 0 | 21 | 22 |
| MQS_up + MQS_mid | 91 | 75 | 41 |
| MQN_up | 0 | 51 | 36 |
| **Total** | **513** | **542** | **570** |

- El cuello que queda activo es la restricción aguas abajo `D_K` (5.200 veh/h). En el motor, un destino con capacidad no tiene caída de capacidad, así que el metering no recupera nada ahí. Kennedy queda igual: 414 contra 422.
- Max-pressure sí alivia Manquehue sur (91 → 41), pero lo paga con fila en la salida (`R_off`), en la entrada (`R_on`) y en **Manquehue norte (`MQN_up` 0 → 36)**, que es lo que hace fallar la prueba de no traslado.

## Limitaciones
- Mapbox entrega perfiles típicos, no un día medido. En `case2` la concordancia Mapbox–TomTom por tramo es sólo parcial (mediana 0,54, baja en algunos ramales). La conclusión sobre `R_off` se apoya en un solo tramo de 99 m (`c2-s062`) más la lateral (`c2-s021`, 53–60 km/h a las 08:00–08:30), ambos sin fila. Antes del pitch conviene una verificación visual en terreno o con Street View.
- La salida real es por calzada lateral de 2–3 pistas (G1). El CTM la modela como un ramal de 1 pista con 35 % de verde, unos 630 veh/h. Bajar `R_off` de 0,20 a 0,10 equivale a decir que la salida tiene holgura. Lo mismo se lograría con más capacidad en el ramal, lo que se revisaría en O5.
- El diagrama fundamental del CTM no produce velocidades intermedias sostenidas: un enlace va libre o atascado. Por eso no se puede llegar a un RMSE bajo, y "mejor ajuste" no significa "calibrado".
- No hay conteos de flujo: `O_K`, `O_MQS`, `O_MQN` y `O_ESC` siguen siendo supuestos. Las velocidades sólo descartan regímenes.

## Propuestas (no aplicadas; `configs/` es de Benjamín)
| Ruta YAML | Actual | Propuesto | Fuente | Efecto propuesta (MC) | ¿Sin traslado? |
|---|---|---|---|---|---|
| `origenes.O_K.punta_vehh` | 4.800 | mantener (rango 4.400–4.800) | Velocidades no identifican el flujo; no hay evidencia para 4.000 | – | – |
| `nodos.N1.giros.K_up` | K_mid 0,80 / R_off 0,20 | K_mid 0,90 / R_off 0,10 (o más capacidad en `R_off`, ver O5) | `c2-s062` y `c2-s021` sin fila en punta AM | +12 % | 0/10 |
| `demanda.forma` | punta 07:30–08:00 | `[0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70]` (punta 07:45–08:30) | Mínimo observado 08:15–08:45 en todos los tramos | incluido arriba | – |
| `origenes.O_ESC.forma` | punta 07:15–07:30 | `[0.05, 0.05, 0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05]` (punta 07:45–08:15) | Mínimo observado de Manquehue sur 08:30 | incluido arriba | – |

**Lo que el equipo tiene que decidir (Benjamín B2, Matii pitch):**
- **Rediseñar la propuesta hacia el cuello observado.** Es decir, Manquehue al sur en la punta escolar y Kennedy al poniente:
  - max-pressure con mayor peso a Manquehue norte;
  - sin metering ni ensanche, que en el mejor ajuste no aportan;
  - medidas de Manquehue sur (bahía o escalonamiento escolar), que es donde lo observado sí muestra el taco.
  Esto requiere un barrido nuevo de B2 sobre el mejor ajuste.
- **O presentar el −36 % como "escenario con salida saturada"**, mostrando abiertamente que la evidencia real de la punta AM no ve esa saturación.

## Reproducir
```bash
# barrido principal (≈ 4 min)
python evidence/scripts/calibrar_ctm.py --out resultados/qc_oscar/calibracion --escenarios semaforos,propuesta \
 --param "origenes.O_K.punta_vehh=3600,4000,4400,4800,5200" \
 --param "nodos.N1.giros.K_up={K_mid: 0.9, R_off: 0.1};{K_mid: 0.85, R_off: 0.15};{K_mid: 0.8, R_off: 0.2}" \
 --param "demanda.forma=[0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70, 0.60, 0.50];[0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70]" \
 --param "origenes.O_ESC.forma=[0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05, 0.05, 0.05];[0.05, 0.05, 0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05]" \
 --param "nodos.D_K.cap_vehh=5200,4400"
python evidence/scripts/figura_calibracion.py resultados/qc_oscar/calibracion

# Monte Carlo base y candidatos (≈ 5 min)
python evidence/scripts/calibrar_ctm.py --out resultados/qc_oscar/calibracion/mc_base --escenarios semaforos,propuesta --mc 10
python evidence/scripts/calibrar_ctm.py --out resultados/qc_oscar/calibracion/mc_candidatos --escenarios semaforos,propuesta --mc 10 \
 --param "origenes.O_K.punta_vehh=4400,4800" \
 --param "nodos.N1.giros.K_up={K_mid: 0.9, R_off: 0.1};{K_mid: 0.85, R_off: 0.15};{K_mid: 0.8, R_off: 0.2}" \
 --param "demanda.forma=[0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70]" \
 --param "origenes.O_ESC.forma=[0.05, 0.05, 0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05]"
```
