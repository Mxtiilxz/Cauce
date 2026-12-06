"""Exporta salidas del CTM a JSON para el visor web (densidad por celda georreferenciada).

Uso: python -m gemelo.export_web configs/vespucio_norte_ruta5.yaml [--out visor/public/data]
Lee KPIs de resultados/<nudo>/comparacion.csv (si existe) y re-ejecuta cada escenario
determinista registrando la densidad de cada celda cada 60 s.
"""
from __future__ import annotations
import argparse, json, math, os
import numpy as np
import pandas as pd
import yaml

from . import scenario as scn
from . import export_evidencia
from .engine import Network
from .scenario import load_config

REC_S = 60.0


class RecNetwork(Network):
    """Network que guarda densidad por celda (veh/km/pista) cada REC_S segundos."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cell_rec = {lid: [] for lid in self.links}
        self.src_rec = {oid: [] for oid in self.sources}
        self._next = 0.0

    def step(self):
        super().step()
        if self.t >= self._next:
            self._next += REC_S
            for lid, L in self.links.items():
                self.cell_rec[lid].append(np.round(L.n / L.Lc * 1000 / (L.lanes * L.cap_mult), 1).tolist())
            for oid, s in self.sources.items():
                self.src_rec[oid].append(round(float(s["buffer"]), 1))


def run_recorded(cfg, name, dt=5.0):
    orig = scn.Network
    scn.Network = RecNetwork
    try:
        return scn.run(cfg, name, seed=None, dt=dt)
    finally:
        scn.Network = orig


def geo_transform(g):
    lon0, lat0 = g["centro"]
    a = math.radians(g.get("rot_deg", 0))
    s = g.get("m_por_unidad", 300)
    mlat = 111_320.0
    mlon = 111_320.0 * math.cos(math.radians(lat0))

    def f(x, y):
        X = (x * math.cos(a) - y * math.sin(a)) * s
        Y = (x * math.sin(a) + y * math.cos(a)) * s
        return [round(lon0 + X / mlon, 7), round(lat0 + Y / mlat, 7)]
    return f, mlon, mlat


def offset_path(path, d_m, mlon, mlat):
    """Desplaza la polilinea d_m metros a la derecha del sentido de circulacion."""
    out = []
    n = len(path)
    for i, (lo, la) in enumerate(path):
        a = path[max(i - 1, 0)]; b = path[min(i + 1, n - 1)]
        dx = (b[0] - a[0]) * mlon; dy = (b[1] - a[1]) * mlat
        L = math.hypot(dx, dy) or 1.0
        nx, ny = dy / L, -dx / L
        out.append([round(lo + nx * d_m / mlon, 7), round(la + ny * d_m / mlat, 7)])
    return out


def split_cells(path, nc, mlon, mlat):
    """Corta una polilinea en nc segmentos de igual largo."""
    seg = [math.hypot((path[i + 1][0] - path[i][0]) * mlon, (path[i + 1][1] - path[i][1]) * mlat)
           for i in range(len(path) - 1)]
    tot = sum(seg) or 1.0
    cum = np.concatenate([[0], np.cumsum(seg)])

    def at(d):
        i = int(np.clip(np.searchsorted(cum, d, side="right") - 1, 0, len(seg) - 1))
        r = (d - cum[i]) / (seg[i] or 1.0)
        p, q = path[i], path[i + 1]
        return [round(p[0] + (q[0] - p[0]) * r, 7), round(p[1] + (q[1] - p[1]) * r, 7)], i

    cells = []
    for k in range(nc):
        d0, d1 = tot * k / nc, tot * (k + 1) / nc
        p0, i0 = at(d0); p1, i1 = at(d1)
        cells.append([p0] + [path[j] for j in range(i0 + 1, i1 + 1)] + [p1])
    return cells


def reduce_fcd(src, dst, dt_min=8.0, ang=12.0):
    """Reduce FCD para web: conserva puntos cada >= dt_min s o con giro > ang grados; coords a 5 decimales."""
    with open(src, encoding="utf-8") as fh:
        d = json.load(fh)
    d = d.get("trips", d) if isinstance(d, dict) else d
    out = reduce_trips(d, dt_min, ang)
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))


def reduce_trips(d, dt_min=8.0, ang=12.0):
    out = []
    for v in d:
        P, T = v["path"], v["timestamps"]
        if len(P) < 2:
            continue
        kp, kt, head = [P[0]], [T[0]], None
        for i in range(1, len(P)):
            dx, dy = P[i][0] - kp[-1][0], P[i][1] - kp[-1][1]
            h = math.degrees(math.atan2(dy, dx)) if (dx or dy) else head
            turn = head is not None and h is not None and abs((h - head + 180) % 360 - 180) > ang
            if i == len(P) - 1 or T[i] - kt[-1] >= dt_min or turn:
                kp.append(P[i]); kt.append(T[i]); head = h
            elif head is None:
                head = h
        tipo = v.get("tipo", "auto")
        out.append({"id": v["id"], "tipo": "auto" if tipo == "vehiculo" else tipo,
                    "path": [[round(x, 5), round(y, 5)] for x, y in kp], "timestamps": kt})
    return out


def prepare_fcd(out_dir, key):
    """Detecta fcd_<nudo>_<esc>.json (copia plana de SUMO), lo reduce a .min.json, borra la copia
    pesada (se regenera desde sumo/salidas) y devuelve {escenario: archivo_min}."""
    if not os.path.isdir(out_dir):
        return {}
    pre = f"fcd_{key}_"
    for f in os.listdir(out_dir):
        if f.startswith(pre) and f.endswith(".json") and not f.endswith(".min.json"):
            raw = os.path.join(out_dir, f)
            reduce_fcd(raw, raw[:-5] + ".min.json")
            os.remove(raw)
    return {f[len(pre):-9]: f for f in sorted(os.listdir(out_dir)) if f.startswith(pre) and f.endswith(".min.json")}


def codificar_tesela(trips):
    """Formato compacto de tesela horaria (~3x menos que la lista plana): coordenadas enteras en 1e-5 grados,
    deltas respecto del punto anterior y del origen de la tesela, pasos de tiempo como texto base 36.
    {"o": [lon0, lat0] (1e-5), "v": [[tipo, t0, [dx...], [dy...], "dts"]]}; tipo 0 auto, 1 peatón, 2 bus.
    Lo decodifica visor/src/fcd.js."""
    if not trips:
        return {"o": [0, 0], "v": []}
    q = lambda x: int(round(x * 1e5))
    o = [q(trips[0]["path"][0][0]), q(trips[0]["path"][0][1])]
    tipos = {"auto": 0, "peaton": 1, "bus": 2}
    dig = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = []
    for v in trips:
        P, T = v["path"], v["timestamps"]
        xs, ys, px, py = [], [], o[0], o[1]
        for lon, lat in P:
            x, y = q(lon), q(lat)
            xs.append(x - px); ys.append(y - py); px, py = x, y
        dts = "".join(dig[min(35, b - a)] for a, b in zip(T, T[1:]))
        out.append([tipos.get(v.get("tipo"), 0), T[0], xs, ys, dts])
    return {"o": o, "v": out}


def teselas_dia(out_dir, key):
    """{escenario: "fcd_dia/<nudo>/<esc>/"} para los escenarios con las 24 teselas horarias."""
    base = os.path.join(out_dir, "fcd_dia", key)
    if not os.path.isdir(base):
        return {}
    return {e: f"fcd_dia/{key}/{e}/" for e in sorted(os.listdir(base))
            if all(os.path.exists(os.path.join(base, e, f"{h:02d}.min.json")) for h in range(24))}


def _f(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, (np.integer, np.floating)):
        return float(v)
    return v


# Medidas de cada escenario ubicadas en el mapa (para la tarjeta "La propuesta" del visor).
NOMBRE_MEDIDA = {
    "ramp_metering": "Semáforo de acceso a la autopista",
    "semaforo_adaptativo": "Semáforos inteligentes en los cruces",
    "ensanche_salida": "Salida de la autopista a 2 pistas",
    "bahia_escolar": "Bahía escolar (bajada rápida)",
    "escalonamiento_escolar": "Entrada escolar escalonada",
    "incentivo_tarifario": "Incentivo tarifario punta / hombro",
    "berma_punta": "Berma como pista en punta",
}

# Texto para el visor, sin siglas (usuario: funcionario municipal). La descripción técnica queda en el YAML.
DESCRIPCION_SIMPLE = {
    "ramp_metering": "Un semáforo en la entrada a la autopista deja pasar autos de a pocos para que la autopista no se sature; se apaga si la fila de espera crece demasiado.",
    "semaforo_adaptativo": "Los semáforos del cruce ajustan el verde según cuántos autos esperan en cada calle, con un verde mínimo por calle y prioridad a las calles vecinas para no llenarlas. Se coordina con la Unidad Operativa de Control de Tránsito (UOCT), que maneja los semáforos de Santiago.",
    "ensanche_salida": "La salida de la autopista pasa de 1 a 2 pistas para que la fila no llegue a la vía principal.",
    "bahia_escolar": "Espacio fuera de la pista para que los apoderados dejen a los alumnos sin detener el tránsito.",
    "escalonamiento_escolar": "Los colegios reparten la hora de entrada en varios turnos para que no lleguen todos los autos a la vez.",
    "incentivo_tarifario": "La autopista cobra menos en los minutos antes y después de la punta, para que parte de los viajes se adelante o atrase.",
    "berma_punta": "En la hora punta la berma se usa como pista adicional.",
}

def etiqueta_llana(t):
    """Nombre de escenario para el visor, sin jerga: metering -> semáforo de acceso; tildes."""
    import re
    t = re.sub(r"(?i)\bmetering\b", "semáforo de acceso", t)
    t = re.sub(r"(?i)semaforos? adaptativos?", "semáforos inteligentes", t)
    t = t.replace("semaforo", "semáforo").replace("Semaforo", "Semáforo")
    return t[:1].upper() + t[1:]


def _punto(path, frac):
    """Punto a una fracción del largo de una polilínea [[lon, lat], ...]."""
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path[:-1], path[1:])]
    obj, acc = frac * sum(seg), 0.0
    for (a, b), d in zip(zip(path[:-1], path[1:]), seg):
        if acc + d >= obj and d > 0:
            t = (obj - acc) / d
            return [round(a[0] + (b[0] - a[0]) * t, 6), round(a[1] + (b[1] - a[1]) * t, 6)]
        acc += d
    return path[-1]


def medidas_geo(cfg, sc, enl, ori):
    """Lista de medidas del escenario con descripción, permisos y posiciones en el mapa (si se pueden ubicar)."""
    out = []
    for m in sc.get("medidas", []):
        pos = []
        if m == "semaforo_adaptativo":
            for nid in sc.get("semaforos_adaptativos", []):
                ent = cfg["nodos"].get(nid, {}).get("entra", [])
                if ent and ent[0] in enl:
                    pos.append(enl[ent[0]]["path"][-1])
        elif m == "ramp_metering":
            pos = [enl[l]["path"][-1] for l in (sc.get("ramp_metering") or {}) if l in enl]
        elif m in ("ensanche_salida", "berma_punta"):
            pos = [_punto(enl[l]["path"], 0.7) for l in (sc.get("cap_mult") or {}) if l in enl]
        elif m == "bahia_escolar":
            for r in cfg.get("restricciones_temporales", []):
                if r["id"] in sc.get("anular_restricciones", []) and r["enlace"] in enl:
                    pos.append(_punto(enl[r["enlace"]]["path"], 0.3))
        elif m == "escalonamiento_escolar":
            pos = [ori[o]["pos"] for o in (sc.get("escalonamiento") or {}).get("origenes", []) if o in ori]
        elif m == "incentivo_tarifario":
            pos = [o["pos"] for o in ori.values() if not o["aledana"]][:1]
        d = cfg.get("medidas", {}).get(m, {})
        out.append({"id": m, "nombre": NOMBRE_MEDIDA.get(m, m), "descripcion": DESCRIPCION_SIMPLE.get(m, d.get("descripcion", "")),
                    "permisos": d.get("permisos", []), "pos": pos})
    return out


def export(cfg_path, out_dir, geo_path=None, cfg=None, runs=None, sufijo="", desplazamiento=None, extra=None):
    """Exporta el JSON del visor. Por defecto la ventana AM del YAML; gemelo/dia.py lo llama con el
    cfg de 24 h, sus corridas ya hechas, sufijo "_dia" y la prueba de no traslado del día."""
    cfg = cfg or load_config(cfg_path)
    key = os.path.splitext(os.path.basename(cfg_path))[0]
    root = os.path.dirname(os.path.dirname(os.path.abspath(cfg_path)))
    geo_path = geo_path or os.path.join(os.path.dirname(os.path.abspath(cfg_path)), "geo_nudos.yaml")
    with open(geo_path, encoding="utf-8") as fh:
        g = (yaml.safe_load(fh) or {}).get(key) or cfg.get("geo")
    if not g:
        raise SystemExit(f"Falta georreferencia para {key} en {geo_path}")
    trazados = dict(g.get("trazados") or {})
    # Trazados reales desde OSM (gemelo/trazados_osm.py): reemplazan al esquema y fijan el centro
    tr_path = os.path.join(os.path.dirname(os.path.abspath(cfg_path)), "trazados", f"{key}.json")
    if os.path.exists(tr_path):
        with open(tr_path, encoding="utf-8") as fh:
            tr = json.load(fh)
        trazados = {**tr["trazados"], **trazados}
        g = {**g, "centro": tr["centro"]}
    tf, mlon, mlat = geo_transform(g)
    par = cfg.get("parametros", {})
    kc_lane = par.get("cap_pista_vehh", 2000)  # veh/h/pista
    kj = par.get("dens_jam_vehkm_pista", 140)

    res_dir = os.path.join(root, "resultados", key)
    comp_path = os.path.join(res_dir, "comparacion.csv")
    comp = pd.read_csv(comp_path).set_index("escenario") if os.path.exists(comp_path) and not sufijo else None

    names = list(cfg["escenarios"])
    runs = runs or {n: run_recorded(cfg, n) for n in names}
    net0 = runs[names[0]]["net"]

    enlaces = []
    for lid, L in net0.links.items():
        lc = cfg["enlaces"][lid]
        if lid in trazados:
            path = trazados[lid]
        else:
            (x0, y0), (x1, y1) = cfg["enlace_xy"][lid]
            path = [tf(x0, y0), tf(x1, y1)]
            path = offset_path(path, 3.5 * L.lanes / 2 + 2, mlon, mlat)
        enlaces.append({
            "id": lid, "nombre": L.name, "grupo": L.group, "aledana": L.aledana,
            "pistas": L.lanes, "largo_m": L.length, "vel_kmh": round(L.vf * 3.6),
            "kc": round(kc_lane / (L.vf * 3.6), 1),  # densidad critica veh/km/pista
            "kj": kj, "path": path, "celdas": split_cells(path, L.nc, mlon, mlat),
        })
    origenes = []
    for oid, oc in cfg["origenes"].items():
        xy = cfg.get("origen_xy", {}).get(oid)
        pos = tf(*xy) if xy and oc["enlace"] not in trazados else enlaces[[e["id"] for e in enlaces].index(oc["enlace"])]["path"][0]
        origenes.append({"id": oid, "nombre": oc.get("nombre", oid), "enlace": oc["enlace"],
                         "aledana": bool(net0.sources[oid]["aledana"]),
                         "pos": pos})

    escenarios = {}
    for n in names:
        r = runs[n]
        net = r["net"]
        kp = {k: _f(v) for k, v in (comp.loc[n].to_dict() if comp is not None and n in comp.index else r["summary"]).items()}
        disp_path = os.path.join(res_dir, f"prueba_desplazamiento_{n}.csv")
        if desplazamiento is not None:
            disp = desplazamiento.get(n, [])
        else:
            disp = pd.read_csv(disp_path).to_dict("records") if os.path.exists(disp_path) else []
        disp = [{k: _f(v) for k, v in row.items()} for row in disp]
        escenarios[n] = {
            "etiqueta": etiqueta_llana(cfg["escenarios"][n].get("etiqueta", n)),
            "medidas": cfg["escenarios"][n].get("medidas", []),
            "medidas_geo": medidas_geo(cfg, cfg["escenarios"][n], {e["id"]: e for e in enlaces}, {o["id"]: o for o in origenes}),
            "kpi": kp,
            "desplazamiento": disp,
            "serie": {k: [round(v, 1) for v in r["ts"][k]] for k in ("completados", "en_red", "en_origen")},
            "dens": net.cell_rec,
            "cola_origen": net.src_rec,
            "fila_m": {lid: [round(v) for v in vals] for lid, vals in r["q_ts"].items()},
        }
    dem = cfg["demanda"]
    data = {
        "id": key, "nombre": cfg.get("nombre", key), "centro": g["centro"], "rot_deg": g.get("rot_deg", 0),
        "hora_inicio": dem["hora_inicio"], "fin_punta_min": dem.get("fin_punta_min"),
        "t_min": [round(t, 2) for t in runs[names[0]]["ts"]["t_min"]],
        "geometria_aproximada": not all(e["id"] in trazados for e in enlaces),
        "enlaces": enlaces, "origenes": origenes, "escenarios": escenarios,
        # criterio de la prueba de no traslado (mismo que report.displacement_test)
        "prueba_tol": {"tolerancia_rel": 0.05, "tolerancia_vehh": 5.0, "tolerancia_fila_m": 50.0,
                       **cfg.get("prueba_desplazamiento", {})},
        # trayectorias SUMO: {escenario: "fcd_<nudo>_<escenario>.min.json"} (reducidas para web)
        "fcd": {} if sufijo else prepare_fcd(out_dir, key),
        # SUMO día completo en teselas por hora (sumo/correr.py --dia): micro en toda la jornada, ambas ventanas
        "fcd_dia": teselas_dia(out_dir, key),
        "ventana": "dia" if sufijo else "am",
        **(extra or {}),
    }
    os.makedirs(out_dir, exist_ok=True)
    fn = os.path.join(out_dir, f"{key}{sufijo}.json")
    with open(fn, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    return key, data["nombre"], fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--out", default="visor/public/data")
    ap.add_argument("--sin-dia", action="store_true", help="no exportar el día completo (24 h)")
    a = ap.parse_args()
    idx_path = os.path.join(a.out, "index.json")
    idx = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {"nudos": []}
    for c in a.configs:
        key, nombre, fn = export(c, a.out)
        ev = export_evidencia.export(key, a.out)
        old = {x["id"]: x for x in idx["nudos"]}.get(key, {})
        ent = {"id": key, "nombre": nombre, "archivo": f"{key}.json", "rol": old.get("rol", "principal" if key == "kennedy_manquehue" else "referencia")}
        if ev:
            ent["evidencia"] = os.path.basename(ev)
        if not a.sin_dia:   # día completo 24 h (gemelo/dia.py), si existe configs/dia/<nudo>.yaml
            from . import dia
            fd = dia.exportar(c, a.out)
            if fd:
                ent["dia"] = os.path.basename(fd)
        idx["nudos"] = [x for x in idx["nudos"] if x["id"] != key] + [ent]
        print(f"{fn}  ({os.path.getsize(fn)/1024:.0f} KB)")
    idx["nudos"].sort(key=lambda x: x.get("rol") != "principal")  # principal = predeterminado en el visor
    with open(idx_path, "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
