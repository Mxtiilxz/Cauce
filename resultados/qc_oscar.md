# QC Oscar – sáb 5 / dom 6 dic 2026, madrugada
Estudio base: `docs/investigacion/oscar/fuentes_datos_trafico_santiago.md`, `evidence/HALLAZGOS.md`, calibración O3 (`resultados/qc_oscar/calibracion.md`).
Commit evaluado: `f591095` (main). Rama: `oscar/demanda-od`.
Foco asignado: P2 (demanda), G1 (geometría), V1 (viabilidad). Incluye la **tabla origen-destino de punta** pedida en el prompt común.

Convención: `[SUPUESTO]` = sin fuente. Las cifras del CTM usan demandas supuestas; "mejor ajuste" = configuración de O3 que mejor reproduce las velocidades observadas (`R_off` 0,10, punta corrida a 08:15–08:45).

## Resumen para la recomendación común (C2)
1. **Demanda de Kennedy: 4.400–4.800 veh/h, no 4.000.** Ninguna fuente apunta a 4.000. Ver la tabla origen-destino.
2. **Demanda escolar: 165–1.058 autos/h (central 484)**, calculada con la matrícula oficial MINEDUC de 5 colegios a menos de 900 m del nudo. El 600 del YAML está dentro del rango.
3. **Apumanque no aporta en la punta AM:** abre a las 10:00.
4. **Lo que decide si la propuesta funciona no es la demanda, sino si la salida Kennedy→Manquehue se satura.**
   - En la base, la propuesta gana y no traslada el taco en todo el rango escolar (−35 % a −52 %).
   - En el mejor ajuste, pierde en todo el rango (+3 % a +28 %) y traslada el taco.
   - Lo observado (O3) no muestra fila en esa salida en la punta AM.
5. **La geometría del CTM no es la real.** La salida y la entrada son calzadas laterales de 2–3 pistas, no ramales de 1 pista; hay rotondas al norte; los largos difieren entre 30 % y 110 %. Esto explica parte del punto 4.

## Tabla origen-destino de punta AM (06:30–09:30, Kennedy x Manquehue)
"¿De dónde sale este número?": cada fila trae fuente o método. Los veh/h son de la hora punta.

| Tipo | Origen → destino (CTM) | YAML actual | Propuesto | Fuente o método | Confianza |
|---|---|---|---|---|---|
| **De paso** | Kennedy oriente → poniente (`O_K`, 80 % sigue derecho) | 4.800 | **4.400–4.800** (mantener 4.800) | Velocidades Mapbox (O3): Kennedy opera cerca de su capacidad sin quebrarse (0,52–0,68 de su velocidad libre a las 08:30). Capacidad de 3 pistas ≈ 6.000. Capa SECTRA/OCUC `flujo_v_h`: 5.553 al poniente y 3.332 al oriente (clases múltiplos de 1.111, método no documentado: sólo orden de magnitud) | Media |
| De paso | Kennedy → salida a Manquehue (`N1.giros.K_up.R_off`) | 20 % (960) | **10 % (480)** o más capacidad de salida | La salida `c2-s062` va a 64–72 km/h en punta (libre 69): no hay fila (O3) | Media (un tramo de 99 m; confirmar con Street View) |
| **De paso** | Manquehue desde el norte (`O_MQS`) | 1.800 | mantener `[SUPUESTO]` | Capa SECTRA/OCUC: 1.111–3.332 por calzada cerca del nudo (sentido no verificable en la capa). Sin conteos | Baja |
| De paso | Manquehue desde el sur (`O_MQN`) | 1.500 | mantener `[SUPUESTO]`; incluye ~112 (38–244) apoderados del Colegio Alemán anexo Vitacura | Igual que arriba; parte escolar por matrícula MINEDUC | Baja |
| **Colegios** | Apoderados bajando por Manquehue al sur (`O_ESC`) | 600 | **484 (165–1.058)** | Matrícula oficial MINEDUC 2025 de los colegios a < 900 m al sur del nudo o en el nudo: San Pedro Nolasco 1.000, Alemán 1.153, Árabe 434, Leonardo Da Vinci 499, SEK 1.615 = **4.701 alumnos**. Autos/h = matrícula × p_auto 0,60 (0,40–0,75) × desde el norte 0,30 (0,20–0,40) ÷ alumnos/auto 1,4 (1,6–1,2) × en hora punta 0,80 (0,70–0,90). Los cuatro factores son `[SUPUESTO]` | Matrícula: alta. Factores: baja |
| Colegios | Forma horaria escolar (`O_ESC.forma`) | punta 07:15–07:30 | **punta 07:45–08:15** | Mínimo de velocidad observado en Manquehue sur a las 08:30 (O3) | Media |
| **Apumanque** | Clientes del mall (Manquehue Sur 31, en Apoquindo, ~1,3 km al sur del nudo) | – | **0 en 06:30–09:30** | Horario oficial lun–sáb 10:00–20:30 (apumanque.cl/horarios-mall). Queda fuera de la red modelada; sólo pesaría en la punta PM y el fin de semana. Trabajadores antes de las 10:00: n/d | Alta (horario) |

Reproducir:
- `python evidence/scripts/demanda_colegios.py <CSV Directorio MINEDUC 2025>` → `evidence/data/colegios_case2.csv`. Trae los 22 colegios a < 2 km con matrícula, mensualidad y distancia.
- Prueba en el CTM: `resultados/qc_oscar/demanda_od/esc_base/error.csv` y `esc_mejor_ajuste/error.csv`.

### ¿La conclusión cambia dentro del rango? (determinista, Δ demora vs actual y prueba de no traslado)
| `O_ESC` (veh/h) | Base: propuesta | Base: solo semáforos | Mejor ajuste: propuesta | Mejor ajuste: solo semáforos |
|---|---|---|---|---|
| 165 (bajo) | −49 % ✓ | −82 % ✗ | +28 % ✗ | +4 % ✗ |
| 484 (central) | −35 % ✓ | −41 % ✗ | +19 % ✗ | +3 % ✗ |
| 600 (YAML) | −36 % ✓ | −12 % ✗ | +11 % ✗ | +6 % ✗ |
| 1.058 (alto) | −52 % ✓ | +6 % ✗ | +3 % ✗ | +11 % ✗ |

En ninguna de las dos configuraciones la demanda escolar cambia el veredicto. Lo que lo cambia es el comportamiento de la salida a Manquehue: base contra mejor ajuste. "Solo semáforos" traslada el taco en las 8 combinaciones; ese mensaje del pitch se sostiene.

## Resultado por punto
| # | Estado | Evidencia | Comentario |
|---|---|---|---|
| M1 | Aprobado | QC Benjamín | Sin observaciones nuevas. |
| M2 | Observado | `calibracion.md`, `demanda_od/` | La prueba detecta bien el traslado. En el mejor ajuste falla por fila nueva en Manquehue norte (`MQN_up`), una calle aledaña que sí está modelada. Ojo: no hay reasignación de rutas. |
| M3 | Aprobado | `calibracion/mc_*` | Misma demanda en todos los escenarios de cada corrida. |
| P1 | Observado | QC Benjamín; O3 | El CTM sólo produce velocidades "libre o atascado", nunca intermedias sostenidas: no se ajusta la congestión moderada observada (Kennedy 0,5–0,7, Manquehue norte 0,65–0,70). |
| **P2** | **Observado** | Tabla origen-destino; `calibracion.md` | `O_K` respaldada por velocidades (4.400–4.800). `O_ESC` respaldada por matrícula oficial con factores `[SUPUESTO]` (165–1.058). `O_MQS`/`O_MQN` sin respaldo. **La conclusión no cambia con la demanda escolar, pero sí con el giro a la salida (20 % → 10 %).** Forma horaria: correr la punta a 08:15–08:45. |
| P3 | Observado | `nodos.N1.giros`; O3 | El giro del 20 % a la salida contradice lo observado. Ciclos y repartos de verde: n/d (sin datos UOCT; el OSM descargado no trae nodos de semáforo). |
| **G1** | **Observado** | `evidence/data/case2.json` (tramos OSM), tabla abajo | El tipo de enlace difiere: la vía real es expresa + calzadas laterales con rotondas al norte (Rotonda Irene Frei, Rotonda Manquehue Norte); el CTM es un diamante de 2 semáforos. La salida y la entrada reales son laterales de 2–3 pistas, no ramales de 1 pista. Largos: ver tabla. |
| **V1** | **Condicional** | QC Benjamín (tabla de medidas); O3; PIIMEP Las Condes 2025 p. 47 | Ver la tabla de viabilidad. Las medidas son técnicamente viables, pero **la evidencia no justifica metering ni ensanche de la salida en la punta AM**. Sí justifica actuar en Manquehue sur a las 08:15–08:45 (punta escolar). |
| R1 | Observado | `calibracion.md`, `demanda_od/` | Robusta en la base (MC 10/10, todo el rango escolar). **Falla en el mejor ajuste**: MC 0/10 y todo el rango escolar. |
| R2 | Aprobado parcial | `python -m gemelo.todo` OK en Linux, Python 3.14 (2 min 11 s) | `npm run build` no probado en mi PC (sin `npm install`). |

### G1: geometría CTM vs OSM (tramos observados en el mismo sentido)
| Enlace | CTM | OSM | Diferencia |
|---|---|---|---|
| K_up / K_mid / K_dn | 3 pistas, 1.500 / 400 / 1.500 m | 3–4 pistas, 707 / 238 / 896 m (tramos evaluados) | Pistas OK; los largos del CTM son mayores que el tramo observado (la expresa sigue fuera del área). |
| R_off (salida) | 1 pista, 300 m, 35 % de verde | ramal de 1 pista (99 m) + **lateral de 3 pistas** (452 m) | La capacidad real de la salida es mayor que la del CTM. |
| R_on (entrada) | 1 pista, 300 m | **lateral de 2 pistas** + ramal de 1 pista, 532 m | Similar en la incorporación. |
| MQS_up | 3 pistas, 600 m | 3 pistas, 884 m, **pasa por la Rotonda Irene Frei** | Falta la rotonda: es una demora que el CTM no tiene. |
| MQS_mid / MQN_mid (puente) | 3 pistas, 150 m | 4 pistas, 117 / 93 m | El puente real tiene 1 pista más. |
| MQS_out / MQN_up / MQN_out | 3 pistas, 600 m | 3 pistas, 727–856 m | Pistas OK, largos +20–40 %. |
Semáforos reales: n/d.

## Cambios de parámetros propuestos (no aplicados; `configs/` es de Benjamín y pasa por C2)
| Ruta YAML | Actual | Propuesto | Fuente | Efecto en demora propuesta | ¿Sigue sin traslado? |
|---|---|---|---|---|---|
| `origenes.O_K.punta_vehh` | 4.800 | mantener (rango 4.400–4.800) | O3; capa SECTRA/OCUC | – | – |
| `origenes.O_ESC.punta_vehh` | 600 | 484 (rango 165–1.058) | MINEDUC 2025 + factores `[SUPUESTO]` | base −35 %; mejor ajuste +19 % | base sí; mejor ajuste no |
| `origenes.O_ESC.forma` | punta 07:15–07:30 | `[0.05, 0.05, 0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05]` | O3 | incluido en mejor ajuste | – |
| `demanda.forma` | punta 07:30–08:00 | `[0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70]` | O3 | incluido en mejor ajuste | – |
| `nodos.N1.giros.K_up` | K_mid 0,80 / R_off 0,20 | 0,90 / 0,10, **o** mantener 0,20 y dar a `R_off` la capacidad de la lateral (2–3 pistas) | O3 (`c2-s062` sin fila), G1 | +12 % (MC) | no (0/10) |

**Regla de convergencia aplicada a la demanda:** `O_K` 4.800 tiene fuente (O3) y coincide con el QC de Benjamín (que pedía calibrarla, no fijarla en 4.000) → se mantiene. `O_ESC` pasa a tener fuente (MINEDUC) → 484 con rango 165–1.058.

## Viabilidad de medidas (V1)
| Medida | Viable | Lo que dice la evidencia real | Actor y permiso | Costo con fuente |
|---|---|---|---|---|
| Ensanche de salida Kennedy→Manquehue | Condicional | La salida no muestra fila en la punta AM (O3). La lateral real ya tiene 3 pistas (G1). Puede servir en la punta PM: el movimiento Kennedy → Manquehue Sur llega a TTI 1,98 a las 18:00 (HALLAZGOS). PIIMEP Las Condes 2025 cita "mejoramiento del nudo Manquehue – Av. Kennedy" | Costanera Norte / MOP-DGC, SERVIU, DOM Las Condes | n/d (M6) |
| Ramp metering Manquehue→Kennedy | Condicional | El cuello observado de Kennedy está al poniente (`K_dn` 0,52). El CTM no tiene caída de capacidad en el destino `D_K`, así que no puede mostrar ganancia allí. `[SUPUESTO]` que aplique | Costanera Norte / MOP-DGC; UOCT | n/d |
| Max-pressure en los 2 cruces | Condicional | La lógica es válida, pero los cruces modelados no son los reales (rotondas y laterales, G1) | UOCT, DT Las Condes | n/d |
| Bahía escolar / kiss & ride | Sí (gestión) | **Es la medida mejor apuntada por la evidencia:** el peor movimiento AM es Manquehue Norte → Sur (TTI 2,17 a las 08:30) y hay 4.701 alumnos en 5 colegios a < 900 m | DT Las Condes + colegios | n/d |
| Escalonamiento escolar | Sí | Igual que arriba; actúa justo en la punta observada (08:15–08:45) | Colegios, SEREMI Educación | 0 |

## Lectura según la rúbrica del jurado
| Criterio (peso) | Qué aporta este QC | Riesgo si no se ajusta | Recomendación para el pitch (C6) |
|---|---|---|---|
| **Impacto (35 %)** | El problema es real y medido: Manquehue Norte → Sur pasa de 2,9 a 6,3 min a las 08:30 (TTI 2,18, 10,5 h por día hábil con TTI ≥ 1,5), y afecta a ~4.700 alumnos de 5 colegios pegados al nudo. | Prometer "−36 %" cuando con datos reales la propuesta empeora es un impacto que se cae con una pregunta del jurado. | Contar el impacto en personas: apoderados y alumnos, minutos perdidos por viaje observados. Presentar el ahorro como rango condicionado. |
| **Creatividad (25 %)** | El aporte novedoso no es "un semáforo inteligente", sino **probar que una medida no traslada el taco y calibrar el gemelo con velocidades reales**. O3 mostró que el gemelo detecta cuándo la solución obvia (metering + ensanche) no sirve. | Si se presenta como un optimizador de semáforos más, se parece a lo que ya existe (UOCT, Green Light). | Mensaje: "nuestro gemelo dice cuándo NO hacer la obra". Mostrar la figura de calibración. |
| **Funcionalidad (25 %)** | Flujo completo reproducible: datos reales → calibración → CTM → prueba de no traslado → visor, con un comando (`gemelo.todo`) y scripts versionados (`calibrar_ctm.py`, `demanda_colegios.py`). | Si la demo muestra cifras base que el propio QC contradice, se ve como promesa. | Demo: visor de evidencia → visor CTM → prueba de no traslado en vivo sobre el escenario calibrado (M3 + M1). |
| **Complejidad técnica (15 %)** | CTM propio, SUMO, Monte Carlo, barrido de 120 combinaciones contra 11 enlaces × 12 franjas observadas, y matrícula oficial georreferenciada. | – | Una lámina: arquitectura más pipeline de calibración. |

## Recomendación
- **Demanda (para C2):** adoptar `O_K` 4.800 (rango 4.400–4.800), `O_ESC` 484 (165–1.058) y la forma horaria corrida a la punta observada. Apumanque = 0 en AM.
- **Lo crítico para el pitch:** la recomendación común tiene que elegir entre la base (salida saturada, −36 %) y el mejor ajuste (salida libre, la propuesta no sirve). La evidencia apoya el mejor ajuste.
- **Lo que sugiero:**
  - Reenfocar la propuesta en **Manquehue sur en la punta escolar**: bahía escolar, escalonamiento y max-pressure con prioridad a Manquehue. Ahí está el taco medido.
  - Que B2 la barra sobre el mejor ajuste.
  - Dejar metering y ensanche como medida para la punta PM, condicionada a nueva evidencia.

## Fuentes
- MINEDUC, Directorio Oficial de Establecimientos 2025 (datos abiertos): https://datosabiertos.mineduc.cl/directorio-de-establecimientos-educacionales/
- Apumanque, horario: https://apumanque.cl/horarios-mall/
- Capa "Flujo Vehicular en el Área Metropolitana de Santiago" (fuente SECTRA, publicada por Observatorio de Ciudades UC, ref. 30-04-2026): https://hub.arcgis.com/datasets/1e8ef7a4422741f6b626fb86a2c359f8_0
- Velocidades Mapbox/TomTom y OSM: `evidence/` (O1–O3).
- PIIMEP Las Condes 2025, p. 47: https://archivos.lascondes.cl/descargas/2025/landings/piimep/2025_09_10_PIIMEP_Resumen_Ejecutivo.pdf
