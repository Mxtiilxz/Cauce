"""Paso 2: construye la red SUMO del area micro.

Modo OSM (red real):    python construir_red.py --config ../configs/vespucio_norte_ruta5.yaml --osm osm/vespucio_norte_ruta5.osm
Modo esquematico (YAML): python construir_red.py --config ../configs/vespucio_norte_ruta5.yaml
El modo esquematico usa la topologia del CTM (mismos IDs de enlace) para que la demanda
y el acople CTM-SUMO funcionen sin mapeo. Largos, pistas y velocidades salen del YAML.
"""
import argparse, csv, subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from comun import cargar_config, dir_salida, nombre_caso, local_a_geo, AQUI
import yaml

LARGO_ACEL = 250.0  # m, SUPUESTO largo pista de aceleracion
ESCALA_M = 500.0  # metros por unidad de las coordenadas esquematicas del YAML (SUPUESTO visual)
PRIORIDAD = {"autopista": 13, "ruta5": 12, "ramal": 9, "local": 7}


def topologia(cfg):
    """Devuelve {enlace: (desde, hasta)} y coordenadas {nodo: (x, y)}."""
    xy = {n: tuple(d["xy"]) for n, d in cfg["nodos"].items() if "xy" in d}
    xy.update({o: tuple(p) for o, p in cfg.get("origen_xy", {}).items()})
    # nodos sin xy: se toman de enlace_xy (fin del enlace entrante / inicio del saliente)
    exy = cfg.get("enlace_xy", {})
    for n, d in cfg["nodos"].items():
        if n not in xy:
            for e in d.get("entra", []):
                if e in exy:
                    xy[n] = tuple(exy[e][1]); break
            else:
                for e in d.get("sale", []):
                    if e in exy:
                        xy[n] = tuple(exy[e][0]); break
    desde, hasta = {}, {}
    for n, d in cfg["nodos"].items():
        for e in d.get("entra", []):
            hasta[e] = n
        for e in d.get("sale", []):
            desde[e] = n
    for o, d in cfg["origenes"].items():
        desde[d["enlace"]] = o
    return {e: (desde[e], hasta[e]) for e in cfg["enlaces"]}, xy


def red_esquematica(cfg, area, out):
    peat = ["--sidewalks.guess", "--sidewalks.guess.max-speed", "13.9", "--crossings.guess",
            "--walkingareas"] if area.get("peatones") else []
    # Georreferencia compartida con el visor (configs/geo_nudos.yaml) para que SUMO y CTM calcen
    import math
    geo_f = AQUI.parent / "configs" / "geo_nudos.yaml"
    geo = (yaml.safe_load(open(geo_f, encoding="utf-8")) or {}).get(nombre_caso_actual, {}) if geo_f.exists() else {}
    if geo:
        lon0, lat0 = geo["centro"]; esc = geo["m_por_unidad"]; rot = math.radians(geo.get("rot_deg", 0))
    else:
        lat0, lon0 = area["centro"]; esc = ESCALA_M; rot = 0.0
    ends, xy = topologia(cfg)
    usados = {n for p in ends.values() for n in p}
    sem = {n for n, d in cfg["nodos"].items() if "semaforo" in d}
    nod = ET.Element("nodes")
    for n in sorted(usados):
        x, y = xy[n]
        xr, yr = x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)
        lon, lat = local_a_geo(xr * esc, yr * esc, lat0, lon0)
        ET.SubElement(nod, "node", id=n, x=f"{lon:.7f}", y=f"{lat:.7f}",
                      type="traffic_light" if n in sem else "priority")
    # Pista de aceleracion: si un ramal entra a un nodo cuya salida es troncal, la salida
    # parte con +1 pista (la derecha) que termina a LARGO_ACEL m (split).
    acel = set()
    for n, d in cfg["nodos"].items():
        if any(cfg["enlaces"][x].get("grupo") == "ramal" for x in d.get("entra", [])) and len(d.get("sale", [])) == 1:
            s = d["sale"][0]
            if cfg["enlaces"][s].get("grupo") != "ramal":
                acel.add(s)
    edg = ET.Element("edges")
    for e, d in cfg["enlaces"].items():
        a, b = ends[e]
        n = d["pistas"] + (1 if e in acel else 0)
        el = ET.SubElement(edg, "edge", id=e, **{"from": a, "to": b}, numLanes=str(n),
                           speed=f"{d['vel_kmh'] / 3.6:.2f}", length=str(d["largo_m"]),
                           priority=str(PRIORIDAD.get(d.get("grupo"), 7)), name=d.get("nombre", e))
        if e in acel:
            pos = int(min(LARGO_ACEL, 0.6 * d["largo_m"]))
            ET.SubElement(el, "split", pos=str(pos), lanes=" ".join(str(i) for i in range(1, n)))
    # Conexiones explicitas: ramal -> pista 0 (derecha, de aceleracion); troncal i -> i+1
    con = ET.Element("connections")
    tramo_final = {e: f"{e}.{int(min(LARGO_ACEL, 0.6 * cfg['enlaces'][e]['largo_m']))}" for e in acel}
    for n, d in cfg["nodos"].items():
        if len(d.get("sale", [])) == 1 and d["sale"][0] in acel:
            s = d["sale"][0]
            for x in d["entra"]:
                if cfg["enlaces"][x].get("grupo") == "ramal":
                    for i in range(cfg["enlaces"][x]["pistas"]):
                        ET.SubElement(con, "connection", **{"from": x, "to": s, "fromLane": str(i), "toLane": str(i)})
                else:
                    for i in range(cfg["enlaces"][x]["pistas"]):
                        ET.SubElement(con, "connection", **{"from": tramo_final.get(x, x), "to": s, "fromLane": str(i), "toLane": str(i + 1)})
    fc = out / "esq.con.xml"
    ET.ElementTree(con).write(fc, encoding="utf-8", xml_declaration=True)
    fn, fe = out / "esq.nod.xml", out / "esq.edg.xml"
    ET.ElementTree(nod).write(fn, encoding="utf-8", xml_declaration=True)
    ET.ElementTree(edg).write(fe, encoding="utf-8", xml_declaration=True)
    # ciclo del semaforo desde el YAML (primer nodo semaforizado)
    ciclo = next((cfg["nodos"][n]["semaforo"]["ciclo_s"] for n in sem), 90)
    cmd = ["netconvert", "-n", str(fn), "-e", str(fe), "-x", str(fc), "--proj.utm", "--no-turnarounds",
           "--tls.cycle.time", str(ciclo), "--tls.default-type", "static",
           "--junctions.corner-detail", "5",
           *peat, "-o", str(out / "red.net.xml")]
    return cmd


def red_osm(osm, out):
    tipos = ",".join(f"highway.{t}{s}" for t in ["motorway", "trunk", "primary", "secondary", "tertiary"]
                     for s in ["", "_link"])
    return ["netconvert", "--osm-files", str(osm),
            "--keep-edges.by-type", tipos,           # solo red motorizada principal
            "--keep-edges.by-vclass", "passenger,pedestrian",
            "--remove-edges.isolated", "--keep-edges.components", "1",  # descarta trozos sueltos
            "--geometry.remove", "--edges.join",     # simplifica geometria
            "--ramps.guess",                         # pistas de aceleracion/deceleracion en ramales
            "--junctions.join", "--junctions.join-dist", "15",  # une nodos de entrecruzamiento
            "--roundabouts.guess",
            "--tls.guess-signals", "--tls.discard-simple", "--tls.join",
            "--no-turnarounds.except-deadend",
            "--osm.elevation", "--osm.layer-elevation", "6",  # pasos a desnivel / lazos
            "--sidewalks.guess.from-permissions", "--crossings.guess", "--osm.crossings",
            "--output.street-names", "--output.original-names",
            "-o", str(out / "red.net.xml")]


def exportar_edges(net, destino):
    """Lista de edges para mapear enlaces CTM -> edges SUMO (necesario en modo OSM)."""
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["edge", "nombre", "tipo", "pistas", "largo_m", "vel_kmh", "desde", "hasta"])
        for _, el in ET.iterparse(net):
            if el.tag == "edge" and el.get("function") != "internal":
                lanes = el.findall("lane")
                if lanes:
                    w.writerow([el.get("id"), el.get("name", ""), el.get("type", ""), len(lanes),
                                lanes[0].get("length"), round(float(lanes[0].get("speed")) * 3.6),
                                el.get("from"), el.get("to")])
            if el.tag in ("edge", "junction"):
                el.clear()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--osm")
    a = ap.parse_args()
    cfg = cargar_config(a.config)
    area = yaml.safe_load(open(AQUI / "sumo_area.yaml", encoding="utf-8"))[nombre_caso(a.config)]
    out = dir_salida(a.config)
    global nombre_caso_actual
    nombre_caso_actual = nombre_caso(a.config)
    cmd = red_osm(a.osm, out) if a.osm else red_esquematica(cfg, area, out)
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)
    (out / "modo_red.txt").write_text("osm" if a.osm else "esquematica")
    exportar_edges(out / "red.net.xml", out / "edges_red.csv")
    print("Red:", out / "red.net.xml")


if __name__ == "__main__":
    main()
