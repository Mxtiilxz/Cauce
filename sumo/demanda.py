"""Paso 3: demanda SUMO desde el YAML del CTM (escenario actual por defecto).

Convierte origenes (veh/h punta) x forma (bins de 15 min) x reparto de giros en flujos
origen-destino <flow from= to=> que SUMO enruta. En modo OSM aplica mapeo_osm
(enlace CTM -> edge SUMO) de sumo_area.yaml.
Uso: python demanda.py --config ../configs/vespucio_norte_ruta5.yaml [--escenario actual] [--escala 1.0]
"""
import argparse, random
import xml.etree.ElementTree as ET
from collections import defaultdict
from comun import cargar_config, cargar_config_dia, dir_salida, nombre_caso, AQUI
import yaml
import sys
sys.path.insert(0, str(AQUI.parent))
from gemelo.scenario import base_profiles, apply_incentive   # mismos perfiles que el CTM


def reparto_od(cfg):
    """{enlace_origen: {enlace_destino: prob}} recorriendo nodos con 'giros'."""
    nodos = cfg["nodos"]
    hasta = {e: n for n, d in nodos.items() for e in d.get("entra", [])}
    res = {}
    for o, od in cfg["origenes"].items():
        acc = defaultdict(float)
        pila = [(od["enlace"], 1.0, 0)]
        while pila:
            e, p, prof = pila.pop()
            n = hasta[e]
            d = nodos[n]
            if d.get("tipo") == "destino" or prof > 50:
                acc[e] += p
                continue
            giros = d.get("giros", {}).get(e)
            if giros is None:  # sin giros: reparto uniforme entre salidas
                giros = {s: 1.0 / len(d["sale"]) for s in d["sale"]}
            for s, q in giros.items():
                pila.append((s, p * q, prof + 1))
        res[od["enlace"]] = dict(acc)
    return res


def pista_derecha_auto(net, edge):
    """Primera pista (desde la derecha) que admite autos; la 0 puede ser vereda."""
    for _, el in ET.iterparse(net):
        if el.tag == "edge" and el.get("id") == edge:
            for ln in el.findall("lane"):
                if "passenger" in (ln.get("allow") or "passenger") and "passenger" not in (ln.get("disallow") or ""):
                    return ln.get("id")
    raise ValueError(f"edge {edge} sin pista para autos")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--escenario", default="actual")
    ap.add_argument("--escala", type=float, default=1.0, help="multiplicador global de demanda")
    ap.add_argument("--semilla", type=int, default=1)
    # Comportamiento de conductores (Krauss). SUPUESTOS por defecto; barrer para sensibilidad.
    ap.add_argument("--sigma", type=float, default=0.5, help="imperfeccion del conductor (0-1)")
    ap.add_argument("--tau", type=float, default=1.0, help="tiempo de reaccion / brecha deseada (s)")
    ap.add_argument("--detencion-escolar", type=float, default=None,
                    help="segundos de detencion en accesos de colegio (por defecto, los de sumo_area.yaml)")
    ap.add_argument("--dia", action="store_true", help="día completo 24 h (configs/dia/<nudo>.yaml), como gemelo.dia")
    a = ap.parse_args()
    cfg = cargar_config_dia(a.config, a.escenario) if a.dia else cargar_config(a.config)
    _am = cargar_config(a.config)["demanda"]
    am_h0 = _am["hora_inicio"]; am_h1 = am_h0 + len(_am["forma"]) * _am["intervalo_min"] / 60
    area = yaml.safe_load(open(AQUI / "sumo_area.yaml", encoding="utf-8"))[nombre_caso(a.config)]
    out = dir_salida(a.config)
    modo = (out / "modo_red.txt").read_text().strip()
    mapeo = area.get("mapeo_osm") or {}
    if modo == "osm" and not mapeo:
        raise SystemExit("Red OSM sin mapeo_osm en sumo_area.yaml (enlace CTM -> edge). Ver edges_red.csv.")
    m = (lambda e: mapeo.get(e, e)) if modo == "osm" else (lambda e: e)

    dem = cfg["demanda"]
    paso = dem["intervalo_min"] * 60
    forma = dem["forma"]
    # Mismas rutas en todos los escenarios con la misma demanda (flujos, semilla). Cambian la bahia
    # escolar y, en los escenarios complemento, el horario (incentivo / escalonamiento). La bahia: con la medida bahia_escolar la detencion en
    # accesos de colegio se hace fuera de la pista (parking=true) en vez de bloquear la derecha.
    medidas = cfg["escenarios"].get(a.escenario, {}).get("medidas", [])
    bahia = "bahia_escolar" in medidas
    od = reparto_od(cfg)
    rnd = random.Random(a.semilla)
    root = ET.Element("routes")
    # SUPUESTO: 100% autos; Krauss con imperfeccion 0.5, reaccion 1 s, cooperacion de cambio de pista por defecto
    ET.SubElement(root, "vType", id="auto", vClass="passenger", length="4.5", minGap="2.5",
                  accel="2.6", decel="4.5", sigma=str(a.sigma), tau=str(a.tau), speedDev="0.1",
                  lcCooperative="1.0", lcSpeedGain="1.0", lcAssertive="1.0")
    total = 0
    filas = []
    # B7: accesos que son parte de un origen del CTM (descuenta: O_x) se restan de ese origen
    # en su ventana, para que SUMO no sume demanda que el CTM no tiene.
    h0 = dem["hora_inicio"]
    resta = defaultdict(float)   # (origen, bin) -> veh
    for k, ac in (area.get("accesos") or {}).items():
        o = ac.get("descuenta")
        if not o:
            continue
        t0 = (ac["desde_h"] - h0) * 3600; t1 = (ac["hasta_h"] - h0) * 3600
        for i in range(len(forma)):
            solape = max(0.0, min(t1, (i + 1) * paso) - max(t0, i * paso))
            resta[(o, i)] += ac["veh_h"] * a.escala * solape / 3600.0
    # Perfiles veh/h por bin iguales a los del CTM: forma propia de cada origen y, si el
    # escenario los tiene, incentivo tarifario y escalonamiento (mueven viajes entre bins).
    sc = cfg["escenarios"].get(a.escenario, {})
    perfiles = apply_incentive(apply_incentive(base_profiles(cfg), cfg, sc.get("incentivo")), cfg, sc.get("escalonamiento"))
    for o, od_o in cfg["origenes"].items():
        for i, vh in enumerate(perfiles[o]):
            vol = float(vh) * a.escala * paso / 3600.0
            if resta.get((o, i)):
                quita = min(vol, resta[(o, i)])
                if quita < resta[(o, i)] - 1e-9:
                    print(f"  AVISO: {o} bin {i} no alcanza para descontar accesos ({resta[(o, i)]:.0f} > {vol:.0f})")
                vol -= quita
            for dest, p in od[od_o["enlace"]].items():
                x = vol * p
                n = int(x) + (1 if rnd.random() < x - int(x) else 0)  # redondeo estocastico
                if n <= 0:
                    continue
                filas.append((i * paso, f"{o}_{dest}_{i}", n, m(od_o["enlace"]), m(dest)))
                total += n
    for b, fid, n, fr, to in sorted(filas):
        ET.SubElement(root, "flow", id=fid, type="auto", begin=str(b), end=str(b + paso), number=str(n),
                      **{"from": fr, "to": to}, departLane="best", departSpeed="max", departPos="base")
    # Accesos locales (colegios, edificios): vehiculos que se detienen en la calzada
    # (bajada/subida de pasajeros, viraje a estacionamiento). Definidos en sumo_area.yaml.
    for k, ac in (area.get("accesos") or {}).items():
        if a.escenario not in ac.get("escenarios", [a.escenario]):
            continue
        t0 = round((ac["desde_h"] - h0) * 3600); t1 = round((ac["hasta_h"] - h0) * 3600)
        n = round(ac["veh_h"] * a.escala * (t1 - t0) / 3600)
        if n <= 0:
            continue
        fl = ET.SubElement(root, "flow", id=f"AC_{k}", type="auto", begin=str(t0), end=str(t1), number=str(n),
                           **{"from": m(ac["desde"]), "to": m(ac["hacia"])}, departLane="best",
                           departSpeed="max", departPos="base")
        det = ac["detencion_s"]
        if a.detencion_escolar is not None and k.startswith("colegio"):
            det = a.detencion_escolar
        en_bahia = bahia and k.startswith("colegio")
        ET.SubElement(fl, "stop", lane=pista_derecha_auto(out / "red.net.xml", m(ac["enlace"])), startPos=str(ac["pos_m"] - 15),
                      endPos=str(ac["pos_m"]), duration=str(det), parking="true" if en_bahia else "false")
        total += n
        print(f"  acceso {k}: {n} veh con detencion {det} s en {ac['enlace']}" + (" (bahia, fuera de la pista)" if en_bahia else ""))
    # Peatones (cruces en semaforos): personFlow entre veredas. Definidos en sumo_area.yaml.
    for k, pe in (area.get("peatones") or {}).items():
        # día completo: sin horario propio, los peatones quedan en la ventana AM del YAML (no hay conteos fuera de ella)
        d_def, h_def = (am_h0, am_h1) if a.dia else (h0, h0 + len(forma) * paso / 3600)
        t0 = round((pe.get("desde_h", d_def) - h0) * 3600)
        t1 = round((pe.get("hasta_h", h_def) - h0) * 3600)
        n = round(pe["pers_h"] * a.escala * (t1 - t0) / 3600)
        if n <= 0:
            continue
        pf = ET.SubElement(root, "personFlow", id=f"PE_{k}", begin=str(t0), end=str(t1), number=str(n))
        ET.SubElement(pf, "personTrip", **{"from": m(pe["desde"]), "to": m(pe["hacia"])})
        print(f"  peatones {k}: {n} personas")
    root[:] = sorted(root, key=lambda el: (el.tag != "vType", float(el.get("begin", -1))))
    ET.indent(root)
    ET.ElementTree(root).write(out / f"demanda_{'dia_' if a.dia else ''}{a.escenario}.rou.xml", encoding="utf-8", xml_declaration=True)
    print(f"Demanda {a.escenario}: {total} veh en {len(forma)} bins de {dem['intervalo_min']} min")
    for k, v in od.items():
        print("  ", k, {d: round(p, 3) for d, p in v.items()})


if __name__ == "__main__":
    main()
