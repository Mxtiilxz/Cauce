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

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from servidor import pipeline

app = FastAPI(title="CeroTaco API", version="0.1.0")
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
def salud():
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
    return {"ok": True, "red_osm": red, "autoconfig": auto,
            "ia": [n for n, k in (("gemini", "GEMINI_API_KEY"), ("groq", "GROQ_API_KEY")) if os.environ.get(k)]}


@app.post("/api/analizar")
def analizar(c: Circulo):
    try:
        return pipeline.analizar(c.lon, c.lat, c.radio_m, profundo=c.profundo)
    except pipeline.EntradaInvalida as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:  # el visor muestra el error y ofrece los precalculados
        return {"estado": "error", "detalle": f"{type(e).__name__}: {e}"}


# Visor estático en la raíz del mismo dominio. Va al final: /api/* tiene prioridad.
if os.environ.get("VERCEL"):
    # En Vercel el build copia visor/dist a public/ y la plataforma lo sirve desde la CDN (/assets/..., /data/...).
    # No montar public/ con app.mount (docs Vercel FastAPI): con el middleware CORS los mounts quedan en la función,
    # el bundle JS daba 404 y el visor quedaba en negro; además la función no responde archivos > 4,5 MB (FCD SUMO).
    # La raíz "/" no es un archivo y llega a la función: redirige al index.html de la CDN, con la misma consulta.
    @app.get("/", include_in_schema=False)
    def raiz(request: Request):
        q = request.url.query
        return RedirectResponse("/index.html" + (f"?{q}" if q else ""), status_code=307)
else:
    for _d in (os.path.join(RAIZ, "visor", "dist"), os.path.join(RAIZ, "public")):
        if os.path.isfile(os.path.join(_d, "index.html")):
            app.mount("/", StaticFiles(directory=_d, html=True), name="visor")
            break
