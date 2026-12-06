# evidence/ (dueño: Oscar)

Evidencia observada (no simulada) de que el problema existe, y datos para calibrar el gemelo. Cifras clave en **`HALLAZGOS.md`**.

**Abrir:** `viewer/index.html` (doble clic; necesita internet para el mapa base y MapLibre). Mapa coloreado por velocidad, slider de la semana en franjas de 15 min, reproducción, vista 3D, tabla de movimientos, índice de tiempo de viaje Mapbox vs TomTom y diagrama espacio-tiempo.

| Carpeta interna | Nudo | Config del gemelo |
|---|---|---|
| `case1` | Vespucio Norte × Ruta 5 (Quilicura) | `configs/vespucio_norte_ruta5.yaml` |
| `case2` | Kennedy × Manquehue (Las Condes) | `configs/kennedy_manquehue.yaml` |

## Datos

- Semana escolar lun 5 – dom 11 oct 2026, 672 franjas de 15 min por nudo, completa en ambos.
- **Mapbox Directions** (`driving-traffic`, `depart_at`, `duration_typical`): fuente principal, 100 % de los tramos.
- **TomTom Routing** (`historicTrafficTravelTimeInSeconds`, `noTrafficTravelTimeInSeconds`): segunda fuente independiente; no cubre algunos ramales.
- Ambas son perfiles históricos típicos por día de la semana (GPS de vehículos reales). Verificado: todos los miércoles ago–oct devuelven el mismo valor.

## Estructura

```
viewer/index.html          visor con datos incrustados (generado)
viewer/template.html       plantilla del visor
data/<caso>.json           velocidades por tramo y franja + series por movimiento (entrada del visor)
data/<caso>_metrics.json   métricas: TTI, horas sobre umbral, tramos críticos, correlación entre fuentes
cases/<caso>/              arms.json (brazos), segments.geojson (tramos y movimientos), planes de consulta
raw/osm/                   red vial OpenStreetMap (Overpass)
raw/mapbox|tomtom/*.csv.gz respuestas crudas por franja y tramo (comprimidas; el análisis las lee directo)
scripts/                   build_segments, mapbox_collect, tomtom_chain, analyze, build_viewer
```

## Reproducir

Desde `evidence/` (sólo Python estándar, sin dependencias):

```bash
python3 -I scripts/analyze.py case1 && python3 -I scripts/analyze.py case2 && python3 -I scripts/build_viewer.py
```

Descargar de nuevo (requiere `TOMTOM_KEY` y `MAPBOX_TOKEN` en `.env` en la raíz del repo, ya ignorado por git):

```bash
python3 -I scripts/build_segments.py raw/osm/case2_full.json cases/case2/arms.json cases/case2/segments.geojson 250
python3 -I scripts/mapbox_collect.py check cases/case2/segments.geojson cases/case2/mapbox_plan.json
MB_WORKERS=6 python3 -I scripts/mapbox_collect.py collect cases/case2/mapbox_plan.json raw/mapbox/case2_week.csv 2026-10-05T00:00 672 15
python3 -I scripts/tomtom_chain.py calibrate cases/case2/segments_tomtom_subset.geojson cases/case2/tomtom_plan.json
python3 -I scripts/tomtom_chain.py collect cases/case2/tomtom_plan.json raw/tomtom/case2_week.csv 2026-10-05T00:00:00 672 15
```
Cuotas: Mapbox ~300 consultas/min (13 por franja en `case2`); TomTom 2.500/día gratis (1 por franja). Las descargas son reanudables.

## Método (resumen)

1. Movimientos entre brazos del nudo = camino más corto en el grafo OSM; divididos en tramos dirigidos únicos de ≤250–300 m.
2. Mapbox: waypoint ~25 m dentro de cada tramo y restricción de rumbo (`bearings`) para no caer en la calzada contraria; cada tramo validado contra su largo OSM.
3. TomTom: todos los movimientos encadenados en una consulta por franja; la calibración descarta puntos que TomTom ubica en la calzada contigua; cada dato se asigna a la hora real de salida de su tramo.
4. Flujo libre = percentil 95 de la velocidad semanal (Mapbox) o tiempo sin tráfico (TomTom). Estado: ≥80 % fluido, 60–80 % moderado, 40–60 % lento, <40 % congestionado.

## Uso para calibrar el gemelo (tarea O3)

Comparar velocidad por tramo y franja del CTM (`resultados/<nudo>/series_actual.csv`, velocidad = flujo/densidad) contra `data/<caso>.json` (`mb.<tramo>.kmh`). Los tramos tienen nombre OSM y largo en `cases/<caso>/segments.geojson`.

No subir credenciales: las keys sólo viven en `.env`.
