"""Trayectorias SUMO sobre los ramales reales del nudo (para el visor).

La red SUMO es la esquematica del CTM: los giros ocurren en los cruces T1/T2 del diamante.
El nudo real Kennedy x Manquehue es un trebol: la salida a Manquehue sur y la entrada desde
Manquehue norte se hacen por lazos, y la salida a Manquehue norte y la entrada desde Manquehue
sur por ramales directos. Para que el visor muestre eso, cada vehiculo que hace uno de esos
giros se dibuja sobre el camino real OSM (gemelo/trazados_osm.Red) en el tramo del giro.

Lo que se conserva de SUMO: el instante en que el vehiculo empieza y termina el giro y su
avance (si se detiene en la simulacion, se detiene en el dibujo). Solo cambia la geometria.
Es la misma convencion de trazados OSM del visor: modelo esquematico dibujado sobre calles reales.

Configuracion en sumo_area.yaml -> <caso>.movimientos_visor:
  - nombre: texto
    pasa: [enlaces]        # recorrido esquematico del giro (en orden)
    origenes: [O_x], destino: E   # vehiculos del giro (id del flujo); si faltan, los que recorren 'pasa'
    desde: {enlace: E, antes_de_m: D}   # inicio: primer punto en E (a <= D m de su final si se da)
    hasta: {enlace: E2}                 # fin: primer punto en E2
Uso suelto (regenera el JSON del visor desde fcd_<esc>.xml.gz sin volver a simular):
  python trebol.py --config ../configs/kennedy_manquehue.yaml --escenario actual
"""
import json, math, sys
from comun import AQUI, RAIZ

sys.path.insert(0, str(RAIZ))
from gemelo.trazados_osm import Red   # noqa: E402

_cache = {}


def _contexto(caso, area):
    if caso in _cache:
        return _cache[caso]
    tz = json.load(open(RAIZ / "configs" / "trazados" / f"{caso}.json", encoding="utf-8"))
    import yaml
    esp = yaml.safe_load(open(RAIZ / "configs" / "trazados_espec.yaml", encoding="utf-8"))[caso]
    lon0, lat0 = tz["centro"]
    red = Red(str(RAIZ / esp["osm"]), lat0, lon0)
    ejes = {k: [red.xy(p) for p in v] for k, v in tz["trazados"].items()}
    _cache[caso] = (red, ejes)
    return red, ejes


def _largo(P):
    return sum(math.dist(a, b) for a, b in zip(P, P[1:]))


def _punto_en(P, s):
    for a, b in zip(P, P[1:]):
        d = math.dist(a, b)
        if s <= d and d > 0:
            f = s / d
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
        s -= d
    return P[-1]


def _camino(red, ejes, mov):
    """Camino real OSM del giro, entre el punto de inicio y el de fin en los ejes del modelo."""
    d, h = mov["desde"], mov["hasta"]
    P0 = ejes[d["enlace"]]
    p0 = _punto_en(P0, max(0.0, _largo(P0) - d.get("antes_de_m", _largo(P0))))
    p1 = _punto_en(ejes[h["enlace"]], h.get("despues_de_m", 0.0))
    r = red.ruta(p0, p1)
    return [p0] + r + [p1] if r else None


def _proy(P, S, p):
    """Posicion (m) a lo largo de la polilinea P (S = acumulado) del punto mas cercano a p."""
    best = (1e18, 0.0)
    for (a, b), s0 in zip(zip(P, P[1:]), S):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        f = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        q = (a[0] + dx * f, a[1] + dy * f)
        d = math.dist(p, q)
        if d < best[0]:
            best = (d, s0 + f * math.sqrt(L2))
    return best[1]


def _acum(P):
    S = [0.0]
    for a, b in zip(P, P[1:]):
        S.append(S[-1] + math.dist(a, b))
    return S


def _cadena(ejes, m):
    """Recorrido esquematico del giro: cola del enlace de inicio + enlaces intermedios + cabeza
    del enlace de fin. Es lo que el vehiculo recorre en SUMO entre el inicio y el fin del giro."""
    d, h = m["desde"], m["hasta"]
    P0 = ejes[d["enlace"]]
    L0 = _largo(P0)
    s0 = max(0.0, L0 - d.get("antes_de_m", L0))
    cad = [_punto_en(P0, s0)] + [p for p, s in zip(P0, _acum(P0)) if s > s0]
    for e in m["pasa"]:
        if e not in (d["enlace"], h["enlace"]):
            cad += ejes[e][1:]
    P1 = ejes[h["enlace"]]
    lim = h.get("despues_de_m", 0.0)
    cad += [p for p, s in zip(P1, _acum(P1)) if 0 < s < lim] + [_punto_en(P1, lim)]
    return cad


def ajustar(trips, caso, area):
    """trips: [{path [[lon,lat]], timestamps, edges [enlace base o ':']}] -> modifica path in situ.
    Cada punto del vehiculo dentro del giro (sobre el recorrido esquematico) se lleva a la misma
    fraccion del camino real OSM. Sirve tambien si la ventana del visor corta el giro.
    Devuelve {nombre_movimiento: n vehiculos ajustados}."""
    movs = area.get("movimientos_visor") or []
    if not movs:
        return {}
    red, ejes = _contexto(caso, area)
    M = []
    for m in movs:
        c = _camino(red, ejes, m)
        if c is None:
            print("  AVISO trebol: sin camino OSM para", m["nombre"])
            continue
        cad = _cadena(ejes, m)
        M.append((m, c, _acum(c), cad, _acum(cad), set(m["pasa"]) | {m["desde"]["enlace"], m["hasta"]["enlace"]}))
    cuenta = {}
    for tr in trips:
        E, P = tr.get("edges"), tr["path"]
        if not E:
            continue
        seq = [e for i, e in enumerate(E) if e != ":" and (i == 0 or e != E[i - 1])]
        vid = tr.get("id", "")
        for m, c, Sc, cad, Sd, eds in M:
            if m.get("origenes"):
                # el id del flujo SUMO es <origen>_<destino>_<bin> (demanda.py): sirve aunque la
                # ventana del visor corte el giro
                if not (any(vid.startswith(o + "_") for o in m["origenes"]) and f"_{m['destino']}_" in vid):
                    continue
            else:
                it = iter(seq)
                if not all(any(x == p for x in it) for p in m["pasa"]):
                    continue
            n = 0
            prev_in = False
            for i, e in enumerate(E):
                if e != ":" and e not in eds:
                    prev_in = False
                    continue
                if e == ":" and not prev_in:
                    continue
                s = _proy(cad, Sd, red.xy(P[i]))
                dentro = 0.5 < s < Sd[-1] - 0.5 or (e == ":" and prev_in)
                if e == m["desde"]["enlace"] and s <= 0.5:
                    dentro = False      # todavia antes del inicio del giro
                if dentro:
                    P[i] = red.ll(_punto_en(c, Sc[-1] * s / Sd[-1]))
                    n += 1
                prev_in = dentro or (e != ":" and e != m["hasta"]["enlace"])
            if n:
                cuenta[m["nombre"]] = cuenta.get(m["nombre"], 0) + 1
            break
    return cuenta


def main():
    import argparse, yaml
    import correr
    from comun import cargar_config, dir_salida, nombre_caso
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--escenario", default="actual")
    ap.add_argument("--ventana", default="07:30-08:00")
    ap.add_argument("--paso-trips", type=int, default=2)
    a = ap.parse_args()
    cfg = cargar_config(a.config)
    out = dir_salida(a.config)
    h0 = cfg["demanda"]["hora_inicio"]
    v0, v1 = a.ventana.split("-")
    n = correr.fcd_a_trips(out / f"fcd_{a.escenario}.xml.gz", (correr.hhmm_a_s(v0, h0), correr.hhmm_a_s(v1, h0)),
                           out / f"trips_{a.escenario}.json", a.paso_trips)
    print("Trips JSON:", n, "vehiculos")


if __name__ == "__main__":
    main()
