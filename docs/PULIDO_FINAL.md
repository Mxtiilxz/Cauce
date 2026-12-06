# Pulido final CeroTaco (para el agente de Benjamín u Oscar)

Producción: https://certaco.vercel.app. Leer `CLAUDE.md` antes. No tocar `servidor/index.py`, `vercel.json` ni `pyproject.toml` salvo que el prompt lo diga. Cada tarea en su rama y PR con "Chequeo Vercel" en verde.

## 0. Ya hecho en este PR (`matii/explorar-imantar`)
- Explorar con "imán": si el círculo no tiene un cruce simulable, la API prueba los semáforos OSM cercanos (hasta 600 m fuera del círculo, máx. 25 pruebas, ~25 ms por clic) y simula el más cercano, con aviso "se simuló X y Y, a N m del centro marcado". Sin precargar datos ni caché.
- Medido en vivo (sin caché, `usar_cache=False`):
  - 300 clics al azar en Santiago urbano: cruce simulable 20 % antes, 88 % después.
  - 24 cruces conocidos marcados a mano: 9 ok antes, 23 ok después (15-50 s cada uno).
- Causa raíz del 80 % de "no se puede": el extracto OSM (`data/osm`, `scripts/descargar_santiago.py`) solo trae motorway/trunk/primary/secondary. Un semáforo en avenida con calle terciaria no cuenta como cruce. 1.251 de 1.474 fallas en semáforos son "sin cruce a nivel entre vías principales".

## 1. Cruces demo que funcionan (verificados en vivo, radio 300 m, estado ok)
Usar estos en el pitch; centrar el círculo en la coordenada exacta.

| Cruce | lon | lat | Por qué sirve en el pitch |
|---|---|---|---|
| Apoquindo x Las Condes | -70.561386 | -33.407324 | eje oriente, colegios |
| Bilbao x Tobalaba | -70.584755 | -33.431805 | límite 3 comunas |
| Colón x Manquehue Sur | -70.564825 | -33.416616 | mismo eje que el caso Kennedy |
| Irarrázaval x Manuel Montt | -70.612425 | -33.453314 | Ñuñoa, buses |
| Matta x Vicuña Mackenna | -70.629841 | -33.455492 | centro |
| Departamental x Vicuña Mackenna | -70.613816 | -33.508171 | sur, alta demanda |
| Vespucio x Macul | -70.590132 | -33.507672 | concesión Vespucio |
| Santa María x Independencia | -70.657257 | -33.415602 | norte |
| Vespucio x Recoleta | -70.640747 | -33.383364 | concesión Vespucio Norte |
| Vespucio x Pajaritos | -70.749566 | -33.486857 | poniente, Maipú (calzadas simplificadas) |
| Alameda x Santa Rosa | -70.646147 | -33.442823 | Alameda |
| Vespucio x Kennedy (lateral) | -70.586286 | -33.403640 | concesión, cerca del caso principal |

Ojo: los 12 recomiendan "reprogramación". Un jurado puede notar que la recomendación siempre es la misma (ver tarea P3).

## 2. Crítica como cliente objetivo (municipio, UOCT, concesionaria)
Alternativas reales con las que nos van a comparar:
- Estudio de consultora (EISTU / modelación con SATURN, Vissim o Aimsun): semanas a meses, con conteos reales; es lo que el SEIA y la UOCT aceptan. Costo n/d (no inventar cifra).
- Aimsun / PTV Vissim: software comercial con licencia, requiere modelador experto y calibración manual; muy superior en micro, pero no da "respuesta en 30 s para cualquier cruce".
- Waze for Cities: programa gratuito de intercambio de datos (incidentes, cierres); da observación, no simula medidas ni prueba traslado.

Qué convence:
- La pregunta "¿traslada el taco?" respondida con una prueba explícita (panel no traslado). Ninguna alternativa la trae como entregable de serie.
- Tiempo a la respuesta: círculo en el mapa y estudio en menos de 1 min, con costos/permisos/concesión.
- Honestidad: la ficha lista datos faltantes (tiempos UOCT, conteos) y a quién pedirlos.

Qué no convence (y frena una compra):
- Sin conteos reales: el cliente va a preguntar "¿calibrado contra qué?". Mostrar la correlación de velocidades Mapbox/TomTom (Oscar) en pantalla, no solo en docs.
- La recomendación es casi siempre la misma; parece plantilla.
- No hay nada que se lleve a una reunión: no exporta el estudio (PDF) ni guarda proyectos.
- Animación entrecortada en micro y 3D: se lee como prototipo.
- Mensajes de "no se puede" (ya mitigado con el imán).

## 3. Fluidez: diagnóstico y medidas
Diagnóstico (lectura de `visor/src/App.jsx`, `fcd.js`):
1. El reloj (`setTSec`, 12-24 por segundo) re-renderiza todo `App` (939 líneas). Cada cuadro recalcula `autos` (búsqueda binaria en todas las trayectorias SUMO + hasta 3.000 autos CTM + `ajustarACalles`) y reconstruye todas las capas.
2. Autos en 3D (zoom ≥ 16): `SolidPolygonLayer` extruida con polígonos nuevos por cuadro y `pickable: true` (picking en cada movimiento del mouse).
3. FCD SUMO: 185 MB en `public/data/fcd_dia` (teselas por hora de 0,5-1,2 MB). Al cambiar de hora se descarga y decodifica en el hilo principal: tirón visible.
4. En Vercel todo `/data` lo sirve la función Python (StaticFiles + gzip al vuelo), no el CDN. Probable latencia y sin caché de borde. Verificar con `curl -sI https://certaco.vercel.app/data/kennedy_manquehue_dia.json` (buscar `x-vercel-cache` y `cache-control`).

Medidas por impacto/riesgo (en orden):
- M1 Animar fuera de React: guardar `tSec` en un `useRef`, mover la animación de autos a `TripsLayer` (deck.gl, `currentTime`) o actualizar solo la capa de autos; el panel lateral se actualiza a 4 Hz.
- M2 Autos 3D: `pickable: false`, `ScatterplotLayer`/`IconLayer` hasta zoom 17, extruido solo en "ver micro".
- M3 Bajar autos CTM: `max: 3000` -> 1200 y muestreo según zoom.
- M4 Decodificar teselas FCD en un Web Worker y precargar la hora siguiente cuando falten 10 min de reloj (hoy se pide al entrar a la hora).
- M5 CDN: servir `/data` y `/assets` como estáticos de Vercel (headers `Cache-Control: public, max-age=31536000, immutable` para assets). Toca `vercel.json`: hacerlo después de la entrega o con Matii presente.
- M6 Reducir FCD: quitar escenarios no usados en la demo (Vespucio `operacional`, `operacional_incentivo`) del deploy y bajar resolución temporal (1 s -> 2 s).

## 4. SaaS y no página web
Viable hoy (menos de 1 h cada uno):
- Landing corta al entrar: "Prueba cualquier cruce de Santiago en 30 s", tres pasos y botón "Explorar". Casos Kennedy y Vespucio como "estudios de ejemplo".
- Exportar estudio: botón "Descargar estudio (PDF)" con `window.print()` y una hoja `@media print` (ficha, tabla actual vs propuesta, no traslado, datos faltantes). Es el entregable que el municipio lleva a la reunión.
- "Mis estudios": guardar en `localStorage` los círculos analizados (nombre, fecha, resultado) y reabrirlos. Se presenta como cuenta local; login real es roadmap.
- Planes (solo en la landing, sin cobro): Gratis (exploratorio OSM), Municipal (calibrado con conteos y tiempos UOCT), Concesionaria (integración de pórticos y tarifas). Precios n/d.
- Estado del servicio: pie con versión y `/api/salud` (IA, red OSM).

No viable hoy: login real, multiusuario, cobro, API pública con claves.

## 5. Prompts listos (orden de prioridad)

P1 (Oscar o Benjamín, 30 min, alto impacto en Funcionalidad)
```
En CeroTaco (rama <nombre>/presets-explorar), reemplaza visor/public/data/explorar/index.json por presets que apunten a los 12 cruces de docs/PULIDO_FINAL.md sección 1 (radio 300). Genera sus JSON con scripts/precalcular_explorar.py si existe, o con servidor.pipeline.analizar(lon, lat, 300, usar_cache=False) guardando el resultado como <id>.json (id = pipeline.clave). Muestra los presets siempre como chips "Cruces de ejemplo" en Explorar.jsx, no solo tras error. Corre python -m gemelo.todo, cd visor && npm run build, VERCEL=1 python scripts/check_vercel.py. PR breve en español.
```

P2 (Benjamín, 45 min, fluidez)
```
En CeroTaco (rama benjamin/fluidez-visor), aplica las medidas M2 y M3 de docs/PULIDO_FINAL.md en visor/src/App.jsx: autos sin pickable, extruidos solo con zoom >= 17, autosCtm con max 1200; y en el loop de animación actualiza el reloj del panel a 4 Hz usando un ref (los autos siguen a 24 cuadros/s). No cambies datos ni servidor. Mide antes/después con Chrome Performance (FPS en Kennedy, ver micro, 30x) y anótalo en el PR. npm run build y check_vercel en verde.
```

P3 (Oscar, 40 min, credibilidad)
```
En CeroTaco (rama oscar/recomendacion-variada), revisa servidor/pipeline.py (_resumen, _ajustar_propuesta, _reprogramar): en 12 cruces distintos la recomendación siempre es "reprogramacion". Verifica si es por el criterio de elección o por la demanda de Webster sin MAPBOX_TOKEN. Si el criterio es correcto, explica en la ficha por qué (ej. ciclo actual supuesto). No inventes datos. Prueba con los cruces de docs/PULIDO_FINAL.md sección 1 y check_vercel en verde.
```

P4 (Benjamín u Oscar, 40 min, SaaS)
```
En CeroTaco (rama <nombre>/estudio-pdf), agrega en Explorar.jsx y en la vista de nudo un botón "Descargar estudio (PDF)" que llame window.print(), y en styles.css un @media print que oculte mapa y controles y muestre: ficha, tabla actual vs propuesta, no traslado, datos faltantes, supuestos y fecha. Agrega "Mis estudios" en localStorage (últimos 10 círculos con nombre y resultado). npm run build y check_vercel en verde.
```

P5 (después de la entrega, alto impacto en cobertura)
```
En CeroTaco, amplía scripts/descargar_santiago.py a highway=tertiary (y _link), regenera data/osm, y ajusta RANGO/PISTAS_CLASE/VEL_CLASE en gemelo/red_osm.py y las clases aceptadas en gemelo/autoconfig.py. Mide la tasa de cruces simulables con 300 clics al azar (semilla 1, lon -70.72..-70.55, lat -33.53..-33.38) antes/después; hoy 88 % con imán. Cuidar que data/osm siga < 10 MB por archivo.
```
