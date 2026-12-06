"""Red vial principal alrededor de un punto de Gran Santiago, desde teselas OSM (E1, contrato 1 de api/CONTRATO.md).

red(lon, lat, radio_m) -> dict con centro, tipo_nudo, nodo_central, enlaces (entra/sale por brazo, recortados
al círculo), nodos, contexto (comunas, colegios, autopista concesionada, pórticos) y supuestos.

Lee sólo las teselas que toca el círculo (data/osm/<i>_<j>.json.gz, generadas por scripts/descargar_santiago.py):
memoria y tiempo acotados (pensado para una función serverless).

Uso:  python -m gemelo.red_osm --lon -70.5675 --lat -33.4086 --radio 300
Datos © OpenStreetMap contributors (ODbL).
"""
from __future__ import annotations
import argparse, functools, gzip, json, math, os, re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_OSM = os.environ.get("CEROTACO_OSM", os.path.join(RAIZ, "data", "osm"))
BBOX = (-70.85, -33.65, -70.45, -33.30)
TESELA = 0.02

RANGO = {"motorway": 4, "trunk": 3, "primary": 2, "secondary": 1}          # mayor = más importante
PISTAS_CLASE = {"motorway": 3, "trunk": 3, "primary": 2, "secondary": 2}    # por sentido
VEL_CLASE = {"motorway": 80, "trunk": 70, "primary": 50, "secondary": 50}  # km/h
R_SEMAFORO_M = 35.0      # un semáforo OSM a esta distancia de la intersección la cuenta como semaforizada
R_GRUPO_M = 45.0         # intersecciones a menos de esto forman un mismo nudo (calzadas separadas)
ANG_BRAZO = 40.0         # tramos que salen del nudo con rumbo a menos de esto son el mismo brazo
CONCESIONES = [("costanera norte", "Costanera Norte"), ("kennedy", "Costanera Norte"),
               ("vespucio norte", "Vespucio Norte"), ("vespucio sur", "Vespucio Sur"),
               ("vespucio oriente", "Vespucio Oriente"), ("autopista central", "Autopista Central"),
               ("nororiente", "Autopista Nororiente")]


# ---------------- utilidades geométricas (proyección local en metros) ----------------
class Proy:
    def __init__(self, lon0, lat0):
        self.lon0, self.lat0 = lon0, lat0
        self.mx = 111320.0 * math.cos(math.radians(lat0))
        self.my = 110574.0

    def xy(self, p):
        return ((p[0] - self.lon0) * self.mx, (p[1] - self.lat0) * self.my)

    def ll(self, q):
        return [round(self.lon0 + q[0] / self.mx, 6), round(self.lat0 + q[1] / self.my, 6)]


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def rumbo(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def dif_ang(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


# ---------------- carga de teselas ----------------
@functools.lru_cache(maxsize=48)
def _tesela(i, j):
    fn = os.path.join(DIR_OSM, f"{i}_{j}.json.gz")
    if not os.path.exists(fn):
        return None
    with gzip.open(fn, "rt", encoding="utf-8") as fh:
        return json.load(fh)


@functools.lru_cache(maxsize=1)
def _comunas():
    fn = os.path.join(DIR_OSM, "comunas.json.gz")
    if not os.path.exists(fn):
        return []
    with gzip.open(fn, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def cargar(lon, lat, radio_m):
    dlat = radio_m / 110574.0
    dlon = radio_m / (111320.0 * math.cos(math.radians(lat)))
    i0, i1 = (int(math.floor((v - BBOX[0]) / TESELA)) for v in (lon - dlon, lon + dlon))
    j0, j1 = (int(math.floor((v - BBOX[1]) / TESELA)) for v in (lat - dlat, lat + dlat))
    ways, senales, peajes, colegios = {}, {}, {}, {}
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            t = _tesela(i, j)
            if not t:
                continue
            for w in t["ways"]:
                ways[w["id"]] = w
            for s in t["senales"]:
                senales[s["id"]] = s
            for p in t["peajes"]:
                peajes[p["id"]] = p
            for c in t["colegios"]:
                colegios[c["id"]] = c
    return ways, senales, peajes, colegios


# ---------------- atributos por vía ----------------
def clase_base(h):
    return h[:-5] if h.endswith("_link") else h


def sentidos(t):
    """(adelante, atrás) permitidos según oneway (motorway y rotondas: sentido único implícito)."""
    ow = t.get("oneway")
    if ow == "-1":
        return False, True
    if ow in ("yes", "true", "1"):
        return True, False
    if ow in ("no", "false", "0"):
        return True, True
    if t.get("junction") in ("roundabout", "circular") or t.get("highway") in ("motorway", "motorway_link"):
        return True, False
    return True, True


def _int(v):
    m = re.match(r"\s*(\d+)", str(v or ""))
    return int(m.group(1)) if m else None


def pistas(t, adelante):
    """Pistas en el sentido recorrido. Devuelve (pistas, fuente)."""
    f, b = sentidos(t)
    k = _int(t.get("lanes:forward" if adelante else "lanes:backward"))
    if k:
        return k, "osm"
    tot = _int(t.get("lanes"))
    if tot:
        if f and b:
            return max(1, round(tot / 2)), "osm"     # doble sentido con sólo el total: mitad por sentido
        return tot, "osm"
    return PISTAS_CLASE.get(clase_base(t.get("highway", "")), 1), "clase"


def velocidad(t, adelante):
    for k in ("maxspeed:forward" if adelante else "maxspeed:backward", "maxspeed"):
        v = _int(t.get(k))
        if v:
            return (round(v * 1.609) if "mph" in str(t.get(k)) else v), "osm"
    return VEL_CLASE.get(clase_base(t.get("highway", "")), 50), "clase"


def concesion(t):
    txt = f"{t.get('operator') or ''} {t.get('name') or ''}".lower()
    for clave, nombre in CONCESIONES:
        if clave in txt:
            return nombre
    return None


# ---------------- grafo ----------------
class Grafo:
    def __init__(self, ways, pr):
        self.pr = pr
        self.ways = ways
        self.xy = {}           # nodo -> (x, y)
        self.ady = {}          # nodo -> [(vecino, way_id, adelante)]  'adelante' = sentido del dibujo OSM
        for wid, w in ways.items():
            ns, g = w["nodos"], w["g"]
            for n, p in zip(ns, g):
                self.xy.setdefault(n, pr.xy(p))
            for a, b in zip(ns, ns[1:]):
                self.ady.setdefault(a, []).append((b, wid, True))
                self.ady.setdefault(b, []).append((a, wid, False))

    def permitido(self, wid, adelante):
        f, b = sentidos(self.ways[wid]["t"])
        return f if adelante else b

    def grado(self, n):
        return len({v for v, _, _ in self.ady.get(n, [])})


def interseccion(g, n):
    return g.grado(n) >= 3 and len({w for _, w, _ in g.ady[n]}) >= 2


_SUFIJOS = re.compile(r"\b(avenida|av\.?|calle|camino|norte|sur|oriente|poniente|lateral|caletera)\b")


def calle(t):
    """Nombre normalizado de la calle (sin 'Avenida', 'Norte', 'Lateral'...), None si no tiene nombre."""
    n = (t.get("name") or "").lower()
    n = re.sub(r"\s+", " ", _SUFIJOS.sub(" ", n)).strip()
    return n or None


def cruce(g, n):
    """Intersección a nivel entre al menos 2 calles distintas (sin contar ramales _link)."""
    if not interseccion(g, n):
        return False
    calles = {calle(g.ways[w]["t"]) for _, w, _ in g.ady[n] if not g.ways[w]["t"].get("highway", "").endswith("_link")}
    calles.discard(None)
    return len(calles) >= 2


def elegir_nudo(g, senales, radio_m):
    """Cruce a nivel entre calles distintas más cercano al centro; prefiere los semaforizados."""
    sen_xy = [g.pr.xy(s["c"]) for s in senales.values()]
    cand = []
    for n, p in g.xy.items():
        d = math.hypot(*p)
        if d > radio_m * 0.8 or not cruce(g, n):
            continue
        sem = any(dist(p, q) <= R_SEMAFORO_M for q in sen_xy)
        cand.append((not sem, d, n, sem))
    if not cand:
        return None, False
    cand.sort()
    return cand[0][2], cand[0][3]


def grupo(g, n0):
    """Nodos de intersección conectados a n0 por tramos cortos (cruces de calzadas separadas)."""
    p0 = g.xy[n0]
    vis, pila = {n0}, [n0]
    while pila:
        u = pila.pop()
        for v, _, _ in g.ady[u]:
            if v in vis or dist(g.xy[v], p0) > R_GRUPO_M:
                continue
            if interseccion(g, v) or g.grado(v) == 2:
                vis.add(v)
                pila.append(v)
    # quitar nodos de paso (grado 2) que no conectan dos intersecciones del grupo
    return {v for v in vis if interseccion(g, v)} | {n0}


def trazar(g, u, v, wid, adelante, radio_m, max_m=3000):
    """Recorre desde u por (u->v) hacia afuera siguiendo la misma vía hasta salir del círculo."""
    pts = [g.xy[u], g.xy[v]]
    ways = [wid]
    largo = dist(*pts)
    prev, cur, wcur = u, v, wid
    while math.hypot(*pts[-1]) < radio_m and largo < max_m:
        sig = [(x, w, a) for x, w, a in g.ady.get(cur, []) if x != prev]
        if not sig:
            break
        nombre = g.ways[wcur]["t"].get("name")
        r0 = rumbo(pts[-2], pts[-1])
        # misma vía; si no, misma calle (nombre); si no, la más recta
        sig.sort(key=lambda s: (s[1] != wcur, g.ways[s[1]]["t"].get("name") != nombre,
                                dif_ang(r0, rumbo(pts[-1], g.xy[s[0]]))))
        x, w, a = sig[0]
        if w != wcur and dif_ang(r0, rumbo(pts[-1], g.xy[x])) > 60:
            break
        pts.append(g.xy[x])
        largo += dist(pts[-2], pts[-1])
        if w not in ways:
            ways.append(w)
        prev, cur, wcur = cur, x, w
    # recortar en el borde del círculo
    for k in range(1, len(pts)):
        if math.hypot(*pts[k]) >= radio_m:
            a, b = pts[k - 1], pts[k]
            lo, hi = 0.0, 1.0
            for _ in range(30):
                m = (lo + hi) / 2
                q = (a[0] + m * (b[0] - a[0]), a[1] + m * (b[1] - a[1]))
                lo, hi = (m, hi) if math.hypot(*q) < radio_m else (lo, m)
            pts = pts[:k] + [(a[0] + lo * (b[0] - a[0]), a[1] + lo * (b[1] - a[1]))]
            break
    return pts, ways


def brazos(g, nudo, radio_m):
    """Tramos que salen del grupo, agrupados en brazos por rumbo."""
    cx = sum(g.xy[n][0] for n in nudo) / len(nudo)
    cy = sum(g.xy[n][1] for n in nudo) / len(nudo)
    stubs = []
    for u in nudo:
        for v, wid, ad in g.ady[u]:
            if v in nudo:
                continue
            pts, ways = trazar(g, u, v, wid, ad, radio_m)
            largo = sum(dist(a, b) for a, b in zip(pts, pts[1:]))
            if largo < 15:
                continue
            ref = pts[min(len(pts) - 1, 3)] if largo > 60 else pts[-1]
            t = g.ways[wid]["t"]
            stubs.append({"u": u, "pts": pts, "ways": ways, "wid": wid, "largo": largo, "t": t,
                          "rumbo": rumbo((cx, cy), ref),
                          "sale": g.permitido(wid, ad), "entra": g.permitido(wid, not ad), "adelante": ad})
    stubs.sort(key=lambda s: s["rumbo"])
    grupos = []
    for s in stubs:
        for gr in grupos:
            if dif_ang(gr[0]["rumbo"], s["rumbo"]) < ANG_BRAZO:
                gr.append(s)
                break
        else:
            grupos.append([s])
    if len(grupos) > 1 and dif_ang(grupos[0][0]["rumbo"], grupos[-1][0]["rumbo"]) < ANG_BRAZO:
        grupos[0] += grupos.pop()
    return grupos, (cx, cy)


def _peso(s):
    h = s["t"].get("highway", "")
    return (RANGO.get(clase_base(h), 0) * 2 - h.endswith("_link"), _int(s["t"].get("lanes")) or 0, s["largo"])


def red(lon, lat, radio_m):
    lon, lat, radio_m = float(lon), float(lat), float(radio_m)
    pr = Proy(lon, lat)
    ways, senales, peajes, colegios = cargar(lon, lat, radio_m)
    sup = []
    out = {"centro": [round(lon, 6), round(lat, 6)], "radio_m": radio_m, "tipo_nudo": "no_soportado",
           "nodo_central": None, "enlaces": [], "nodos": [], "contexto": {}, "supuestos": sup}
    # sólo las vías que pasan cerca del círculo (el resto de la tesela no sirve)
    margen = radio_m + 600
    ways = {k: w for k, w in ways.items() if any(math.hypot(*pr.xy(p)) < margen for p in w["g"][:: max(1, len(w["g"]) // 20)] + [w["g"][-1]])}
    g = Grafo(ways, pr)
    n0, semaforizado = elegir_nudo(g, senales, radio_m)
    centro_nudo = (0.0, 0.0)
    if n0 is None:
        sup.append("sin cruce a nivel entre vías principales distintas dentro del círculo "
                   "(enlace a desnivel o una sola vía): se devuelven las vías que cruzan el círculo, sin nodo central")
        out["enlaces"] = vias_de_paso(g, radio_m, sup)
        tiene_motor = any(e["clase"].startswith("motorway") for e in out["enlaces"])
        if tiene_motor:
            sup.append("nudo no soportado: enlace de autopista")
    else:
        nudo = grupo(g, n0)
        grupos, centro_nudo = brazos(g, nudo, radio_m)
        clases = {g.ways[w]["t"].get("highway", "") for n in nudo for _, w, _ in g.ady[n]}
        juncion = any(g.ways[w]["t"].get("junction") in ("roundabout", "circular") for n in nudo for _, w, _ in g.ady[n])
        motor = any(c.startswith("motorway") for c in clases)
        rango_max = max((RANGO.get(clase_base(s["t"].get("highway", "")), 0) for gr in grupos for s in gr
                         if not s["t"].get("highway", "").endswith("_link")), default=0)
        nodo = {"id": "T1", "tipo": "semaforo" if semaforizado else "nodo", "coord": pr.ll(centro_nudo),
                "entra": [], "sale": [], "osm_nodos": sorted(nudo)}
        for k, gr in enumerate(grupos, 1):
            bid = f"E{k}"
            for sentido in ("entra", "sale"):
                cand = [s for s in gr if s[sentido]]
                if not cand:
                    sup.append(f"brazo {bid} sin enlace de {'entrada' if sentido == 'entra' else 'salida'} en OSM "
                               "(sentido único, o la otra calzada cruza fuera del nudo)")
                    continue
                e = _enlace(pr, max(cand, key=_peso), bid, sentido, rango_max, sup)
                out["enlaces"].append(e)
                nodo[sentido].append(e["id"])
        out["nodos"].append(nodo)
        out["nodo_central"] = "T1"
        nb = len(grupos)
        if semaforizado and 3 <= nb <= 4 and not juncion and not motor:
            out["tipo_nudo"] = "cruce_semaforizado"
        else:
            razones = [r for r, c in (("sin semáforo en OSM", not semaforizado), (f"{nb} brazos", not 3 <= nb <= 4),
                                      ("rotonda", juncion), ("enlace de autopista", motor)) if c]
            sup.append("nudo no soportado: " + ", ".join(razones))
        if len(nudo) > 1:
            sup.append(f"nudo de {len(nudo)} intersecciones OSM (calzadas separadas) tratado como un solo cruce")
    # ---------------- contexto ----------------
    out["contexto"] = contexto(pr, ways, peajes, colegios, radio_m, centro_nudo, lon, lat)
    otras = out["contexto"].pop("_otras_concesiones")
    if otras:
        sup.append("el círculo toca más de una autopista concesionada; se informa la más cercana al nudo "
                   f"(otras: {', '.join(otras)})")
    if out["contexto"]["comunas"] == ["n/d"]:
        sup.append("comuna n/d: no hay límites comunales en data/osm/comunas.json.gz")
    out["calles_circulo"] = calles_circulo(ways, pr, radio_m)
    out["supuestos"] = list(dict.fromkeys(sup))
    return out


def calles_circulo(ways, pr, radio_m):
    """Vías del extracto (motorway, primary, secondary y ramales) con algún punto dentro del círculo,
    para explicar cuáles quedaron fuera del cruce simulado. [{nombre, clase, dist_m}] por nombre."""
    vistas = {}
    for w in ways.values():
        t = w["t"]
        ds = [math.hypot(*pr.xy(p)) for p in w["g"]]
        d = min(ds) if ds else 1e9
        if d > radio_m:
            continue
        n = t.get("name") or t.get("ref") or "n/d"
        h = t.get("highway", "")
        if n not in vistas or d < vistas[n]["dist_m"]:
            vistas[n] = {"nombre": n, "clase": h, "dist_m": round(d)}
    return sorted(vistas.values(), key=lambda c: c["dist_m"])


def vias_de_paso(g, radio_m, sup):
    """Sin cruce a nivel: cada calzada principal (no ramal) que pasa cerca del centro, partida en el punto
    más cercano al centro en un enlace 'entra' y uno 'sale', agrupados en brazos por rumbo."""
    usados, stubs = set(), []
    cand = []
    for wid, w in g.ways.items():
        h = w["t"].get("highway", "")
        if h.endswith("_link") or clase_base(h) not in RANGO:
            continue
        ds = [(math.hypot(*g.xy[n]), n) for n in w["nodos"]]
        d, n = min(ds)
        if d < radio_m * 0.6:
            cand.append((d, wid, n))
    cand.sort()
    for d, wid, n in cand:
        if wid in usados:
            continue
        mitades = [(v, w2, ad) for v, w2, ad in g.ady[n] if w2 == wid or calle(g.ways[w2]["t"]) == calle(g.ways[wid]["t"])]
        mitades = [m for m in mitades if not g.ways[m[1]]["t"].get("highway", "").endswith("_link")][:2]
        for v, w2, ad in mitades:
            pts, ways = trazar(g, n, v, w2, ad, radio_m)
            usados.update(ways)
            largo = sum(dist(a, b) for a, b in zip(pts, pts[1:]))
            if largo < 15:
                continue
            ref = pts[min(len(pts) - 1, 3)] if largo > 60 else pts[-1]
            stubs.append({"pts": pts, "ways": ways, "largo": largo, "t": g.ways[w2]["t"], "rumbo": rumbo((0, 0), ref),
                          "sale": g.permitido(w2, ad), "entra": g.permitido(w2, not ad), "adelante": ad})
        usados.add(wid)
    rango_max = max((RANGO.get(clase_base(s["t"].get("highway", "")), 0) for s in stubs), default=0)
    stubs.sort(key=lambda s: s["rumbo"])
    grupos = []
    for s in stubs:
        for gr in grupos:
            if dif_ang(gr[0]["rumbo"], s["rumbo"]) < ANG_BRAZO and calle(gr[0]["t"]) == calle(s["t"]):
                gr.append(s)
                break
        else:
            grupos.append([s])
    out = []
    for k, gr in enumerate(grupos, 1):
        for sentido in ("entra", "sale"):
            cand = [s for s in gr if s[sentido]]
            if cand:
                s = max(cand, key=_peso)
                out.append(_enlace(g.pr, s, f"V{k}", sentido, rango_max, sup))
    return out


def _enlace(pr, s, bid, sentido, rango_max, sup):
    adelante = s["adelante"] if sentido == "sale" else not s["adelante"]
    pts = s["pts"][::-1] if sentido == "entra" else s["pts"]
    pis, fp = pistas(s["t"], adelante)
    vel, fv = velocidad(s["t"], adelante)
    h = s["t"].get("highway", "")
    e = {"id": f"{bid}_{'in' if sentido == 'entra' else 'out'}", "brazo": bid, "sentido": sentido,
         "nombre": s["t"].get("name") or s["t"].get("ref") or "n/d", "clase": h,
         "largo_m": round(s["largo"]), "pistas": pis, "vel_kmh": vel,
         "principal": (not h.endswith("_link")) and RANGO.get(clase_base(h), 0) == rango_max,
         "coords": [pr.ll(q) for q in pts], "osm_ways": s["ways"],
         "fuente": {"pistas": fp, "vel_kmh": fv}}
    if fp == "clase":
        sup.append(f"pistas por clase de vía en {e['id']} ({h})")
    if fv == "clase":
        sup.append(f"velocidad por clase de vía en {e['id']} ({h})")
    return e


def _dentro(p, anillo):
    x, y, c = p[0], p[1], False
    for (x1, y1), (x2, y2) in zip(anillo, anillo[1:] + anillo[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def contexto(pr, ways, peajes, colegios, radio_m, centro_nudo, lon, lat):
    pts = [[lon, lat]] + [pr.ll((radio_m * math.sin(a), radio_m * math.cos(a))) for a in [k * math.pi / 4 for k in range(8)]]
    com = []
    for c in _comunas():
        if any(_dentro(p, an) for p in pts for an in c["anillos"]) and c["nombre"] not in com:
            com.append(c["nombre"])
    cols = []
    for c in colegios.values():
        q = pr.xy(c["c"])
        if math.hypot(*q) <= radio_m:
            cols.append({"nombre": c.get("nombre") or "n/d", "coord": c["c"], "dist_m": round(dist(q, centro_nudo))})
    cols.sort(key=lambda c: c["dist_m"])
    autop = {}   # concesión -> distancia mínima al nudo (m)
    for w in ways.values():
        t = w["t"]
        if clase_base(t.get("highway", "")) != "motorway":
            continue
        ds = [dist(pr.xy(p), centro_nudo) for p in w["g"] if math.hypot(*pr.xy(p)) <= radio_m]
        c = concesion(t)
        if c and ds:
            autop[c] = min(autop.get(c, 1e9), min(ds))
    orden = sorted(autop, key=autop.get)
    por = []
    for p in peajes.values():
        q = pr.xy(p["c"])
        if math.hypot(*q) <= radio_m:
            por.append({"nombre": p.get("nombre") or "n/d", "tipo": p["tipo"], "operador": p.get("operador"),
                        "coord": p["c"], "dist_m": round(dist(q, centro_nudo))})
    por.sort(key=lambda p: p["dist_m"])
    return {"comunas": com or ["n/d"], "colegios": cols,
            "autopista_concesionada": orden[0] if orden else None,
            "porticos": por, "_otras_concesiones": orden[1:]}


def main():
    ap = argparse.ArgumentParser(description="Red OSM alrededor de un punto (contrato 1)")
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--radio", type=float, default=400)
    ap.add_argument("--resumen", action="store_true", help="solo un resumen legible, no el JSON")
    a = ap.parse_args()
    r = red(a.lon, a.lat, a.radio)
    if a.resumen:
        print(r["tipo_nudo"], r["contexto"]["comunas"], "autopista:", r["contexto"]["autopista_concesionada"])
        for e in r["enlaces"]:
            print(f"  {e['id']:7s} {e['clase']:14s} {e['nombre'][:34]:34s} {e['largo_m']:5d} m {e['pistas']} p {e['vel_kmh']} km/h principal={e['principal']}")
        print("  colegios:", len(r["contexto"]["colegios"]), "pórticos:", len(r["contexto"]["porticos"]))
        print("  supuestos:", r["supuestos"])
    else:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
