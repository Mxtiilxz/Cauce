# Recomendación común (C2)

Fecha: dom 6 dic 2026, antes de las 09:00. Responsable: Benjamín. Rama `config/recomendacion-comun`.
Regla de convergencia: `docs/COORDINACION.md`.

**Insumos:**
- QC de Benjamín: `resultados/qc_benjamin.md`.
- QC de Oscar: `resultados/qc_oscar.md` y `resultados/qc_oscar/calibracion.md`.
- Robustez: `resultados/robustez.md` y `resultados/robustez_o3.md`.
- Coherencia del modelo (B7): `resultados/b7_coherencia.md`.
- SUMO: `resultados/sumo_kennedy.md`.
- Costos (M6): `docs/investigacion/benjamin/costos_m6.md`.
- No hay QC de Matii (`resultados/qc_matii.md`: n/d). Su estudio de costos, permisos y concesión (`docs/investigacion/equipo_matii/`) se usa para los actores y permisos.

## 1. Base: mejor ajuste O3
Adoptamos el **mejor ajuste O3 de Oscar**, no la base anterior del YAML.

**Por qué:**
- Es el único conjunto de parámetros contrastado con lo observado: velocidades Mapbox/TomTom por tramo y franja (`evidence/`).
- La base anterior suponía una salida Kennedy→Manquehue saturada que las velocidades no muestran: tramos `c2-s062` y `c2-s021` sin fila en la punta AM.
- Los dos QC coinciden en que `O_K` no debe subir de 4.800 y en que el resultado depende de supuestos de demanda sin conteo.

| Parámetro (`configs/kennedy_manquehue.yaml`) | Antes | C2 | Regla | Fuente |
|---|---|---|---|---|
| `origenes.O_K.punta_vehh` | 4.800 | 4.800 (rango 4.400–4.800) | 2 de 2 QC | O3; capa SECTRA/OCUC |
| `origenes.O_ESC.punta_vehh` | 600 | 484 (rango 165–1.058) | Valor con fuente | Matrícula MINEDUC 2025 × factores [SUPUESTO] (O4) |
| `origenes.O_ESC.forma` | punta 07:15–07:30 | punta 07:45–08:15 | Valor con fuente | O3 (mínimo observado en Manquehue sur a las 08:30) |
| `demanda.forma` | punta 07:30–08:00 | corrida 2 franjas (07:45–08:30) | Valor con fuente | O3 |
| `nodos.N1.giros.K_up` (salida a Manquehue) | 0,20 | 0,10 (rango 0,10–0,15) | Valor con fuente | O3 |
| `parametros.caida_cap` | 0,08 | 0,08 (rango 0–0,15) | Sin cambio | Literatura (QC Benjamín) |
| Apumanque | – | 0 en AM | Valor con fuente | Horario oficial (abre 10:00) |

La base anterior se mantiene como escenario de sensibilidad "salida saturada" (`resultados/robustez.md`), no como cifra principal.

## 2. Propuesta AM reorientada a Manquehue sur
En el mejor ajuste, el taco observado está en Manquehue sur en la punta escolar, no en la salida de Kennedy. La propuesta AM pasa a ser:

| Medida | Estado | Por qué | Actor y permiso | CAPEX |
|---|---|---|---|---|
| **Max-pressure acotado en T1 y T2**: peso 2,5 a Manquehue, verde mínimo 35 s por fase | Se mantiene (cambia el ajuste) | Con 15 s traslada; con 35 s no traslada en los 36 puntos de la grilla O3 | UOCT / SEREMITT, DT Las Condes | n/d (reprogramación: 10–40 UF por controlador, estudio de Matii) |
| **Bahía de detención escolar** (07:15–08:15) | Se mantiene | Apunta al cuello observado: TTI 2,17 en Manquehue N→S a las 08:30. No cambia el CTM, pero en SUMO baja la demora de las detenciones de 113 a 53 veh-h | DT Las Condes + colegios | 562 UF (M6) |
| **Entrada escolar escalonada** (30 % de la punta ±30 min) | Complemento: cambia el horario, no la demanda | Actúa justo en la punta observada | Colegios, SEREMI Educación | 0 |
| Ramp metering Manquehue→Kennedy | **Sale de AM → PM** | Desde B7 restringe y empeora la AM: mediana +1,3 puntos en la grilla O3 | Costanera Norte / MOP-DGC, UOCT | n/d |
| Salida Kennedy→Manquehue a 2 pistas | **Sale de AM → PM** | Sin fila observada en AM; en PM el giro Kennedy→Manquehue sur llega a TTI 1,98 a las 18:00 | Costanera Norte o SERVIU / DOM Las Condes | 1.173 UF (47–1.484) (M6) |

La punta PM no está modelada: metering y ensanche quedan como medidas condicionadas a un caso PM, sin cifra de beneficio.

## 3. Resultado con la misma demanda
Generado con `python -m gemelo.todo`, demora total en veh-h; la mediana Monte Carlo va entre paréntesis.

| Escenario | veh-h | Δ vs actual | Demora en Manquehue | ¿Traslada taco? |
|---|---|---|---|---|
| Actual | 432 (442) | – | 29 | – |
| Solo semáforos adaptativos + metering (verde mínimo 15 s) | 459 (448) | +6 % | 64 | **Sí, a Manquehue norte** |
| **Propuesta AM** | **412 (401)** | **−5 %** | **0** | **No** |
| Propuesta AM + entrada escalonada (complemento) | 388 (381) | −10 % | 0 | No |

- La propuesta elimina la fila de Manquehue sur: 150 m y 29 veh-h en el actual, 0 con la propuesta. Paga una parte en Kennedy (+9 veh-h).
- En las 10 réplicas Monte Carlo la propuesta baja la demora entre 0,3 % y 11 %; con la entrada escalonada, entre 3 % y 15 %.
- **Robustez** (36 puntos alrededor del mejor ajuste, `resultados/robustez_o3.md`): la propuesta no traslada en ningún punto y nunca empeora. Baja la demora al menos 5 % en el 78 % de los puntos, con una mediana de −42 %. La ganancia sube con la punta escolar y con el tráfico que sale a Manquehue: de 0 % a −85 %.
- Prueba de no traslado: se mantiene, con tolerancias de 5 % / 5 veh-h / 50 m.

## 4. SUMO (micro)
La misma configuración se corrió en SUMO: misma demanda, rutas y semilla, y max-pressure por TraCI con peso 2,5 y verde mínimo 35 s.
- Cargados: 20.817 vehículos.
- Detalle: `sumo/salidas/kennedy_manquehue/comparacion_sumo.md`.

| KPI | Actual | Propuesta AM |
|---|---|---|
| Demora total (veh-h) | 3.638 | 2.376 (**−35 %**) |
| Pendientes a las 09:30 | 1.776 | 936 |
| Espera para entrar desde Manquehue norte→sur (O_MQS) | 1.989 | 1.291 |
| Manquehue norte (`MQN_up`), demora / fila | 54 / 599 m | 34 / 305 m |
| Kennedy (`K_up` + `O_K`) | 487 | 214 |
| Detenciones escolares (`AC_colegio`) | 81 | 54 |
| ¿Traslada taco? | – | **No** |

- **En el micro la propuesta AM no traslada y mejora todas las calles.** Incluye Manquehue norte, que con la propuesta anterior (verde 15 s) se llevaba el taco.
- **La ganancia en SUMO (−35 %) es mayor que en el CTM (−5 %).** En el micro, Manquehue sur descarga menos que en el CTM, porque hay detenciones escolares, peatones y cambios de pista (`resultados/b7_coherencia.md`). Por eso hay más fila que aliviar.
- **Las dos cifras son de una sola semilla y sin conteos.** Se presentan como rango: −5 % en el macro calibrado y −35 % en el micro.

## 5. Mensaje para el pitch (C6, Matii)
- **No traslada el taco.** El gemelo lo prueba con la misma demanda, en 10 réplicas, en 36 escenarios de incertidumbre y en el micro (SUMO).
- **La ganancia depende de cuánta fila tenga Manquehue.** Con lo que hoy muestran las velocidades observadas es chica, pero segura: −5 % en el macro, −10 % con la entrada escalonada y −35 % en el micro. Sube hasta −40 % o −85 % si la punta escolar o la salida a Manquehue son mayores. Hay que presentarla como rango, no como una cifra única.
- **El gemelo descartó la solución obvia.** El metering y el ensanche no sirven en la punta AM, y los semáforos adaptativos sin acotar empujan la fila a Manquehue norte. Ese es el aporte: probar antes de construir.
- **Costo bajo:** unas 560 UF de obra (bahía) más la reprogramación de semáforos, contra UF 10 millones de una obra de nudo como Lo Ruiz.

## 6. Pendientes y riesgos
- No hay conteos de flujo. `O_K`, `O_ESC` y los giros siguen siendo supuestos con rango.
- El CTM es un diamante y la vía real tiene laterales y la rotonda Irene Frei (G1, O5).
- Valor social del tiempo, OPEX y tarifas de Costanera Norte: n/d.
- SUMO usa una sola semilla y la red esquemática (diamante sobre trazado OSM).
