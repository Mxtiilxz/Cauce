# API Explorar Santiago

Contratos: `CONTRATO.md`. Flujo en `pipeline.py`; servidor FastAPI en `index.py`.

```bash
pip install -r requirements.txt uvicorn
uvicorn servidor.index:app --reload --port 8000        # http://localhost:8000/docs
curl -X POST localhost:8000/api/analizar -H 'Content-Type: application/json' \
     -d '{"lon": -70.5675, "lat": -33.4086, "radio_m": 300}'
```

Sin `gemelo/red_osm.py` (E1) o `gemelo/autoconfig.py` (E2) responde `estado: "demo"` con la red de
ejemplo (`tests/datos/red_ejemplo.json`) y el día de Kennedy precalculado. Sin claves de IA, la ficha usa
la plantilla (`generado_por: "plantilla"`).

## Vercel (Hobby, gratis)
1. Importar el repo en vercel.com. Vercel detecta FastAPI (`pyproject.toml` apunta a `servidor.index:app`);
   `vercel.json` compila el visor en `visor/dist`; `servidor/index.py` lo sirve con `app.frontend("/", directory="visor/dist")` y Vercel lo sube a la CDN (`[tool.vercel.fastapi.static]` en `pyproject.toml`). El código Python va en `servidor/`, no en `api/`: Vercel trata `api/` como funciones sueltas y la app no recibía `/api/*`.
2. Settings > Environment Variables: `GEMINI_API_KEY`, `GROQ_API_KEY` (opcional `VITE_CARTO_KEY`).
3. Deploy. Probar `https://<proyecto>.vercel.app/api/salud`.
