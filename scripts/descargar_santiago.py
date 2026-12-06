"""Descarga la red vial principal de Gran Santiago desde OSM (Overpass) y la parte en teselas (E1).

Qué baja (bbox lon -70.85 a -70.45, lat -33.65 a -33.30):
  - ways highway = motorway | trunk | primary | secondary y sus _link (geometría + ids de nodo),
  - nodos highway=traffic_signals, peajes (barrier=toll_booth y highway=toll_gantry, pórticos TAG),
  - colegios amenity=school (nodos, y ways/relaciones con su centroide),
  - comunas: límites boundary=administrative admin_level=8 (simplificados, para ubicar el círculo).
Si Overpass falla con el bbox completo, lo divide en 4 (recursivo, hasta 2 niveles).

Salida (formato compacto, gzip):
  data/osm/<i>_<j>.json.gz  teselas de 0,02° (~2 km); cada una con todo lo que la toca
  data/osm/comunas.json.gz  polígonos simplificados de las comunas
  data/osm/indice.json      bbox, tamaño de tesela, fecha y conteos
Uso (desde la raíz del repo):  python scripts/descargar_santiago.py [--crudo ruta.json] [--out data/osm]
  --crudo reutiliza una respuesta de Overpass ya descargada (no consulta la red).
Datos © OpenStreetMap contributors, licencia ODbL.
"""
from __future__ import annotations
import argparse, datetime, gzip, json, math, os, sys, time, urllib.parse, urllib.request

BBOX = (-70.85, -33.65, -70.45, -33.30)        # lon_min, lat_min, lon_max, lat_max
TESELA = 0.02
CLASES = "motorway|trunk|primary|secondary"
URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
UA = "CeroTaco-hackathon/1.0 (gemelo digital, uso no comercial)"
ETIQUETAS = ("highway", "name", "ref", "oneway", "lanes", "lanes:forward", "lanes:backward",
             "maxspeed", "maxspeed:forward", "maxspeed:backward", "junction", "bridge", "tunnel", "layer",
             "toll", "operator")


def consulta(b):
    s, w, n, e = b[1], b[0], b[3], b[2]
    bb = f"{s},{w},{n},{e}"
    return f"""[out:json][timeout:300][maxsize:1073741824];
way["highway"~"^({CLASES})(_link)?$"]({bb});
out body geom qt;
(node["highway"="traffic_signals"]({bb});
 node["barrier"="toll_booth"]({bb});
 node["highway"="toll_gantry"]({bb});
 node["amenity"="school"]({bb}););
out body qt;
(way["amenity"="school"]({bb}); relation["amenity"="school"]({bb}););
out tags center qt;
"""


def consulta_comunas(b):
    s, w, n, e = b[1], b[0], b[3], b[2]
    return f"""[out:json][timeout:300];
relation["boundary"="administrative"]["admin_level"="8"]({s},{w},{n},{e});
out body geom qt;
"""


def overpass(q, intentos=2):
    data = urllib.parse.urlencode({"data": q}).encode()
    err = None
    for url in URLS:
        for k in range(intentos):
            try:
                req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=330) as r:
                    return json.load(r)
            except Exception as ex:   # 429/504/timeout: reintenta y luego cambia de servidor
                err = ex
                print(f"  overpass {url} intento {k + 1}: {ex}", file=sys.stderr)
                time.sleep(10 * (k + 1))
    raise RuntimeError(err)


def descargar(b, nivel=0):
    """Elementos del bbox; si falla, lo divide en 4 (hasta 2 niveles)."""
    try:
        print(f"descargando bbox {b} (nivel {nivel})")
        return overpass(consulta(b))["elements"]
    except Exception:
        if nivel >= 2:
            raise
        lo = (b[0] + b[2]) / 2
        la = (b[1] + b[3]) / 2
        out = []
        for q in ((b[0], b[1], lo, la), (lo, b[1], b[2], la), (b[0], la, lo, b[3]), (lo, la, b[2], b[3])):
            out += descargar(q, nivel + 1)
        return out


def dedup(elems):
    vistos, out = set(), []
    for x in elems:
        k = (x["type"], x["id"])
        if k not in vistos:
            vistos.add(k)
            out.append(x)
    return out


def r6(v):
    return round(v, 6)


def simplificar(pts, tol):
    """Douglas-Peucker en grados (tol ~ 0,0003° ≈ 30 m)."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n2 = dx * dx + dy * dy or 1e-18
    imax, dmax = 0, -1.0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n2))
        d = (p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2
        if d > dmax:
            imax, dmax = i, d
    if dmax <= tol * tol:
        return [a, b]
    return simplificar(pts[:imax + 1], tol)[:-1] + simplificar(pts[imax:], tol)


def anillos(rel):
    """Une los ways 'outer' de una relación en anillos cerrados [[lon, lat], ...]."""
    segs = [[(r6(p["lon"]), r6(p["lat"])) for p in m["geometry"]]
            for m in rel.get("members", []) if m.get("type") == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    out = []
    while segs:
        ring = segs.pop(0)
        cambio = True
        while ring[0] != ring[-1] and cambio:
            cambio = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s[:-1] + ring
                elif s[0] == ring[0]:
                    ring = s[::-1][:-1] + ring
                else:
                    continue
                segs.pop(i)
                cambio = True
                break
        if len(ring) >= 4:
            out.append([list(p) for p in simplificar(ring, 0.0003)])
    return out


def tesela_de(lon, lat):
    return int(math.floor((lon - BBOX[0]) / TESELA)), int(math.floor((lat - BBOX[1]) / TESELA))


def construir(elems, comunas_raw, out):
    os.makedirs(out, exist_ok=True)
    teselas = {}

    def add(i, j, clave, obj):
        t = teselas.setdefault((i, j), {"ways": [], "senales": [], "peajes": [], "colegios": []})
        t[clave].append(obj)

    n = {"ways": 0, "senales": 0, "peajes": 0, "colegios": 0}
    for x in elems:
        tg = x.get("tags", {})
        if x["type"] == "way" and "geometry" in x and tg.get("highway", "").split("_")[0] in CLASES.split("|"):
            g = [[r6(p["lon"]), r6(p["lat"])] for p in x["geometry"]]
            w = {"id": x["id"], "nodos": x["nodes"], "g": g, "t": {k: tg[k] for k in ETIQUETAS if k in tg}}
            ts = set()
            for (lo, la), (lo2, la2) in zip(g, g[1:] or g):   # celdas de cada vértice y punto medio de cada tramo
                ts.add(tesela_de(lo, la))
                ts.add(tesela_de((lo + lo2) / 2, (la + la2) / 2))
            ts.add(tesela_de(*g[-1]))
            for i, j in ts:
                add(i, j, "ways", w)
            n["ways"] += 1
        elif x["type"] == "node":
            p = [r6(x["lon"]), r6(x["lat"])]
            if tg.get("highway") == "traffic_signals":
                add(*tesela_de(*p), "senales", {"id": x["id"], "c": p}); n["senales"] += 1
            if tg.get("barrier") == "toll_booth" or tg.get("highway") == "toll_gantry":
                add(*tesela_de(*p), "peajes", {"id": x["id"], "c": p, "nombre": tg.get("name") or tg.get("ref"),
                                               "tipo": "toll_gantry" if tg.get("highway") == "toll_gantry" else "toll_booth",
                                               "operador": tg.get("operator")}); n["peajes"] += 1
            if tg.get("amenity") == "school":
                add(*tesela_de(*p), "colegios", {"id": f"n{x['id']}", "c": p, "nombre": tg.get("name")}); n["colegios"] += 1
        elif x["type"] in ("way", "relation") and tg.get("amenity") == "school" and "center" in x:
            p = [r6(x["center"]["lon"]), r6(x["center"]["lat"])]
            add(*tesela_de(*p), "colegios", {"id": f"{x['type'][0]}{x['id']}", "c": p, "nombre": tg.get("name")}); n["colegios"] += 1

    for f in os.listdir(out):
        if f.endswith(".json.gz"):
            os.remove(os.path.join(out, f))
    total = 0
    for (i, j), t in teselas.items():
        fn = os.path.join(out, f"{i}_{j}.json.gz")
        with gzip.open(fn, "wt", encoding="utf-8", compresslevel=9) as fh:
            json.dump(t, fh, ensure_ascii=False, separators=(",", ":"))
        total += os.path.getsize(fn)
    comunas = []
    for rel in comunas_raw:
        tg = rel.get("tags", {})
        if tg.get("name") and rel.get("members"):
            an = anillos(rel)
            if an:
                comunas.append({"nombre": tg["name"], "anillos": an})
    with gzip.open(os.path.join(out, "comunas.json.gz"), "wt", encoding="utf-8", compresslevel=9) as fh:
        json.dump(comunas, fh, ensure_ascii=False, separators=(",", ":"))
    total += os.path.getsize(os.path.join(out, "comunas.json.gz"))
    idx = {"bbox": BBOX, "tesela_grados": TESELA, "fecha": datetime.date.today().isoformat(),
           "fuente": "OpenStreetMap (Overpass API), © OpenStreetMap contributors, ODbL",
           "clases": CLASES.split("|"), "conteos": {**n, "comunas": len(comunas), "teselas": len(teselas)},
           "bytes": total}
    with open(os.path.join(out, "indice.json"), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/osm")
    ap.add_argument("--crudo", help="respuesta Overpass ya descargada (json con 'elements'); no consulta la red")
    ap.add_argument("--guardar-crudo", help="guarda la respuesta Overpass en esta ruta (no versionar)")
    a = ap.parse_args()
    if a.crudo:
        raw = json.load(open(a.crudo, encoding="utf-8"))
        elems, com = raw["elements"], raw.get("comunas") or []
        if not com:   # el crudo no trae comunas: bajar solo esas
            com = overpass(consulta_comunas(BBOX))["elements"]
            raw["comunas"] = com
            with open(a.crudo, "w", encoding="utf-8") as fh:
                json.dump(raw, fh)
    else:
        elems = dedup(descargar(BBOX))
        try:
            com = overpass(consulta_comunas(BBOX))["elements"]
        except Exception as ex:
            print(f"comunas: no pude descargarlas ({ex}); quedan n/d", file=sys.stderr)
            com = []
        if a.guardar_crudo:
            with open(a.guardar_crudo, "w", encoding="utf-8") as fh:
                json.dump({"elements": elems, "comunas": com}, fh)
    idx = construir(elems, com, a.out)
    print(json.dumps(idx["conteos"], ensure_ascii=False), f"{idx['bytes'] / 1e6:.1f} MB en {a.out}")
    if idx["bytes"] > 10e6:
        print("AVISO: pasa de 10 MB: dejar data/osm/ fuera de git y generarlo en el build", file=sys.stderr)


if __name__ == "__main__":
    main()
