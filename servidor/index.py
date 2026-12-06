"""API de CeroTaco (Explorar Santiago). En Vercel corre como función Python; en local:
    uvicorn servidor.index:app --reload --port 8000
Contrato: api/CONTRATO.md.
"""
from __future__ import annotations
import os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

# .env local (no versionado): claves de IA para correr en el PC; en Vercel van como variables del proyecto
_env = os.path.join(RAIZ, ".env")
if os.path.exists(_env):
    for _l in open(_env, encoding="utf-8"):
        if "=" in _l and not _l.lstrip().startswith("#"):
            _k, _v = _l.strip().split("=", 1)
            if _v:
                os.environ.setdefault(_k, _v)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field

from servidor import pipeline

app = FastAPI(title="CeroTaco API", version="0.1.0")
# gzip: los FCD de SUMO pesan 5-6 MB y la función de Vercel no responde más de 4,5 MB; comprimidos ~0,8 MB.
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:4173", "https://mxtiilxz.github.io"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["GET", "POST"], allow_headers=["*"],
)


class Circulo(BaseModel):
    lon: float = Field(..., examples=[-70.5675])
    lat: float = Field(..., examples=[-33.4086])
    radio_m: float = Field(400, ge=pipeline.RADIO[0], le=pipeline.RADIO[1])
    profundo: bool = False


@app.get("/api/salud")
def salud(mapbox: int = 0):
    try:
        from gemelo import red_osm  # noqa: F401
        red = True
    except ImportError:
        red = False
    try:
        from gemelo import autoconfig  # noqa: F401
        auto = True
    except ImportError:
        auto = False
    from gemelo.evidencia_cruce import diagnostico
    # /api/salud?mapbox=1 hace una consulta mínima a Mapbox para ver si el token responde (200) o no (401)
    return {"ok": True, "red_osm": red, "autoconfig": auto,
            "ia": [n for n, k in (("gemini", "GEMINI_API_KEY"), ("groq", "GROQ_API_KEY")) if os.environ.get(k)],
            "mapbox": diagnostico(probar=bool(mapbox))}


@app.post("/api/analizar")
def analizar(c: Circulo):
    try:
        return pipeline.analizar(c.lon, c.lat, c.radio_m, profundo=c.profundo)
    except pipeline.EntradaInvalida as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:  # el visor muestra el error y ofrece los precalculados
        return {"estado": "error", "detalle": f"{type(e).__name__}: {e}"}


# Visor estático en la raíz del mismo dominio: public/ (copia del build en Vercel) o visor/dist (local).
# Es el montaje que funcionó en producción (PR 32). Va al final: /api/* tiene prioridad.
for _d in (os.path.join(RAIZ, "public"), os.path.join(RAIZ, "visor", "dist")):
    if os.path.isfile(os.path.join(_d, "index.html")):
        app.mount("/", StaticFiles(directory=_d, html=True), name="visor")
        break
