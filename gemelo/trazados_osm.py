"""Trazados reales (OSM) para los enlaces del CTM y la red SUMO esquematica.

Lee la red OSM que descargo Oscar (evidence/raw/osm/*.json, Overpass con geometria),
arma un grafo dirigido y obtiene una polilinea real [lon, lat] por enlace del YAML:
- "ejes": recorridos largos por una via (camino mas corto entre dos puntos, filtrado por
  nombre/tipo), p.ej. Kennedy expresa sentido poniente.
- nodos del CTM ubicados sobre un eje (distancia desde un punto de referencia) o en el
  cruce de dos ejes.
- enlaces: tramo de eje entre dos nodos, o "ruta" (camino mas corto en toda la red) entre
  dos nodos; si la ruta no existe o da un rodeo, se usa recta.
Los trazados se recortan/extienden al largo_m del YAML desde el extremo indicado, asi el
dibujo calza con la calle sin cambiar el modelo (cifras intactas).

Uso: python -m gemelo.trazados_osm kennedy_manquehue   -> configs/trazados/kennedy_manquehue.json
"""
from __future__ import annotations
import heapq, json, math, os, sys
import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESPEC = os.path.join(RAIZ, "configs", "trazados_espec.yaml")


class Red:
    def __init__(self, osm_json, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.mlon = 111_320.0 * math.cos(math.radians(lat0))
        self.mlat = 111_320.0
        self.pts = {}      # clave -> (x, y) metros locales
        self.adj = {}      # clave -> [(clave2, largo, tags)]
        with open(osm_json, encoding="utf-8") as fh:
            d = json.load(fh)
        for e in d["elements"]:
            if e.get("type") != "way" or "geometry" not in e:
                continue
            t = e.get("tags", {})
            if "highway" not in t:
                continue
            g = [(p["lon"], p["lat"]) for p in e["geometry"]]
            ow = t.get("oneway")
            fwd = True
            bwd = not (ow in ("yes", "true", "1") or t.get("highway") in ("motorway", "motorway_link")
                       or t.get("junction") == "roundabout")
            if ow == "-1":
                fwd, bwd = False, True
            ks = [self._k(p) for p in g]
            for k, p in zip(ks, g):
                self.pts.setdefault(k, self.xy(p))
            for a, b in zip(ks, ks[1:]):
                L = self.dist(self.pts[a], self.pts[b])
                if fwd:
                    self.adj.setdefault(a, []).append((b, L, t))
                if bwd:
                    self.adj.setdefault(b, []).append((a, L, t))

    @staticmethod
    def _k(p):
        return (round(p[0], 7), round(p[1], 7))

    def xy(self, ll):
        return ((ll[0] - self.lon0) * self.mlon, (ll[1] - self.lat0) * self.mlat)

    def ll(self, p):
        return [round(self.lon0 + p[0] / self.mlon, 7), round(self.lat0 + p[1] / self.mlat, 7)]

    @staticmethod
    def dist(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def cercanos(self, p, filtro=None, n=12, radio=80.0):
        """Nodos del grafo cerca de p (las calzadas de ida y vuelta quedan como candidatos)."""
        ok = lambda k: filtro is None or any(filtro(t) for _, _, t in self.adj.get(k, []))
        cand = sorted((self.dist(v, p), k) for k, v in self.pts.items() if ok(k))
        return [k for d, k in cand[:n] if d <= cand[0][0] + radio]

    def ruta(self, p0, p1, filtro=None):
        """Camino mas corto (metros locales) entre p0 y p1; prueba varios nodos cercanos a cada
        extremo para no quedar en la calzada contraria."""
        mejor = None
        B = self.cercanos(p1, filtro)
        for a in self.cercanos(p0, filtro):
            r = self._dijkstra(a, set(B), filtro)
            if r:
                b, d, prev = r
                d += self.dist(self.pts[a], p0) + self.dist(self.pts[b], p1)
                if mejor is None or d < mejor[0]:
                    mejor = (d, a, b, prev)
        if mejor is None:
            return None
        _, a, b, prev = mejor
        cam = [b]
        while cam[-1] != a:
            cam.append(prev[cam[-1]])
        return [self.pts[k] for k in reversed(cam)]

    def _dijkstra(self, a, metas, filtro):
        dist, prev, h = {a: 0.0}, {}, [(0.0, a)]
        while h:
            d, u = heapq.heappop(h)
            if u in metas:
                return u, d, prev
            if d > dist.get(u, 1e18):
                continue
            for v, L, t in self.adj.get(u, []):
                if filtro and not filtro(t):
                    continue
                nd = d + L
                if nd < dist.get(v, 1e18):
                    dist[v], prev[v] = nd, u
                    heapq.heappush(h, (nd, v))
        return None


def filtro_de(spec):
    if not spec:
        return None
    nombres = spec.get("nombre")
    tipos = spec.get("highway")

    def f(t):
        if tipos and t.get("highway") not in tipos:
            return False
        if nombres and not any(n in t.get("name", "") for n in nombres):
            return False
        return True
    return f


# ---------- geometria de polilineas en metros ----------
def acum(P):
    c = [0.0]
    for a, b in zip(P, P[1:]):
        c.append(c[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return c


def punto_en(P, s):
    c = acum(P)
    if s <= 0:
        a, b = P[0], P[1]; r = s / (c[1] or 1)
        return (a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r)
    for i in range(len(P) - 1):
        if c[i + 1] >= s:
            r = (s - c[i]) / ((c[i + 1] - c[i]) or 1)
            return (P[i][0] + (P[i + 1][0] - P[i][0]) * r, P[i][1] + (P[i + 1][1] - P[i][1]) * r)
    a, b = P[-2], P[-1]; r = (s - c[-2]) / ((c[-1] - c[-2]) or 1)
    return (a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r)


def tramo(P, s0, s1):
    """Sub-polilinea entre abscisas s0 < s1 (extiende en linea recta si sale del eje)."""
    c = acum(P)
    out = [punto_en(P, s0)] + [P[i] for i in range(len(P)) if s0 < c[i] < s1] + [punto_en(P, s1)]
    return out


def proyectar(P, p):
    """Abscisa del punto de P mas cercano a p."""
    c = acum(P); best = (1e18, 0.0)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy or 1.0
        r = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        q = (a[0] + dx * r, a[1] + dy * r)
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        if d < best[0]:
            best = (d, c[i] + r * math.sqrt(L2))
    return best[1]


def ajustar_largo(P, largo, ancla):
    """Recorta o extiende P a 'largo' metros. ancla='fin' conserva el extremo final (nodo aguas
    abajo) y recorta/extiende el inicio; 'inicio' al reves; None no toca."""
    if not ancla or not largo:
        return P
    L = acum(P)[-1]
    if ancla == "fin":
        return tramo(P, L - largo, L)
    return tramo(P, 0.0, largo)


def desplazar(P, d):
    out = []
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        out.append((p[0] + dy / L * d, p[1] - dx / L * d))
    return out


def simplificar(P, tol=1.0):
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = out[-1], P[i], P[i + 1]
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        if abs((b[0] - a[0]) * dy - (b[1] - a[1]) * dx) / L > tol and math.hypot(b[0] - a[0], b[1] - a[1]) > 2:
            out.append(b)
    out.append(P[-1])
    return out


def construir(nudo, espec_path=ESPEC):
    with open(espec_path, encoding="utf-8") as fh:
        E = yaml.safe_load(fh)[nudo]
    cfg = yaml.safe_load(open(os.path.join(RAIZ, "configs", f"{nudo}.yaml"), encoding="utf-8"))
    lat0, lon0 = E["centro"][1], E["centro"][0]
    red = Red(os.path.join(RAIZ, E["osm"]), lat0, lon0)
    def ref(spec, k):
        """Punto en metros locales: '<k>_m' = [x, y] desde el centro, o '<k>' = [lon, lat]."""
        return tuple(spec[k + "_m"]) if k + "_m" in spec else red.xy(spec[k])

    ejes = {}
    for nom, s in E["ejes"].items():
        # 'via_m': puntos intermedios; un tramo sin camino en OSM se une en recta
        pts = [ref(s, "desde")] + [tuple(v) for v in s.get("via_m", [])] + [ref(s, "hasta")]
        P = []
        for p0, p1 in zip(pts, pts[1:]):
            Q = red.ruta(p0, p1, filtro_de(s.get("filtro")))
            if Q is None and len(pts) == 2:
                raise SystemExit(f"Eje {nom}: sin camino en OSM")
            P += Q or [p0, p1]
        ejes[nom] = P[::-1] if s.get("invertir") else P
    nodos = {}
    for n, s in E["nodos"].items():
        if "cruce" in s:      # cruce de dos ejes: punto del primero mas cercano al segundo
            P, Q = ejes[s["cruce"][0]], ejes[s["cruce"][1]]
            L = acum(P)[-1]
            s0 = min((k * 2.0 for k in range(int(L / 2))),
                     key=lambda x: (lambda q: math.hypot(*(a - b for a, b in zip(q, punto_en(Q, proyectar(Q, q))))))(punto_en(P, x)))
            nodos[n] = {"eje": s["cruce"][0], "s": s0, "p": punto_en(P, s0)}
        elif "eje" in s:
            P = ejes[s["eje"]]
            base = nodos[s["ref_nodo"]]["p"] if "ref_nodo" in s else ref(s, "ref")
            s0 = proyectar(P, base) + s.get("desplaz_m", 0.0)
            nodos[n] = {"eje": s["eje"], "s": s0, "p": punto_en(P, s0)}
        else:
            nodos[n] = {"p": ref(s, "punto")}
    tr, info = {}, {}
    for lid, s in E["enlaces"].items():
        largo = cfg["enlaces"][lid]["largo_m"]
        a, b = s.get("desde"), s.get("hasta")
        modo = s.get("modo", "eje")
        if modo == "eje":
            P = ejes[s["eje"]]
            sa = nodos[a]["s"] if a else None
            sb = nodos[b]["s"] if b else None
            if sa is not None and nodos[a].get("eje") != s["eje"]:
                sa = proyectar(P, nodos[a]["p"])
            if sb is not None and nodos[b].get("eje") != s["eje"]:
                sb = proyectar(P, nodos[b]["p"])
            if sa is None:
                sa = sb - largo
            if sb is None:
                sb = sa + largo
            Q = tramo(P, sa, sb)
            # nodo que no esta sobre este eje (p.ej. ramal por la lateral): unir con su punto
            if a and nodos[a].get("eje") != s["eje"]:
                Q = [nodos[a]["p"]] + Q
            if b and nodos[b].get("eje") != s["eje"]:
                Q = Q + [nodos[b]["p"]]
        else:
            p0, p1 = nodos[a]["p"], nodos[b]["p"]
            Q = red.ruta(p0, p1, filtro_de(s.get("filtro")))
            if Q is not None:   # quitar puntos de la ruta anteriores/posteriores a los nodos
                Q = Q[[red.dist(q, p0) for q in Q].index(min(red.dist(q, p0) for q in Q)):]
                Q = Q[:[red.dist(q, p1) for q in Q].index(min(red.dist(q, p1) for q in Q)) + 1]
            recta = red.dist(p0, p1)
            if Q is None or acum(Q)[-1] > s.get("max_rodeo", 2.5) * recta + 50:
                Q = [p0, p1]
                modo = "recta"
            else:
                Q = [p0] + Q + [p1]
        Q = ajustar_largo(Q, largo, s.get("ancla"))
        Q = simplificar(Q)
        if s.get("lado_m"):   # calle de doble sentido: separar cada sentido a su derecha
            Q = desplazar(Q, s["lado_m"])
        tr[lid] = [red.ll(p) for p in Q]
        info[lid] = {"modo": modo, "largo_dibujo_m": round(acum(Q)[-1]), "largo_modelo_m": largo}
    return {"nudo": nudo, "fuente": E["osm"], "centro": E["centro"], "trazados": tr, "info": info,
            "nodos": {n: red.ll(v["p"]) for n, v in nodos.items()}}


def main():
    nudos = sys.argv[1:] or list(yaml.safe_load(open(ESPEC, encoding="utf-8")))
    os.makedirs(os.path.join(RAIZ, "configs", "trazados"), exist_ok=True)
    for n in nudos:
        d = construir(n)
        fn = os.path.join(RAIZ, "configs", "trazados", f"{n}.json")
        with open(fn, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        print(fn)
        for lid, i in d["info"].items():
            print(f"  {lid:9s} {i['modo']:5s} dibujo {i['largo_dibujo_m']:5d} m / modelo {i['largo_modelo_m']} m")


if __name__ == "__main__":
    main()
