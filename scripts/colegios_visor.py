"""Colegios reales (OSM, data/osm/, amenity=school) cerca de cada nudo, para el visor.

Salida: visor/public/data/colegios_<nudo>.json = [{nombre, pos, d_calle_m, enlace, calle}]
- d_calle_m: distancia al trazado modelado más cercano; enlace/calle: cuál.
- El visor destaca los colegios a <= 150 m de una calle modelada (fricción física sobre la calle: dejada de
  alumnos, filas de apoderados); el resto se dibuja tenue como contexto.
Uso (raíz del repo): python scripts/colegios_visor.py
"""
import gzip, json, math, os

RADIO_M = 900
CERCA_M = 200
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(RAIZ, "data", "osm")
WEB = os.path.join(RAIZ, "visor", "public", "data")


def colegios_cerca(cx, cy):
    idx = json.load(open(os.path.join(OSM, "indice.json")))
    x0, y0 = idx["bbox"][0], idx["bbox"][1]
    paso = idx["tesela_grados"]
    i, j = int((cx - x0) / paso), int((cy - y0) / paso)
    vistos, out = set(), []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            fn = os.path.join(OSM, f"{i + di}_{j + dj}.json.gz")
            if not os.path.exists(fn):
                continue
            for c in json.load(gzip.open(fn)).get("colegios", []):
                if c["id"] not in vistos:
                    vistos.add(c["id"]); out.append(c)
    return out


def dist_seg(p, a, b, mo):
    ax, ay = (a[0] - p[0]) * mo, (a[1] - p[1]) * 111320
    bx, by = (b[0] - p[0]) * mo, (b[1] - p[1]) * 111320
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(ax + t * dx, ay + t * dy)


def main():
    idx = json.load(open(os.path.join(WEB, "index.json")))
    for n in idx["nudos"]:
        d = json.load(open(os.path.join(WEB, n["archivo"])))
        cx, cy = d["centro"]
        mo = 111320 * math.cos(math.radians(cy))
        res = []
        for c in colegios_cerca(cx, cy):
            p = c["c"]
            if math.hypot((p[0] - cx) * mo, (p[1] - cy) * 111320) > RADIO_M:
                continue
            best = (1e9, None)
            for e in d["enlaces"]:
                for a, b in zip(e["path"][:-1], e["path"][1:]):
                    dd = dist_seg(p, a, b, mo)
                    if dd < best[0]:
                        best = (dd, e)
            res.append({"nombre": c["nombre"], "pos": p, "d_calle_m": round(best[0]),
                        "enlace": best[1]["id"], "calle": best[1]["nombre"], "cerca": best[0] <= CERCA_M})
        res.sort(key=lambda r: r["d_calle_m"])
        fn = os.path.join(WEB, f"colegios_{n['id']}.json")
        json.dump({"fuente": "OpenStreetMap amenity=school (data/osm, 6 dic 2026)", "cerca_m": CERCA_M, "colegios": res},
                  open(fn, "w"), ensure_ascii=False, separators=(",", ":"))
        print(fn, len(res), "colegios,", sum(r["cerca"] for r in res), "junto a calles modeladas")


if __name__ == "__main__":
    main()
