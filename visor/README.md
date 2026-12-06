# CeroTaco · visor web del gemelo digital

React + deck.gl + MapLibre. Lee resultados precalculados del CTM (`public/data/*.json`).
Vista lejana 2D con corredores coloreados por densidad por celda; al acercar (zoom ≥ 15,2) inclina a 3D con edificios. Selector de nudo y escenario, línea de tiempo 06:30–10:30, KPIs con Δ vs actual y prueba de no desplazamiento.

## Uso
```bash
# 1. exportar resultados del CTM (desde la raíz del repo)
python -m gemelo.export_web configs/vespucio_norte_ruta5.yaml configs/kennedy_manquehue.yaml --out visor/public/data
# 2. visor
cd visor && npm install && npm run dev        # desarrollo
npm run build                                 # sitio estático en dist/ (GitHub Pages: .github/workflows/pages.yml)
# Docker (desde la raíz del repo)
docker build -f visor/Dockerfile -t gemelo-visor . && docker run -p 8080:80 gemelo-visor
```
`dist/` ya está construido: servir con `npx serve dist` o `python -m http.server -d dist`. No abrir index.html con doble clic (fetch requiere servidor).
Nudo principal (predeterminado): Kennedy x Manquehue Norte. Vespucio Norte x Ruta 5 queda como referencia (`?nudo=vespucio_norte_ruta5`).

## Datos (`public/data/<nudo>.json`)
- `enlaces[].celdas`: polilínea de cada celda CTM; `escenarios.<id>.dens[enlace][t][celda]` en veh/km/pista cada 60 s.
- Color: fluido < 0,7·kc ≤ denso < kc ≤ congestionado < kc+35 %(kj−kc) ≤ detenido. kc = capacidad/vel. libre.
- `cola_origen`: vehículos esperando entrar (columna roja, altura 1,5 m/veh).
- KPIs desde `resultados/<nudo>/comparacion.csv` y `prueba_desplazamiento_*.csv`.

## Mapa base (clave Carto)
Desde agosto 2026 Carto exige una API key gratuita (https://carto.com/basemaps/apikey); sin ella las teselas salen con la marca de agua "API KEY REQUIRED".
- Local: copiar `.env.example` a `CeroTaco/.env` y completar `VITE_CARTO_KEY=`. `npm run dev`/`build` la leen de ahí (Vite usa `envDir: '..'`).
- GitHub Pages: secret de Actions `CARTO_KEY` (Settings > Secrets and variables > Actions).
- Docker: `docker build --build-arg VITE_CARTO_KEY=...`.
- La clave queda visible en el sitio publicado: restringirla al dominio en dashboard.basemaps.carto.com.
- Visor de evidencia suelto: `cd evidence && python3 scripts/build_viewer.py` genera `viewer/index_local.html` con la clave (ignorado en git); `viewer/index.html` se versiona sin clave.

## Evidencia real (M3)
El panel tiene el enlace **Evidencia real**, que abre el visor de velocidades medidas (Mapbox/TomTom, semana 5–11 oct 2026) en el caso del nudo seleccionado (`evidencia/index.html?caso=case2|case1`), con un botón "← Volver al gemelo".
- Fuente única: `evidence/viewer/index.html` (Oscar; regenerar con `cd evidence && python3 scripts/build_viewer.py`).
- `npm run dev` y `npm run build` lo copian a `public/evidencia/` (`scripts/copiar_evidencia.mjs`, copia ignorada en git) y queda dentro de `dist/`. El Dockerfile lo copia directo.

## Trayectorias SUMO
`sumo/correr.py` deja `public/data/fcd_<nudo>_<escenario>.json` (`[{"id","tipo":"auto|peaton","path":[[lon,lat],...],"timestamps":[s desde 06:30]}]`).
`export_web` (o `python -m gemelo.todo`) lo reduce a `.min.json` (punto cada 8 s o en giros, 5 decimales: 30 MB -> 8,5 MB, 1,2 MB gzip), borra la copia pesada y lo registra en `"fcd"` del nudo. Se ve con el botón "ver micro" (zoom 3D, 10x) dentro de la ventana simulada.

## Supuestos
- Geometría: trazado real OSM por enlace en `configs/trazados/<nudo>.json` (`python -m gemelo.trazados_osm`, desde `evidence/raw/osm/`). Si falta el archivo, se usa el esquema `enlace_xy` girado a mano (`configs/geo_nudos.yaml`).
- Mapa base Carto Dark Matter (requiere internet; sin conexión cae a fondo liso). Edificios 3D desde las teselas del mapa base.
- Cifras del CTM no calibradas (ver `../SUPUESTOS.md`).
