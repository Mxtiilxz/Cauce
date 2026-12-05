# Validación de métricas y parámetros

Qué mide exactamente el gemelo, de dónde sale cada parámetro y qué rango probar. Es la base del quality check (`docs/QUALITY_CHECK.md`).

## 1. Definición de métricas (CTM, `gemelo/scenario.py::run`)

| Métrica | Columna en `comparacion.csv` | Definición exacta | Unidad |
|---|---|---|---|
| Demora por tramo | `elementos_*.csv: demora_vehh` | (veh-h recorridos en el tramo) − (veh-h a velocidad libre para el mismo flujo de salida) | veh-h |
| Demora en origen | idem, `tipo=origen` | Tiempo de espera de vehículos que no pudieron entrar a la red (cola vertical aguas arriba) | veh-h |
| Demora total | `demora_total_vehh` | Suma de demora de todos los tramos y orígenes, 06:30 hasta fin de vaciado (10:30) | veh-h |
| Demora media | `demora_media_min_veh` | Demora total × 60 / vehículos generados | min/veh |
| Demora aledañas | `demora_aledanas_vehh` | Suma sobre tramos y orígenes con `aledana: true` (calles vecinas) | veh-h |
| Fila por tramo | `fila_max_m`, `fila_media_m` | Largo de celdas contiguas congestionadas desde el extremo aguas abajo; celda congestionada si densidad > 1,05·kc (kc = capacidad / vel. libre). Muestreo cada 60 s | m |
| Fila en origen | idem, `tipo=origen` | Vehículos en cola vertical × 7 m / pistas | m |
| Completados en punta | `completados_punta` | Vehículos que salieron por un destino al final de la punta (09:30) | veh |
| Pendientes en punta | `pendientes_punta` | Generados hasta 09:30 − completados hasta 09:30 (en red + en cola de origen) | veh |
| Pendientes final | `pendientes_final` | Generados − completados al fin del vaciado (debe ser ≈ 0) | veh |
| Ingreso peaje | `ingresos_peaje_clp` | Vehículos que cruzan pórticos × tarifa vigente por bloque horario | CLP |
| Monte Carlo | `demora_total_mc_mediana`, `p10`, `p90` | 10 réplicas, ruido normal por intervalo y origen (`cv_ruido`), semillas 1000+k | veh-h |

Granularidad: CTM con paso de 5 s, celdas de largo vf·dt. Semáforos representados por capacidad media de verde (no ciclo a ciclo).

## 2. Prueba de no traslado (`gemelo/report.py::displacement_test`)

Para cada tramo u origen con `aledana: true`, propuesta vs actual con la misma demanda:
- Cumple si Δdemora ≤ max(5 % de la demora base, 5 veh-h) **y** Δfila máx ≤ 50 m.
- El escenario "no desplaza taco" solo si cumplen todos.
- Tolerancias en `prueba_desplazamiento` del YAML.

Límite conocido: proporciones de giro fijas, sin reasignación de rutas. Detecta fila empujada a calles modeladas, no desvíos a calles lejanas.

## 3. Parámetros (Kennedy x Manquehue)

Estado: F = con fuente, S = supuesto. Rango = lo que el QC debe barrer.

| Parámetro (ruta YAML) | Valor | Estado | Rango a probar | Nota |
|---|---|---|---|---|
| `parametros.cap_pista_vehh` | 2000 | S (HCM típico) | 1800–2200 | Capacidad autopista por pista |
| `parametros.onda_kmh` | 20 | S | 15–25 | Velocidad de onda de congestión |
| `parametros.dens_jam_vehkm_pista` | 140 | S | 120–160 | Densidad de atasco |
| `parametros.caida_cap` | 0.08 | S (literatura 5–15 %) | 0.0–0.15 | Caída de capacidad al descargar cola |
| `origenes.O_K.punta_vehh` | 4800 | S | 4000–5600 | Kennedy desde oriente |
| `origenes.O_MQS.punta_vehh` | 1800 | S | 1400–2200 | Manquehue desde norte |
| `origenes.O_MQN.punta_vehh` | 1500 | S | 1100–1900 | Manquehue desde sur |
| `origenes.O_ESC.punta_vehh` | 600 | S | 200–1000 | Apoderados punta escolar. Crítico, ver §4 |
| `demanda.forma` | 12 bloques de 15 min | S | ±1 bloque de desfase | Forma horaria 06:30–09:30 |
| `demanda.cv_ruido` | 0.08 | S | 0.05–0.15 | Variabilidad diaria |
| `restricciones_temporales.0.cap_mult` | 0.67 | S | 0.5–0.85 | Pista perdida por doble fila escolar |
| `nodos.N1.giros.K_up.R_off` | 0.2 | S | 0.1–0.3 | Fracción que sale a Manquehue |
| `nodos.T2.giros.MQS_mid.R_on` | 0.35 | S | 0.2–0.5 | Fracción que entra a Kennedy |
| `nodos.T1.semaforo.ciclo_s` | 100 | S | 80–140 | Ciclo actual (pedir a UOCT) |
| `nodos.D_K.cap_vehh` | 5200 | S | 4500–6000 | Restricción aguas abajo (túnel / Vespucio) |
| `escenarios.propuesta.peso_aledana` | 2.5 | Calibrado en el modelo | 1.5–4.0 | Con 2,0 baja más la demora pero Manquehue +75 m |
| `escenarios.propuesta.cap_mult.R_off` | 2.0 | S (2 pistas) | 1.5–2.0 | Ensanche de salida |
| `_metering.R_on.dens_obj` | 23.5 | S | 20–28 | Objetivo ALINEA |
| `prueba_desplazamiento.tolerancia_fila_m` | 50 | Criterio del equipo | 25–75 | Umbral de "traslado" |
| `parametros.valor_social_tiempo_clp_h` | null | Falta | – | Precios sociales MDSF vigentes |
| `medidas.*.capex_uf` / `opex_uf_anual` | null | Falta | – | Ver `docs/investigacion/equipo_matii/costos_permisos_concesion.md` |

Vespucio Norte x Ruta 5: mismos parámetros generales; tarifas P8/P11 con fuente (díptico VNE jun. 2025, ver `SUPUESTOS.md`).

## 4. Hallazgos ya detectados (punto de partida del QC)

- Con `O_ESC.punta_vehh=300` la propuesta **no** pasa la prueba de no traslado: fila de 150 m en el puente Manquehue sur (MQS_mid) y 75 m en Manquehue acceso sur (MQN_up), con demora extra < 5 veh-h. Con 600 y 900 pasa (−36 % y −46 %). Conclusión provisoria: la propuesta depende del volumen escolar; hay que medirlo o ajustar `peso_aledana` para demanda escolar baja.
- Solo semáforos (escenario `semaforos`) traslada fila a Manquehue con 300, 600 y 900 veh/h escolares.

Reproducir:
```bash
python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml --param origenes.O_ESC.punta_vehh=300,600,900 --escenarios semaforos,propuesta --out resultados/qc_base/sens_escolar
```
