# QC benjamin – 2026-12-05 22:40 (Santiago)
Estudio base: **pendiente**. Los estudios previos de Benjamín (viabilidad de intersecciones, tecnologías, métricas) no estaban en el repo ni en el equipo al momento de este QC; se copiarán a `docs/investigacion/benjamin/` y se revisarán las filas marcadas "(re-evaluar con estudio)".
Commit evaluado: `c9a82c7` (main). Rama: `qc-benjamin`.
Fuentes usadas mientras tanto: `docs/VALIDACION_METRICAS.md`, `SUPUESTOS.md`, `evidence/HALLAZGOS.md`, salidas SUMO en `sumo/salidas/kennedy_manquehue/`, y literatura enlazada abajo.

Convención: `[Supuesto]` = sin fuente. Todas las cifras son del CTM con demandas supuestas, no calibradas.

## Corridas
| Corrida | Comando | Salida |
|---|---|---|
| Línea base | `python -m gemelo.todo` (OK, 2 min 24 s, cifras = tabla de CLAUDE.md) | `resultados/kennedy_manquehue/` (no se commitea) |
| MC 20 réplicas | `python -m gemelo configs/kennedy_manquehue.yaml --mc 20 --out resultados/qc_benjamin/mc20` | `qc_benjamin/mc20/` |
| R1 / B2: peso × escolar | `--param escenarios.propuesta.peso_aledana=1.5,2.0,2.5,3.0,4.0 --param origenes.O_ESC.punta_vehh=200,300,450,600,1000` | `qc_benjamin/sens_peso_escolar/` |
| Caída de capacidad × demanda Kennedy | `--param parametros.caida_cap=0.0,0.08,0.15 --param origenes.O_K.punta_vehh=4000,4800,5600` | `qc_benjamin/sens_cap_demanda/` |
| Diagrama fundamental | `cap_pista_vehh=1800,2000,2200 × onda_kmh=15,20,25 × dens_jam=120,160` | `qc_benjamin/sens_fd/` |
| Doble fila escolar × tolerancia | `restricciones_temporales.0.cap_mult=0.5,0.67,0.85 × tolerancia_fila_m=25,50,75` | `qc_benjamin/sens_escolar_tol/` |
| MC 10 con override | `O_ESC=300,600 × peso=2.5,3.0 --mc 10`; `O_K=4000,4400 --mc 10` | `qc_benjamin/mc_escolar_peso/`, `qc_benjamin/mc_demanda_kennedy/` |

## Resultados clave (Kennedy x Manquehue, demora total veh-h)

**Base (MC 20):** actual mediana 643 (p10–p90 474–1003); propuesta 394 (248–677); semáforos 519; escalonada 358. Determinista: 522 / 333 (−36 %), igual que CLAUDE.md.

**1. `peso_aledana` es frágil (R1, B2).** Determinista, Δ vs actual y si pasa la prueba de no traslado:

| peso \ O_ESC | 200 | 300 | 450 | 600 | 1000 |
|---|---|---|---|---|---|
| 1,5 | −68 % ✗ | −66 % ✗ | −63 % ✗ | −60 % ✗ | −52 % ✗ |
| 2,0 | −62 % ✓ | −58 % ✓ | −52 % ✓ | −50 % ✗ | −55 % ✗ |
| **2,5 (actual)** | −48 % ✓ | −44 % **✗** | −36 % ✓ | −36 % ✓ | −49 % ✓ |
| 3,0 | −16 % ✓ | −11 % ✓ | −7 % ✓ | −11 % ✓ | −37 % ✓ |
| 4,0 | +31 % ✓ | +36 % ✓ | +38 % ✓ | +28 % ✓ | −13 % ✓ |

- Con 2,5 la falla en O_ESC=300 es de borde (+3,9 veh-h en aledañas, fila en puente). En MC 10 con O_ESC=300 pasa 10/10 (mediana −37 %). No es un problema de demanda escolar baja sino de un umbral: el resultado pasa/no pasa salta entre valores vecinos.
- Ningún peso fijo pasa en todo el rango con ganancia grande. 3,0 pasa siempre pero baja la ganancia a −7/−16 %. Sobre 3,0 la propuesta empeora el total: la protección de Manquehue se paga con fila en Kennedy y su entrada.

**2. La ganancia depende de la caída de capacidad.** Con `caida_cap=0` la propuesta baja solo −5 % y **no pasa** la prueba (16 veh-h extra en aledañas). Con 0,08 −36 %, con 0,15 −38 %. El beneficio del metering viene de evitar la caída de capacidad en Kennedy; si la caída es menor, la tesis se debilita. Literatura: 3–18 % según sitio (Cassidy y Bertini 1999 ~8–10 %; Chung et al. 2007 5–18 %), pero Anderson y Davis (2020) no encuentran caída en tres cuellos de California. 0,08 es defendible; reportar rango.

**3. Si la demanda de Kennedy está sobrestimada, la propuesta empeora.** Con `O_K=4000` la propuesta da +19 % de demora (MC 10: mediana +16 %, 153 vs 133), aunque sigue sin trasladar. Con 4400: −23 % (MC). `evidence/HALLAZGOS.md` (Oscar) observa TTI 1,75 en Kennedy expresa (≈1 h/día con TTI ≥ 1,5), lo que sugiere que 4.800 veh/h es alto. Es el riesgo más grande para el pitch.

**4. La bahía escolar no aporta en el CTM.** La demora del actual es idéntica con `cap_mult` de la zona escolar en 0,5, 0,67 y 0,85: la restricción en `MQS_out` no es activa con la demanda supuesta. Toda la ganancia de la propuesta viene de max-pressure + metering + ensanche. La bahía solo se puede defender con SUMO (detención de 40 s en `MQS_up`, `sumo_area.yaml`) o con evidencia de terreno.

**5. Diagrama fundamental.** Con `dens_jam=120` la propuesta pierde la ganancia (−10 % a +73 %) y con `onda=15, dens_jam=120` traslada fila (400 veh-h en aledañas con cap 2000). Con `dens_jam=160` todo mejora (−40 a −60 %). El resultado depende de la densidad de atasco más que de la capacidad.

**6. Tolerancia de fila 25/50/75 m** no cambia el veredicto en el caso base (semáforos falla, propuesta pasa).

**7. SUMO vs CTM (actual).** SUMO: demora media 162 s/veh, 814 pendientes en punta, fila K_up 1.494 m, 20.376 insertados. CTM: 93 s/veh, 165 pendientes, 20.115 generados. La micro es más pesimista y usa demanda distinta (+261 veh): no son comparables 1:1 hasta igualar demanda (B3).

## Resultado por punto
| # | Estado | Evidencia | Comentario |
|---|---|---|---|
| M1 | Aprobado | `VALIDACION_METRICAS.md` §1 | Demora, fila, completados y pendientes son las del track. Observación: la fila usa umbral 1,05·kc; documentar. (re-evaluar con estudio) |
| M2 | Observado | `sens_peso_escolar`, `sens_escolar_tol` | Umbrales razonables, pero la prueba es binaria y salta con cambios chicos (O_ESC 300 vs 450). Reportar el margen (Δ veh-h y Δ m), no solo ✓/✗. Sin reasignación de rutas. |
| M3 | Aprobado | `mc20/comparacion.csv` | `generados` = 20.115 en los 4 escenarios. |
| P1 | Observado | `sens_cap_demanda`, `sens_fd` | `caida_cap=0` y `dens_jam=120` cambian la conclusión (de mejora a neutra/peor). |
| P2 | Observado | `sens_cap_demanda`, `mc_demanda_kennedy`, `evidence/HALLAZGOS.md` | `O_K` sin conteo y la evidencia sugiere sobrestimación; con 4.000 la propuesta empeora. Punta escolar respaldada cualitativamente por la evidencia (peor congestión AM en Manquehue al sur). |
| P3 | Observado | `configs/kennedy_manquehue.yaml` | Giros y ciclos `[Supuesto]`. Ciclo 100 s sin fuente UOCT. |
| G1 | Observado | `evidence/HALLAZGOS.md` | OSM muestra expresa + laterales + rotonda; el CTM usa diamante de 2 semáforos (tarea O5). |
| V1 | Condicional | ver tabla de medidas | (re-evaluar con estudio) |
| V2 | Condicional | `configs` → `medidas.*.permisos` | Actores plausibles; falta confirmar si los ramales están en área concesionada de Costanera Norte. |
| V3 | Observado | `medidas.*.capex_uf = null` | Sin costos con fuente (M6, Matii). |
| V4 | n/d | – | Kennedy sin tarifas en el YAML; no se puede evaluar efecto en ingresos. |
| R1 | Observado | `sens_peso_escolar`, `mc_escolar_peso`, `mc20` | Robusta en MC (10/10 pasa con O_ESC 300 y 600), frágil en determinista y en P1/P2. |
| R2 | Aprobado | corrida local Windows, Python 3.13.8 | `python -m gemelo.todo` OK. `npm run build` no se probó (no toqué `visor/`). |

## Cambios de parámetros propuestos (no aplicados a `configs/`)
| Ruta YAML | Actual | Propuesto | Fuente | Efecto en demora propuesta | ¿Sigue sin traslado? |
|---|---|---|---|---|---|
| `parametros.caida_cap` | 0,08 | mantener, reportar rango 0–0,15 | Cassidy y Bertini 1999; Chung et al. 2007; Anderson y Davis 2020 | 0 → −5 %; 0,15 → −38 % | 0 → no; 0,15 → sí |
| `origenes.O_K.punta_vehh` | 4.800 | calibrar con velocidades de Oscar (O3); probar 4.400 | `evidence/HALLAZGOS.md` (TTI 1,75) | 4.400 → −23 % (MC); 4.000 → +16 % (MC) | sí |
| `escenarios.propuesta.peso_aledana` | 2,5 | mantener 2,5; agregar en el pitch el barrido como "costo de proteger Manquehue" | `sens_peso_escolar` | 3,0 → −11 % | 3,0 → sí en todo el rango |
| `parametros.dens_jam_vehkm_pista` | 140 | mantener, reportar rango | `[Supuesto]` (re-evaluar con estudio) | 120 → ≈0 %; 160 → −45 % | 120 depende |

Idea para B2 (no implementada): peso adaptativo (2,0 con fila baja en Manquehue, 3,0 con fila alta). Toca `gemelo/engine.py`, zona de conflicto: coordinar antes.

## Viabilidad de medidas
| Medida | Viable | Tecnología / caso real | Actor y permiso | Costo con fuente |
|---|---|---|---|---|
| Max-pressure en T1/T2 | Condicional | Varaiya 2013; integrado en controlador comercial (Q-Free MaxTime) en Minnesota, pocas pruebas de campo. UOCT controla ~99 % de los semáforos de Santiago; piloto Google Green Light (2025) solo recomienda planes | UOCT / SEREMITT; DT Las Condes | n/d |
| Ramp metering Manquehue→Kennedy | Condicional | Tecnología madura en otros países; caso en Chile n/d (re-evaluar con estudio) | Costanera Norte / MOP-DGC si es área concesionada; UOCT | n/d |
| Ensanche salida a 2 pistas | Condicional | Obra menor de demarcación y solera `[Supuesto]`; PIIMEP Las Condes 2025 cita mejoramiento del nudo Manquehue–Kennedy | Concesionaria / SERVIU / DOM Las Condes | n/d |
| Bahía escolar | Sí (gestión), sin efecto en CTM | Kiss & ride con inspectores `[Supuesto]` | DT Las Condes + colegios | n/d |
| Escalonamiento escolar | Sí | Acuerdo con colegios | Colegios, SEREMI Educación | 0 |

## Recomendación
Mantener la propuesta, pero presentar el −36 % como rango (−5 % a −45 % según caída de capacidad y densidad de atasco) y advertir que si Kennedy trae menos de ~4.200 veh/h la propuesta no ayuda; prioridad: calibrar `O_K` con las velocidades de Oscar antes del pitch.

## Fuentes
- Cassidy, M. y Bertini, R. (1999), *Some traffic features at freeway bottlenecks*: https://its.berkeley.edu/node/4136
- Rangos de caída de capacidad 3–18 % (revisión): https://research.tudelft.nl/files/75552687/2491_08.pdf y https://arxiv.org/pdf/2104.02399
- Anderson, M. y Davis, L. (2020), *Hypercongestion*: https://www.nber.org/papers/w24469.pdf
- Max-pressure, Varaiya: https://connected-corridors.berkeley.edu/sites/default/files/Max-Pressure%20Controller%20for%20Stabilizing%20Queues%20in%20Signalized%20Arterial%20Networks.pdf
- Max-pressure en controlador comercial, Minnesota: https://www.cts.umn.edu/news-pubs/news/2025/march/signals
- UOCT controla 99 % de los semáforos de Santiago (2012): https://anuariocdh.uchile.cl/index.php/CIT/article/view/29392/31171
- Green Light en Santiago: https://www.emol.com/noticias/Nacional/2025/01/16/1154383/google-trafico-inteligencia-artificial.html
