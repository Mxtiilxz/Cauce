# Tareas

> **Agentes: revisen su asignación actualizada y reorienten su trabajo** (rebalance 6 dic, 23:35).

## Asignación actualizada (6 dic, 23:35)
| Persona | Tareas |
|---|---|
| Matii | M1 panel de no traslado, M2 publicar visor, M8 pruebas de la app y entrega |
| Benjamín | B2 hallazgo R1, B3 SUMO propuesta, M6 costos (salida a 2 pistas y bahía escolar), C2 recomendación común (09:00) |
| Oscar | O3 calibración, O4 QC, M3 enlazar visor de evidencia, C3 ficha final con datos calibrados |
| Todos | C6 pitch de 3 min y video de respaldo: Oscar problema y evidencia, Benjamín solución y validación, Matii demo |

Entrega: dom 6 dic 13:00. Estado: pendiente / en curso / hecha. P1 = necesaria para la demo, P2 = suma puntos, P3 = si sobra tiempo.
El commit inicial es la base común del equipo; las tareas de abajo parten desde ahí.

## Explorar Santiago (simular en cualquier punto, 6 dic 03:50)
Contratos: `api/CONTRATO.md`. Plan: https://claude.ai/artifact/2LTYG4So2iqEDCUFVgFFmn. Congelar código a las 11:00; la demo principal sigue siendo Kennedy calibrado.
| # | P | Tarea | Responsable | Estado |
|---|---|---|---|---|
| E1 | P1 | Red OSM de Santiago en teselas + `gemelo/red_osm.py` (contrato 1); validar cifras del catálogo | Oscar (`oscar/red-santiago`) | hecha (Oscar): teselas en `data/osm`, `red()` ~0,01 s y <25 MB; revisión del catálogo en `resultados/qc_oscar/catalogo_medidas_revision.md`; 6 dic: catálogo con fuente y link por cifra, permiso e incentivo, [SUPUESTO] donde no hay; 10–40 UF pasan del adaptativo a la reprogramación (La Tercera: es reconfigurar el controlador) |
| E2 | P1 | `gemelo/autoconfig.py`: red -> cfg CTM + spec 24 h + escenarios del catálogo (contrato 2) | Benjamín (`benjamin/autoconfig`) | hecha (Benjamín), integrada con E1 y E3: revisada con la red OSM real en los 5 círculos de la demo; espera semafórica (Webster) en la demora de Explorar (`gemelo/espera_semaforo.py`) |
| E3 | P1 | `configs/catalogo_medidas.yaml` + `gemelo/analista.py` (Gemini, Groq, plantilla) | Matii (`matii/api-explorar`) | hecha (Matii): ficha con cifras solo del catálogo; IA solo redacta, si inventa cifras se usa plantilla |
| E4 | P1 | API FastAPI + Dockerfile Railway + modo Explorar en el visor + 5 círculos precalculados | Matii (`matii/api-explorar`) | en curso (Matii): API, Vercel y visor listos en modo demo; falta integrar E1 y los precalculados (`scripts/precalcular_explorar.py`). QC Oscar (6 dic, `resultados/qc_oscar/explorar.md`): Mapbox responde 401 en producción, precalculados sin token; −32 % de reprogramación igual en todos los cruces; `/evidencia/` da 404 |
| E5 | P1 | Criterios de selección de calles en la respuesta y la UI + `docs/MODELO_GENERAL.md` (modelo según fuente de datos) | Matii (`matii/criterios-calles`) | hecha (Matii) |
| E6 | P1 | Explorar: pasos guiados, botón "Elegir nueva zona" tras cualquier resultado, cancelar análisis y auto-inclinación sin pelear con los gestos | Matii (`matii/explorar-flujo`) | hecha (Matii) |

## Dueños por área

| Área | Carpetas | Dueño | Apoyo |
|---|---|---|---|
| Integración, visor CTM, pitch y concesión | `visor/`, `gemelo/todo.py`, `gemelo/export_web.py`, `README.md`, `CLAUDE.md`, `docs/investigacion/equipo_matii/` | Matii | - |
| Simulación micro y quality check de parámetros | `sumo/`, `gemelo/engine.py`, `gemelo/scenario.py`, `gemelo/report.py`, `gemelo/sensibilidad.py`, `configs/` (parámetros, nodos, escenarios) | Benjamín | Matii |
| Evidencia, datos reales y calibración | `evidence/`, `configs/` (demanda, `perfil_vehh`), `SUPUESTOS.md` (datos) | Oscar | Benjamín |

## Matii (integración, visor, pitch)
| # | P | Tarea | Estado |
|---|---|---|---|
| M1 | P1 | Visor: panel de prueba de no traslado por calle (cumple / no cumple) y Δ vs actual | hecha |
| M2 | P1 | Publicar visor estático (GitHub Pages) y link de respaldo | en curso (Matii): workflow listo, falta activar Pages en Settings |
| M3 | P1 | Integrar evidencia de Oscar en el flujo de la demo (enlace o pestaña al visor de evidencia) | hecha (Oscar): botón "Evidencia real" en el panel y "Volver al gemelo" |
| M4 | P1 | Guion de demo 3 min y pitch: evidencia real -> solo semáforos traslada -> propuesta sin traslado | pendiente |
| M5 | P1 | Integrar recomendación común (`docs/RECOMENDACION_COMUN.md`) en README, CLAUDE.md y ficha | pendiente |
| M6 | P2 | Costos, permisos y concesión adaptados a Kennedy (Costanera Norte, Las Condes, UOCT); CAPEX/OPEX en `medidas`, foco salida a 2 pistas y bahía escolar | hecha en costos (Benjamín, `docs/investigacion/benjamin/costos_m6.md`); OPEX n/d |
| M7 | P1 | Visor y red SUMO sobre trazado real OSM (`gemelo/trazados_osm.py`, `configs/trazados/`) | hecha |
| M8 | P1 | Pruebas de la app (flujo completo en PC limpio) y entrega 13:00 | en curso (Matii): nube OK con micro SUMO 24 h en teselas, UI plegable y lazos en todas las vistas; falta prueba en PC con GPU |

## Benjamín (simulación micro y QC de parámetros)
| # | P | Tarea | Estado |
|---|---|---|---|
| B1 | P1 | Subir estudio a `docs/investigacion/benjamin/` y correr QC (`docs/QUALITY_CHECK.md`, foco M y P) -> `resultados/qc_benjamin.md` | hecha (Benjamín): `resultados/qc_benjamin.md`; sin estudio propio, QC con fuentes del repo y literatura |
| B2 | P1 | Resolver hallazgo R1: propuesta falla prueba con O_ESC=300 (fila 150 m en puente). Barrer `peso_aledana` o ajustar control | hecha (Benjamín): `resultados/robustez.md`, `python -m gemelo.robustez`; ningún control funciona en todo el rango, propuesta robusta en 51 % de la grilla. Repetido sobre el mejor ajuste O3 (`resultados/robustez_o3.md`): con verde mínimo 35 s, sin metering ni ensanche, no traslada en el 100 % de la grilla y da −5 % en el mejor ajuste |
| B3 | P1 | Simulación micro Kennedy en SUMO: escenario propuesta además de actual, con comportamiento de conductores configurable (sigma, tau, detención escolar) | hecha (Benjamín): `resultados/sumo_kennedy.md`; propuesta YAML −11 % pero traslada a Manquehue norte; con peso MQN 12–16 −14/−17 % sin traslado |
| B4 | P2 | Exportar FCD de la propuesta al visor ("ver micro" actual vs propuesta) | hecha (Benjamín): `fcd_kennedy_manquehue_propuesta.min.json`, ventana 07:30–08:00 |
| B5 | P2 | SUMO: aplicar splits de semáforo del YAML; red real OSM (`sumo/descargar_osm.py`, `mapeo_osm`) | splits hechos (Benjamín, `sumo/semaforos.py`); red OSM completa pendiente (hoy: esquemática sobre trazado OSM, M7) |
| B6 | P2 | Sensibilidad de capacidad, caída de capacidad y demandas (rangos de `docs/VALIDACION_METRICAS.md`) | hecha (Benjamín): junto con B2 en `resultados/robustez.md` |
| B7 | P1 | Antes de C2, revisar coherencia del modelo (vista en el visor): 1) en la propuesta `R_off` llega a 266 veh/km/pista, sobre el tope de 140, porque `cap_mult: {R_off: 2.0}` duplica la capacidad sin agregar la 2ª pista (revisar si debe cambiar `pistas` o el cálculo de densidad); 2) a las 07:30 SUMO propuesta muestra fila en Manquehue sur y el CTM la da fluida | hecha (Benjamín): ver `resultados/b7_coherencia.md` |
| B9 | P1 | Punta PM: propuesta + metering y + salida a 2 pistas, misma demanda, prueba de no traslado | hecha (Benjamín, cubierto por Matii): `gemelo/punta_pm.py`, `resultados/kennedy_manquehue/punta_pm/resumen.md`; No viable (ensanche 0 %, metering +3,8 % y traslada a Manquehue sur) |
| B10 | P1 | Ahorro absoluto Kennedy para ficha y pitch: veh-h/día, CLP/año, recuperación y CO2 | hecha (Benjamín, cubierto por Matii): `gemelo/ahorro.py`, `resultados/kennedy_manquehue/ahorro.md`; 20 veh-h/día, 21,5 MM CLP/año, 13–14 meses, ≈14 t CO2/año |
| B11 | P1 | Repaso de precisión del gemelo contra lo medido (demanda en rangos, salidas, Webster) | hecha (Benjamín, cubierto por Matii): `resultados/precision_modelo.md`; RMSE 0,287 es el límite con los datos actuales; Webster opcional (`parametros.espera_semaforo`) |
| B8 | P1 | Visor: autos SUMO en todos los escenarios (Kennedy y Vespucio), autos tomando los ramales y lazos del trébol de Kennedy, más relieve de edificios y calles | hecha (Benjamín): rama `benjamin/visor-autos`, `sumo/trebol.py` |

## Oscar (evidencia, datos y calibración)
| # | P | Tarea | Estado |
|---|---|---|---|
| O1 | P1 | Subir `evidence/` (visor, datos Mapbox/TomTom, scripts) y `evidence/HALLAZGOS.md` con fuentes | hecha |
| O2 | P1 | Descargar velocidades de Kennedy x Manquehue (semana 5–11 oct 2026, 15 min) | hecha |
| O3 | P1 | Calibración: comparar velocidad por tramo y franja CTM actual vs Mapbox/TomTom; proponer ajustes de demanda y forma horaria (`resultados/qc_oscar/calibracion.md`) | hecha |
| O4 | P1 | QC (`docs/QUALITY_CHECK.md`, foco P2, G1, V1) -> `resultados/qc_oscar.md`, incluye tabla origen-destino de punta (de paso, colegios, Apumanque) | hecha |
| O5 | P2 | Validar geometría Kennedy x Manquehue (pistas, largos, ramales) con imagen satelital | pendiente |
| O6 | P2 | Solicitud por Transparencia de flujos UOCT / pórticos (dejar constancia aunque no llegue a tiempo) | pendiente |
| O7 | P1 | Validar vista "Dato real" y tabla gemelo vs real del visor (horas, tramos, cortes 80/60/40) | hecha (Oscar): evidencia bien usada (`resultados/qc_oscar/validacion_dato_real.md`). **Para Matii (visor):** la tabla sale casi toda roja porque el CTM marca 100 % sin fila; marcar rojo sólo si uno tiene taco (< 40 %) y el otro no (≥ 60 %), y usar media armónica en `linkR`. El taco fantasma en R_off/K_up se corrige en C2 |
| O8 | P1 | Día completo 24 h (AM + PM) en ambos nudos: `gemelo/dia.py`, `configs/dia/`, selector "Punta AM / Día completo" en el visor, resumen por periodo y prueba de no traslado por periodo | hecha (Oscar), sobre la configuración C2: `resultados/<nudo>/dia/resumen.md`. Validado con `validar_dato_real.py --ventana dia`: acierta las horas con taco (08 y 17–18 h); falta la fila PM de Manquehue sur y sobra taco en Kennedy aguas abajo (`D_K`). Factores PM [SUPUESTO] |
| O9 | P1 | Autos animados en toda la simulación (punta AM, día completo y Explorar): autos del gemelo desde la densidad y velocidad CTM (`visor/src/autosCtm.js`); SUMO se mantiene en la franja morada, también en el día completo | hecha (Oscar, `oscar/autos-continuos`) |

## Comunes
| # | P | Tarea | Responsable | Estado |
|---|---|---|---|---|
| C1 | P1 | Verificar `python -m gemelo.todo` y `npm run build` en cada PC | Todos | pendiente |
| C2 | P1 | Recomendación común a partir de los 3 QC (`docs/COORDINACION.md`), límite dom 09:00 | Benjamín | hecha: `docs/RECOMENDACION_COMUN.md` (mejor ajuste O3, propuesta AM en Manquehue sur, metering y ensanche para PM) |
| C3 | P1 | Ficha final con datos calibrados (problema, propuesta, resultados, costos/permisos/concesión) | Oscar | hecha: `docs/FICHA.md` en 1 página (cifras C2, SUMO, robustez, día 24 h, punta PM y ahorro de Benjamín; costos con link) + sección "Explorar: cualquier cruce" con sus límites (6 dic, Oscar). Pendiente M5 (Matii): enlazarla en README |
| C6 | P1 | Pitch de 3 min y video de respaldo (Oscar problema y evidencia, Benjamín solución y validación, Matii demo) | Todos | en curso: guion de Benjamín en `docs/investigacion/benjamin/pitch_solucion_validacion.md`; tramo de Oscar en `docs/pitch/pitch_problema_evidencia.md`; guion repartido (juez / público) y guía del video de 90 s en `docs/pitch/`. Falta captura "Dato real" 08:30 y grabar el video |
| C7 | P1 | Demo como producto: diagnóstico del 401 de Mapbox (`/api/salud?mapbox=1`, token limpio de espacios/comillas), cruces de ejemplo de Explorar con tabla actual vs propuestas y enlace `?nudo=explorar&caso=apoquindo`, informe descargable (HTML, se guarda como PDF), planes y precios (docs/NEGOCIO.md) y cifras C2 en README/GUIA_ESTUDIO | Benjamín | hecha: rama `benjamin/demo-producto`. Falta en Vercel: token Mapbox válido en `MAPBOX_TOKEN` y redeploy |
| C4 | P3 | Reto opcional El Cortijo | - | pendiente |
| C5 | P3 | Acople CTM-SUMO por TraCI | - | pendiente |
