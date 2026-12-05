# evidence/ (dueño: Oscar)

Evidencia observada (no simulada) de que el problema existe, y datos para calibrar el gemelo.

- Fuente: velocidades históricas Mapbox y TomTom (perfiles típicos medidos con GPS), semana escolar 5–11 oct 2026, franjas de 15 min, ambos nudos. Correlación entre fuentes ~0,9 por tramo.
- `viewer/index.html`: visor estático (mapa por velocidad, slider horario, vista 3D, tabla de movimientos, diagrama espacio-tiempo).
- Estado: Vespucio Norte x Ruta 5 listo; Kennedy x Manquehue pendiente de descarga.

Estructura sugerida:
```
evidence/
  viewer/            visor de evidencia
  data/<nudo>/       velocidades por tramo y franja (CSV, < 10 MB por archivo)
  scripts/           descarga y procesamiento
  HALLAZGOS.md       cifras clave con fuente (ej. Ruta 5 -> Vespucio oriente: 2,2 -> 6,5 min a las 8:00)
```
Uso para calibrar: comparar velocidad por tramo y franja del CTM (`resultados/<nudo>/series_actual.csv`, velocidad = flujo/densidad) contra `data/<nudo>/`. Ver tarea O2 en `TAREAS.md`.
No subir credenciales de API (usar `.env`, ya ignorado).
