"""Precalcula círculos de "Explorar Santiago" para el respaldo sin API (GitHub Pages o sin red).

Uso: python scripts/precalcular_explorar.py   ->  visor/public/data/explorar/<id>.json + index.json
Edita CIRCULOS con cruces semaforizados a nivel (necesita gemelo/red_osm.py y gemelo/autoconfig.py).
"""
import json, os, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from servidor import pipeline  # noqa: E402

# Cruces de la demo: red_osm los detecta como cruce_semaforizado (verificado 2026-12-06).
CIRCULOS = [
    {"nombre": "Apoquindo x Manquehue Sur", "lon": -70.5675, "lat": -33.4086, "radio_m": 300},
    {"nombre": "Providencia x Pedro de Valdivia", "lon": -70.6116, "lat": -33.4253, "radio_m": 300},
    {"nombre": "Irarrázaval x Pedro de Valdivia", "lon": -70.6058, "lat": -33.4545, "radio_m": 300},
    {"nombre": "Grecia x José Pedro Alessandri", "lon": -70.5990, "lat": -33.4650, "radio_m": 300},
    {"nombre": "Av. Matta x Santa Rosa", "lon": -70.6430, "lat": -33.4580, "radio_m": 300},
]
OUT = os.path.join(RAIZ, "visor", "public", "data", "explorar")


def main():
    os.makedirs(OUT, exist_ok=True)
    idx = []
    for c in CIRCULOS:
        r = pipeline.analizar(c["lon"], c["lat"], c["radio_m"], usar_cache=False)
        print(f"{c['nombre']}: {r['estado']} ({r.get('duracion_s')} s)")
        if r["estado"] not in ("ok", "no_soportado"):
            continue
        fn = f"{r['id']}.json"
        with open(os.path.join(OUT, fn), "w", encoding="utf-8") as fh:
            json.dump(r, fh, ensure_ascii=False, separators=(",", ":"))
        idx.append({"id": r["id"], **c, "archivo": fn, "estado": r["estado"]})
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
