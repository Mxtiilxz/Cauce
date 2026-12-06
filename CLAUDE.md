# Cauce (antes CeroTaco): contexto para agentes (Claude Code, Codex, Cursor, etc.)

Leer completo antes de tocar código. Fuente única de verdad del proyecto; `AGENTS.md` apunta aquí.

## Producto
- Cauce (antes CeroTaco), lema "Que el taco no se desborde": gemelo digital que prueba medidas para reducir congestión en un nudo vial sin empujar la fila a calles vecinas.
- Producción: https://caucevial.vercel.app/ · repo https://github.com/Mxtiilxz/Cauce
- Hackathon Infrafuturo, track "Digital Twins para la movilidad urbana". Patrocina Patagonia.
- Pregunta del track: ¿cómo reducirías la congestión sin mover el taco a otra calle? Pruébalo con un gemelo digital.
- Equipo: Oscar Pichuman, Benjamín Buzeta, Matías López (Matii, `Mxtiilxz`).

## Casos
- Principal (nuestra solución): Av. Presidente Kennedy x Av. Manquehue Norte, punta AM con colegios, edificios y peatones. `configs/kennedy_manquehue.yaml`.
- Referencia / métrica: Vespucio Norte x Ruta 5 Norte. `configs/vespucio_norte_ruta5.yaml`.
- Opcional del track (no abordado): El Cortijo, ¿el acceso desde Vespucio Norte alivia el nudo o traslada la fila?

## Plazos y evaluación
- Entrega: domingo 6 dic 2026, 13:00 (Santiago). Jurado por mesas 13:45-15:45 (pitch + demo en vivo, cara a cara con otro equipo). Final en escenario 16:15.
- Rúbrica: Impacto 35 %, Creatividad 25 %, Funcionalidad 25 % (flujo completo funcionando), Complejidad técnica 15 %.
- El track exige: actual vs propuesta con la MISMA demanda; medir demora, filas, viajes completados y pendientes; costos, permisos e incentivos de la concesión; demo reproducible y ficha breve.

## Arquitectura
- Macro: CTM propio en Python (`gemelo/`). Escenarios, Monte Carlo, prueba de no desplazamiento, reporte HTML.
- Micro: SUMO (`sumo/`), red esquemática desde el YAML; actual y propuesta de Kennedy exportados como trayectorias (FCD) al visor; max-pressure de la propuesta por TraCI. Acople CTM-SUMO por TraCI: no implementado.
- Visor: React + deck.gl + MapLibre (`visor/`), lee JSON precalculados en `visor/public/data/`. Zoom 2D a 3D, botón "ver micro".
- Todo precalculado: la demo no depende de correr simulaciones en vivo.
- Ventanas: punta AM (YAML principal) y día completo 24 h (`gemelo/dia.py` + `configs/dia/<nudo>.yaml`; la AM del día es la del YAML). El visor cambia con "Punta AM / Día completo" o `?ventana=dia`.

```
configs/*.yaml  ->  gemelo/ (CTM)  ->  resultados/<nudo>/  (CSV, PNG, reporte.html)
                                  ->  visor/public/data/*.json  ->  visor (npm run dev / build)
sumo/ (SUMO)    ->  sumo/salidas/<nudo>/  ->  visor/public/data/fcd_dia/<nudo>/<esc>/<HH>.min.json
```

## Comandos
```bash
pip install -r requirements.txt
python -m gemelo.todo                 # COMANDO ÚNICO: ambos nudos + reportes + Monte Carlo + JSON visor (~2 min)
python -m gemelo configs/kennedy_manquehue.yaml --mc 10    # un nudo
python -m gemelo.dia configs/kennedy_manquehue.yaml       # día completo 24 h de un nudo (todo lo corre solo)
cd visor && npm install && npm run dev                      # visor en desarrollo
cd visor && npm run build                                   # sitio estático en visor/dist
cd sumo && ./correr_todo.sh kennedy_manquehue               # micro (pip install eclipse-sumo), ~5 min
python -m gemelo.punta_pm                                  # punta PM con metering y ensanche (todo lo corre)
python -m gemelo.ahorro                                    # ahorro absoluto veh-h/día, CLP/año, CO2 (todo lo corre)
python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml --param origenes.O_ESC.punta_vehh=300,600,900 --out resultados/qc_<nombre>/x
```
En Windows usar `python` o `py`; `correr_todo.sh` requiere Git Bash o WSL.

## Resultados actuales (mejor ajuste O3, recomendación común C2; supuestos, sin conteos)
Kennedy x Manquehue, demora total punta AM (veh-h), determinista (mediana Monte Carlo entre paréntesis):

| Escenario | veh-h | Demora Manquehue | ¿Traslada taco? |
|---|---|---|---|
| Actual | 432 (442) | 29 | - |
| Solo semáforos adaptativos + metering | 459 (448) | 64 | Sí (a Manquehue norte) |
| Propuesta AM, misma demanda | 412 (401), −5 % | 0 | No |
| Propuesta AM + entrada escolar escalonada | 388 (381), −10 % | 0 | No |

Propuesta AM (C2, `docs/RECOMENDACION_COMUN.md`):
- max-pressure acotado en ambos cruces: peso 2,5 a Manquehue y verde mínimo de 35 s;
- bahía de detención escolar;
- entrada escolar escalonada como complemento.

Ahorro (`resultados/kennedy_manquehue/ahorro.md`): 20 veh-h/día, 21,5 MM CLP/año, recupera 582–642 UF en 13–14 meses, ≈14 t CO2/año [SUPUESTO].

La propuesta elimina la fila de Manquehue sur (150 m → 0) y baja la demora en las 10 réplicas Monte Carlo (−0,3 % a −11 %). En la grilla de robustez O3 no traslada en ningún punto (`resultados/robustez_o3.md`). En SUMO (misma demanda y semilla) la demora baja 35 % (3.638 → 2.376 veh-h) sin traslado (`sumo/salidas/kennedy_manquehue/comparacion_sumo.md`).

Metering y salida a 2 pistas: no aportan en AM y en la punta PM tampoco (No viable: ensanche 0 %, metering +3,8 % y traslada a Manquehue sur; `resultados/kennedy_manquehue/punta_pm/resumen.md`). Con los supuestos anteriores (salida 20 %, forma original, escolar 600) la propuesta con ensanche bajaba la demora 87 %; ese es el escenario "salida saturada".
Vespucio (referencia): actual 989, solo incentivo 492, integral (+berma en punta) 2. Detalle en `docs/MODELO.md`.

## Supuestos y datos faltantes
Ver `SUPUESTOS.md` antes de presentar cifras. Lo crítico:
- Geometría, demandas, giros y punta escolar son supuestos. Sin conteos de flujo; hay velocidades observadas Mapbox/TomTom en `evidence/` (Oscar) para calibrar.
- Geometría del visor y de la red SUMO: trazado real OSM (red descargada por Oscar en `evidence/raw/osm/`), generado con `python -m gemelo.trazados_osm` -> `configs/trazados/<nudo>.json` según `configs/trazados_espec.yaml`. El dibujo se recorta al `largo_m` del YAML; la topología sigue siendo la del CTM (ramales esquemáticos sobre calles reales).
- Faltan: OPEX por medida, CAPEX de metering y control adaptativo, tarifas Costanera Norte eje Kennedy, horario TBP P8/P11.
- Docs externos: ficha https://claude.ai/artifact/MRA28Yq152RvW6etdeZRsb, costos/permisos https://claude.ai/artifact/JNhqBb3sJUnsEJGiHf7wbZ.

## Dueños por área (detalle en `TAREAS.md`, `.github/CODEOWNERS`)
- Matii: integración, visor CTM, pitch, costos/permisos/concesión.
- Benjamín: simulación micro (SUMO, comportamiento de conductores) y quality check de parámetros del CTM.
- Oscar: evidencia real (`evidence/`, velocidades Mapbox/TomTom 5–11 oct 2026), datos y calibración.
El commit inicial es la base común; no atribuir trabajo previo a nadie en particular.

## Quality check y convergencia
- Métricas y parámetros: `docs/VALIDACION_METRICAS.md`. QC por integrante: `docs/QUALITY_CHECK.md` -> `resultados/qc_<nombre>.md`.
- Protocolo y regla de convergencia a una recomendación común: `docs/COORDINACION.md`.
- Hallazgo R1 (punta escolar baja traslada) resuelto en C2: con verde mínimo de 35 s la propuesta no traslada con escolar de 165 a 1.058 veh/h (`resultados/robustez_o3.md`).

## Reglas de trabajo (obligatorias para personas y agentes)
1. Una rama por persona y tarea: `<nombre>/<tarea>` (ej. `benjamin/sens-kennedy`). Nunca commit directo a `main`.
2. PR pequeños, una tarea por PR, descripción de 3 líneas: qué, por qué, cómo se probó.
3. No romper el comando único: antes de abrir PR, `python -m gemelo.todo` debe terminar sin error. Si tocas el visor, `npm run build` también.
4. Al empezar una tarea, marcarla en `TAREAS.md` (responsable + "en curso"); al terminar, "hecha" en el mismo PR.
5. No cambiar cifras del README/CLAUDE.md a mano: regenerarlas con el comando y actualizar la tabla en el mismo PR.
6. Supuesto nuevo = línea nueva en `SUPUESTOS.md`. No inventar datos ni fuentes; si falta un dato, dejarlo como n/d.
7. Archivos pesados fuera de git (ver `.gitignore`): FCD crudo, `trips_*.json`, `tripinfo_*`, `node_modules`, `dist`. Límite práctico: archivos < 10 MB.
8. Configs YAML: no renombrar claves existentes; agregar nuevas con valor por defecto en `gemelo/scenario.py`.
9. Zonas de conflicto: `gemelo/engine.py` y `configs/kennedy_manquehue.yaml` los toca una persona a la vez; avisar en el chat del equipo.
10. Idioma: español en código, comentarios, commits y docs.

## Mapa del código
- `gemelo/engine.py`: CTM (celdas, merges, diverges, semáforos, metering, max-pressure).
- `gemelo/scenario.py`: carga YAML y aplica escenarios.
- `gemelo/report.py`: corridas, Monte Carlo, prueba de desplazamiento, reporte HTML.
- `gemelo/export_web.py`: JSON del visor y reducción de FCD.
- `gemelo/todo.py`: comando único.
- `sumo/`: construir_red, demanda, correr, descargar_osm (requiere internet a Overpass). `sumo_area.yaml` con supuestos micro.
- `visor/src/App.jsx`: app; `fcd.js` trayectorias; `colors.js` escala de densidad.
- `gemelo/sensibilidad.py`: barridos de parámetros sin editar YAML.
- `gemelo/trazados_osm.py`: polilíneas reales OSM por enlace (visor y SUMO).
- `evidence/`: evidencia observada y visor de velocidades (Oscar).
- `docs/`: `MODELO.md`, `VALIDACION_METRICAS.md`, `QUALITY_CHECK.md`, `COORDINACION.md`, `investigacion/<nombre>/`.
