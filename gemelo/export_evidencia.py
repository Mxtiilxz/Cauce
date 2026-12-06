"""Exporta la evidencia real (velocidades Mapbox/TomTom de Oscar, evidence/data/caseN.json) al visor.

Salida: visor/public/data/evidencia_<nudo>.json con
  - tramos OSM reales (incluye lazos y ramales de la mariposa) y su razón v/v_libre
    por franja de 15 min (promedio lun-vie, semana 5-11 oct 2026, fuente Mapbox; TomTom si Mapbox no cubre),
  - razón observada por enlace del CTM (mapeo de evidence/scripts/calibrar_ctm.py), para comparar gemelo vs real.
"""
from __future__ import annotations
import importlib.util, json, os
import numpy as np

CASOS = {"kennedy_manquehue": "case2", "vespucio_norte_ruta5": "case1"}
DIAS_HABILES = range(5)
FRANJAS_DIA = 96


def _mapeo(raiz):
    """MAPEO enlace CTM -> tramos OSM, definido por Oscar en calibrar_ctm.py (solo Kennedy)."""
    p = os.path.join(raiz, "evidence", "scripts", "calibrar_ctm.py")
    if not os.path.exists(p):
        return {}
    try:
        spec = importlib.util.spec_from_file_location("calibrar_ctm", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return getattr(m, "MAPEO", {})
    except Exception as e:  # la evidencia es opcional: el visor funciona sin ella
        print(f"evidencia: no pude leer MAPEO ({e})")
        return {}


def _perfil(src):
    """Velocidad media lun-vie por franja del día (96) y velocidad libre."""
    kmh = np.array([v if v is not None else np.nan for v in src["kmh"]], dtype=float)
    dias = [kmh[d * FRANJAS_DIA:(d + 1) * FRANJAS_DIA] for d in DIAS_HABILES if (d + 1) * FRANJAS_DIA <= len(kmh)]
    return np.nanmean(np.vstack(dias), axis=0), float(src["ff"])


def export(key, out_dir, raiz="."):
    caso = CASOS.get(key)
    fn = os.path.join(raiz, "evidence", "data", f"{caso}.json") if caso else None
    if not fn or not os.path.exists(fn):
        return None
    d = json.load(open(fn, encoding="utf-8"))
    tramos, perfiles = [], {}
    for f in d["features"]:
        p = f["properties"]
        src, fuente = (d["mb"].get(p["id"]), "mapbox") if p["id"] in d["mb"] else (d["tt"].get(p["id"]), "tomtom")
        r = None
        if src:
            v, ff = _perfil(src)
            perfiles[p["id"]] = (v, ff, p["length_m"])
            r = [None if np.isnan(x) else round(float(x / ff), 3) for x in v]
        tramos.append({"id": p["id"], "nombre": p.get("name") or ("Ramal" if "link" in p["highway"] else p["highway"]),
                       "tipo": p["highway"], "pistas": p.get("lanes") or "", "largo_m": p["length_m"],
                       "path": [[round(x, 6), round(y, 6)] for x, y in f["geometry"]["coordinates"]],
                       "fuente": fuente if src else None, "ff_kmh": src["ff"] if src else None, "r": r})
    enlaces = {}
    if key == "kennedy_manquehue":
        for lid, segs in _mapeo(raiz).items():
            segs = [s for s in segs if s in perfiles]
            if not segs:
                continue
            tot = sum(perfiles[s][2] for s in segs)
            vlib = tot / sum(perfiles[s][2] / perfiles[s][1] for s in segs)
            v = tot / sum(perfiles[s][2] / perfiles[s][0] for s in segs)  # media armónica por largo
            enlaces[lid] = {"tramos": segs, "r": [None if np.isnan(x) else round(float(x / vlib), 3) for x in v]}
    data = {"caso": caso, "fuente": "Mapbox driving-traffic (TomTom donde Mapbox no cubre)",
            "periodo": "promedio lun-vie, semana 5-11 oct 2026", "franja_min": 15,
            "tramos": tramos, "enlaces": enlaces}
    out = os.path.join(out_dir, f"evidencia_{key}.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{out}  ({os.path.getsize(out)/1024:.0f} KB, {len(tramos)} tramos reales, {len(enlaces)} enlaces CTM con dato)")
    return out
