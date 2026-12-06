# Contratos de "Explorar Santiago"

El usuario marca un círculo (centro, radio) en cualquier punto de Gran Santiago; el backend arma la red
principal desde OSM, genera la config CTM, corre actual vs propuesta (24 h) con la prueba de no traslado y
redacta costos, permisos e incentivos. No reemplaza los nudos calibrados (Kennedy, Vespucio).
Plan completo: https://claude.ai/artifact/2LTYG4So2iqEDCUFVgFFmn

## Flujo y dueños

```
visor (Explorar.jsx)  --POST /api/analizar-->  api/main.py
  gemelo/red_osm.py      red(lon, lat, radio_m)            -> Red            (Oscar,    oscar/red-santiago)
  gemelo/autoconfig.py   generar(red, catalogo)            -> Autoconfig     (Benjamín, benjamin/autoconfig)
  gemelo/dia.py          expandir / correr / resumen       (existente, sin cambios)
  gemelo/export_web.py   export(..., cfg=c24, runs=...)    (existente, sin cambios)
  gemelo/analista.py     analizar(red, resumen, catalogo)  -> Ficha          (Matii,    matii/api-explorar)
```

Reglas: `gemelo/engine.py` y `gemelo/scenario.py` no se modifican. Todo dato que no venga de OSM, del
catálogo o de la simulación se marca SUPUESTO y va en `supuestos`. Ninguna cifra la genera la IA.

## 1. Red (`gemelo/red_osm.py: red(lon, lat, radio_m) -> dict`)

```json
{
  "centro": [-70.5714, -33.3978],
  "radio_m": 400,
  "tipo_nudo": "cruce_semaforizado",
  "nodo_central": "T1",
  "enlaces": [
    {"id": "E1_in", "brazo": "E1", "sentido": "entra", "nombre": "Av. Apoquindo", "clase": "primary",
     "largo_m": 380, "pistas": 3, "vel_kmh": 50, "principal": true,
     "coords": [[-70.575, -33.399], [-70.5714, -33.3978]], "osm_ways": [123, 456],
     "fuente": {"pistas": "osm|clase", "vel_kmh": "osm|clase"}}
  ],
  "nodos": [
    {"id": "T1", "tipo": "semaforo", "coord": [-70.5714, -33.3978], "entra": ["E1_in"], "sale": ["E1_out"]}
  ],
  "contexto": {
    "comunas": ["Las Condes"],
    "colegios": [{"nombre": "Colegio X", "coord": [-70.57, -33.39], "dist_m": 120}],
    "autopista_concesionada": null,
    "porticos": []
  },
  "supuestos": ["pistas por clase de vía en E2"]
}
```

- `tipo_nudo`: `cruce_semaforizado` (nodo a nivel con semáforo y 3 o 4 brazos, el más cercano al centro)
  o `no_soportado` (enlaces a desnivel, rotondas, sin semáforo). Con `no_soportado` igual se devuelven
  `enlaces` y `contexto` para dibujar la red.
- `enlaces`: un enlace de entrada y uno de salida por brazo, recortados al círculo; `coords` desde el
  borde hacia el nodo (entrada) o desde el nodo hacia el borde (salida), [lon, lat].
- `principal`: true para los brazos de la vía de mayor clase; el resto son calles vecinas (aledañas)
  para la prueba de no traslado.
- Clases admitidas: motorway, trunk, primary, secondary y sus `_link`.

## 2. Autoconfig (`gemelo/autoconfig.py: generar(red, catalogo) -> dict`)

```json
{"cfg": {"...": "mismo esquema que configs/kennedy_manquehue.yaml, más geo"},
 "spec_dia": {"factores_horarios": {}, "periodos": {}},
 "supuestos": ["..."]}
```

- `cfg` debe correr con `gemelo.scenario.run` y con `gemelo.dia.expandir(cfg, spec_dia)`.
- `cfg["geo"] = {"centro": red.centro, "rot_deg": 0, "trazados": {enlace_id: coords}}`: así
  `export_web.export` dibuja sin `geo_nudos.yaml` ni `configs/trazados/`.
- Enlaces de brazos no principales con `aledana: true`.
- Escenarios: `actual` y al menos una `propuesta` armada con medidas del catálogo cuya condición se cumpla.
- `cfg["medidas"]` se copia del catálogo (descripción, capex_uf, permisos) para las medidas usadas.

## 3. Catálogo (`configs/catalogo_medidas.yaml`)

Por medida: `descripcion`, `condicion` (claves de `contexto`/`tipo_nudo`), parámetros CTM, `capex_uf`
(con `fuente`, o null), `opex_uf_anual`, `permisos` (entidad y trámite), `incentivos`, `plazo_meses`.
Lo valida Oscar. Cifras solo con fuente; si no hay, null.

## 4. Respuesta `POST /api/analizar`

Entrada: `{"lon": -70.5714, "lat": -33.3978, "radio_m": 400}`; radio 150 a 800 m; centro dentro de
Gran Santiago (lon -70.85 a -70.45, lat -33.65 a -33.30).

```json
{
  "id": "e3b0c442",
  "estado": "ok",
  "exploratorio": true,
  "red": {"...": "contrato 1"},
  "visor": {"...": "mismo formato que visor/public/data/<nudo>_dia.json"},
  "resumen": {"actual": {"demora_total_vehh": 0, "fila_max_m": 0, "completados": 0, "pendientes": 0},
              "propuesta": {"demora_total_vehh": 0, "no_traslada": true}},
  "ficha": {"medidas": [{"id": "semaforo_adaptativo", "capex_uf": null, "fuente": null}],
            "costos": {"capex_uf_total": 0, "nota": "..."},
            "permisos": [{"entidad": "UOCT / SEREMITT RM", "tramite": "..."}],
            "incentivos": ["..."], "riesgos": ["..."], "texto": "...",
            "generado_por": "gemini|groq|plantilla"},
  "supuestos": ["demanda por clase de vía", "perfil 24 h genérico"],
  "duracion_s": 12.3
}
```

- `estado`: `ok`, `no_soportado` (devuelve `red` y `ficha` de contexto, sin `visor`) o `error` (con `detalle`).
- Caché por hash de (lon, lat redondeados a ~50 m, radio_m).
- `GET /api/salud` -> `{"ok": true}`. El mismo servicio sirve `visor/dist` en `/`.

## Despliegue

Vercel Hobby, gratis y sin tarjeta ([límites](https://vercel.com/docs/functions/limitations)): un solo proyecto
con el visor estático (`visor/dist`) y la API como función Python (FastAPI en `servidor/index.py`).
Límites que el código debe respetar: 2 GB de RAM y 1 vCPU, 300 s por request, paquete Python de hasta 500 MB,
respuesta de hasta 4,5 MB (el JSON 24 h de Kennedy pesa ~0,5 MB), disco solo escribible en `/tmp`
(la caché vive ahí y se pierde entre instancias). Uso no comercial en Hobby.
Respaldo en la mesa: `uvicorn servidor.index:app` en el PC de Matii. GitHub Pages sigue como respaldo estático.
Claves: `GEMINI_API_KEY`, `GROQ_API_KEY` como variables del proyecto, nunca en el repo.

## Ampliaciones (2026-12-06)
- Entrada: `profundo: bool` (opcional). Más variantes del adaptativo y ciclos 50–120 s; si no hay cruce en el círculo, busca el más cercano (radio + 300 m). 1 a 3 min.
- `estado: "calibrado"` + `nudo`: el círculo incluye Kennedy x Manquehue o Vespucio x Ruta 5; el visor abre ese nudo.
- `no_soportado` trae `detalle` en lenguaje simple (qué pasa y qué hacer). Los nudos de calzadas separadas se simplifican a 3–4 brazos (`avisos`).
- `resumen.evidencia`: `{estado: ok|sin_token|error|sin_dato, fuente, accesos:[{enlace, nombre, v_libre_kmh, v_punta_kmh, demora_s_veh, antes_vehh, despues_vehh, x, estado}]}` (Mapbox, `MAPBOX_TOKEN`).
- `resumen.recomendacion`, `resumen.ajuste`, `variacion_pct` por escenario; `ficha.datos = {usados:[{dato, fuente}], faltan:[{dato, por_que, pedir_a}]}`.
- `resumen.seleccion = {calles:[{calle, rol, por_que}], fuera:[{calle, por_que}], entorno, criterios:[...]}`: qué calles del círculo se simulan y por qué (`docs/MODELO_GENERAL.md`). `red.calles_circulo`: vías OSM del círculo.
