"""Paso 4: corre SUMO (escenario actual o propuesta, punta AM) y exporta FCD + KPIs.

Semaforos: fases y splits fijos del YAML (semaforos.py). Si el escenario tiene
semaforos_adaptativos, se corre con TraCI y max-pressure (misma regla y peso_aledana del CTM).
Red: red_<esc>.net.xml si existe (p. ej. ensanche de la propuesta), si no red.net.xml.
Mismas rutas y semilla en todos los escenarios (demanda.py).

Uso: python correr.py --config ../configs/vespucio_norte_ruta5.yaml [--escenario actual]
       [--fcd-prob 1.0] [--ventana 07:30-08:00] [--gui]
Salidas en salidas/<caso>/:
  fcd_<esc>.xml.gz            posiciones geo por segundo (todas)
  trips_<esc>.json            formato TripsLayer deck.gl: [{id, ruta, path:[[lon,lat],...], timestamps:[s,...]}]
  kpi_<esc>.json              completados, pendientes al fin de punta, demora media, filas
  tripinfo/summary/queue/edgedata xml
"""
import argparse, gzip, json, subprocess, sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from comun import cargar_config, cargar_config_dia, dir_salida, nombre_caso, AQUI
import yaml
import semaforos


def hhmm_a_s(t, h0):
    h, m = map(int, t.split(":"))
    return round((h + m / 60 - h0) * 3600)


def fcd_a_trips(fcd, ventana, salida, paso=1, origenes=None):
    """Lee FCD (streaming) y escribe JSON compacto para TripsLayer."""
    t0, t1 = ventana
    trazas = defaultdict(lambda: {"path": [], "timestamps": [], "edges": []})
    with gzip.open(fcd) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "timestep":
                t = float(el.get("time"))
                if t0 <= t <= t1 and int(t) % paso == 0:
                    for v in list(el.findall("vehicle")) + list(el.findall("person")):
                        tr = trazas[v.get("id")]
                        tr["tipo"] = v.tag
                        tr["path"].append([round(float(v.get("x")), 6), round(float(v.get("y")), 6)])
                        tr["timestamps"].append(int(t))
                        ln = v.get("lane") or v.get("edge") or ""
                        tr["edges"].append(":" if ln.startswith(":") else ln.rsplit("_", 1)[0].split(".")[0])
                el.clear()
    # nudo real (trebol): los giros se dibujan sobre los ramales OSM (trebol.py, sumo_area.yaml)
    caso = salida.parent.name
    area = (yaml.safe_load(open(AQUI / "sumo_area.yaml", encoding="utf-8")) or {}).get(caso, {})
    if area.get("movimientos_visor"):
        import trebol
        for vid, tr in trazas.items():
            tr["id"] = vid
        print("Giros sobre ramales reales:", trebol.ajustar(list(trazas.values()), caso, area))
    out = []
    for vid, tr in trazas.items():
        if len(tr["path"]) < 2:
            continue
        origen = vid.split("_")[0] + "_" + vid.split("_")[1] if vid.startswith("O_") else vid
        out.append({"id": vid, "tipo": "peaton" if tr.get("tipo") == "person" else "vehiculo", "origen": origen, "path": tr["path"], "timestamps": tr["timestamps"]})
    json.dump({"t_inicio_s": t0, "t_fin_s": t1, "trips": out}, open(salida, "w"), separators=(",", ":"))
    # Copia en formato del visor (lista plana) -> visor/public/data/fcd_<nudo>_<esc>.json
    visor = salida.parents[3] / "visor" / "public" / "data"
    if visor.exists():
        esc = salida.stem.split("_", 1)[1]
        plano = [{"id": t["id"], "tipo": "peaton" if t["tipo"] == "peaton" else "auto",
                  "path": t["path"], "timestamps": t["timestamps"]} for t in out]
        json.dump(plano, open(visor / f"fcd_{caso}_{esc}.json", "w"), separators=(",", ":"))
    return len(out)


def fcd_a_teselas(fcd, caso, esc, paso=2):
    """Día completo: FCD -> una tesela por hora para la web, visor/public/data/fcd_dia/<caso>/<esc>/<HH>.min.json.
    Lee en streaming y vacía cada hora (un vehículo que cruza la hora queda partido en dos teselas).
    Tiempos en segundos desde las 00:00."""
    sys.path.insert(0, str(AQUI.parent))
    from gemelo.export_web import reduce_trips, codificar_tesela
    area = (yaml.safe_load(open(AQUI / "sumo_area.yaml", encoding="utf-8")) or {}).get(caso, {})
    dt_min = float(area.get("dt_teselas_s", 16))   # paso mínimo entre puntos para la web (giros se conservan)
    dest = AQUI.parent / "visor" / "public" / "data" / "fcd_dia" / caso / esc
    dest.mkdir(parents=True, exist_ok=True)
    resumen = {}

    def vaciar(h, trazas):
        if area.get("movimientos_visor"):
            import trebol
            for vid, tr in trazas.items():
                tr["id"] = vid
            trebol.ajustar(list(trazas.values()), caso, area)
        lista = [{"id": vid, "tipo": "peaton" if tr.get("tipo") == "person" else "vehiculo",
                  "path": tr["path"], "timestamps": tr["timestamps"]} for vid, tr in trazas.items() if len(tr["path"]) >= 2]
        red = reduce_trips(lista, dt_min)
        json.dump(codificar_tesela(red), open(dest / f"{h:02d}.min.json", "w"), separators=(",", ":"))
        resumen[f"{h:02d}"] = len(red)

    hora, trazas = 0, defaultdict(lambda: {"path": [], "timestamps": [], "edges": []})
    with gzip.open(fcd) as f:
        for _, el in ET.iterparse(f):
            if el.tag == "timestep":
                t = float(el.get("time"))
                h = int(t // 3600)
                if h != hora:
                    if h >= 24:
                        el.clear()
                        break
                    vaciar(hora, trazas)
                    hora, trazas = h, defaultdict(lambda: {"path": [], "timestamps": [], "edges": []})
                if int(t) % paso == 0:
                    for v in list(el.findall("vehicle")) + list(el.findall("person")):
                        tr = trazas[v.get("id")]
                        tr["tipo"] = v.tag
                        tr["path"].append([round(float(v.get("x")), 6), round(float(v.get("y")), 6)])
                        tr["timestamps"].append(int(t))
                        ln = v.get("lane") or v.get("edge") or ""
                        tr["edges"].append(":" if ln.startswith(":") else ln.rsplit("_", 1)[0].split(".")[0])
                el.clear()
    if trazas and hora < 24:
        vaciar(hora, trazas)
    for h in range(24):   # horas sin vehículos: tesela vacía, para que el visor no la pida en vano
        if not (dest / f"{h:02d}.min.json").exists():
            (dest / f"{h:02d}.min.json").write_text('{"o":[0,0],"v":[]}')
    return resumen


def kpis(out, esc, fin_punta_s, t_fin):
    ti = ET.parse(out / f"tripinfo_{esc}.xml").getroot()
    llegadas = [float(t.get("arrival")) for t in ti.iter("tripinfo")]
    perdida = [float(t.get("timeLoss")) for t in ti.iter("tripinfo")]
    esp_peaton = [float(w.get("timeLoss")) for w in ti.iter("walk")]
    espera_ins = [float(t.get("departDelay")) for t in ti.iter("tripinfo")]
    summ = {int(float(s.get("time"))): s.attrib for s in ET.parse(out / f"summary_{esc}.xml").getroot()}
    s_fp = summ.get(fin_punta_s) or summ[max(k for k in summ if k <= fin_punta_s)]
    filas = defaultdict(float)
    for d in ET.parse(out / f"queue_{esc}.xml").getroot().iter("data"):
        for lane in d.iter("lane"):
            e = lane.get("id").rsplit("_", 1)[0]
            if e.startswith(":"):
                continue  # lanes internas de nodo
            filas[e] = max(filas[e], float(lane.get("queueing_length", 0)))
    s_fin = summ[max(summ)]
    k = {
        "completados_fin_punta": sum(1 for x in llegadas if x <= fin_punta_s),
        "completados_total": len(llegadas),
        "pendientes_fin_punta": int(s_fp["loaded"]) - int(s_fp["arrived"]),
        "pendientes_fin_simulacion": int(s_fin["loaded"]) - int(s_fin["arrived"]),
        "insertados": int(s_fin["inserted"]),
        "cargados": int(s_fin["loaded"]),
        "demora_media_s": round(sum(perdida) / max(len(perdida), 1), 1),
        "espera_insercion_media_s": round(sum(espera_ins) / max(len(espera_ins), 1), 1),
        "peatones": len(esp_peaton),
        "demora_media_peaton_s": round(sum(esp_peaton) / max(len(esp_peaton), 1), 1),
        "fila_max_por_enlace_m": {e: round(v) for e, v in sorted(filas.items(), key=lambda x: -x[1]) if v > 0},
        "nota": "pendientes = cargados - llegados (incluye fila virtual en origen); fila = max queueing_length por pista cada 60 s",
    }
    json.dump(k, open(out / f"kpi_{esc}.json", "w"), indent=1, ensure_ascii=False)
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--escenario", default="actual")
    ap.add_argument("--fcd-prob", type=float, default=1.0, help="fraccion de vehiculos con FCD")
    ap.add_argument("--ventana", default="07:30-08:00", help="ventana HH:MM-HH:MM para trips JSON")
    ap.add_argument("--paso-trips", type=int, default=2, help="segundos entre puntos en trips JSON")
    ap.add_argument("--semilla", type=int, default=42)
    ap.add_argument("--gui", action="store_true")
    # Variantes de control de la propuesta sin editar el YAML (resultado de gemelo/robustez.py)
    ap.add_argument("--variante", help="nombre de salida (por defecto, el escenario)")
    ap.add_argument("--peso-aledana", type=float, help="reemplaza peso_aledana del max-pressure")
    ap.add_argument("--peso-mqn", type=float, help="peso propio de Manquehue norte (MQN_up, MQN_mid)")
    ap.add_argument("--verde-min", type=float, help="verde minimo (s) de los semaforos adaptativos")
    ap.add_argument("--red", help="archivo de red en salidas/<caso>/ (por defecto red_<esc> o red)")
    ap.add_argument("--dia", action="store_true", help="día completo 24 h; FCD en teselas por hora para el visor")
    a = ap.parse_args()
    cfg = cargar_config_dia(a.config, a.escenario) if a.dia else cargar_config(a.config)
    out = dir_salida(a.config)
    dem = cfg["demanda"]
    h0 = dem["hora_inicio"]
    fin_punta_s = dem["fin_punta_min"] * 60
    t_fin = (dem["fin_punta_min"] + dem["vaciado_min"]) * 60
    esc = dict(cfg["escenarios"][a.escenario])
    if a.peso_aledana is not None:
        esc["peso_aledana"] = a.peso_aledana
    if a.peso_mqn:
        esc["peso_enlace"] = {"MQN_up": a.peso_mqn, "MQN_mid": a.peso_mqn}
    if a.verde_min is not None:
        esc["verde_min_s"] = a.verde_min
    e = a.variante or (f"dia_{a.escenario}" if a.dia else a.escenario)    # nombre de las salidas
    red = out / (a.red or f"red_{a.escenario}.net.xml")
    if not red.exists():
        red = out / "red.net.xml"
    print("Red:", red.name)
    tls = out / f"tls_{e}.add.xml"
    semaforos.programa_yaml(cfg, red, tls)
    adaptativo = bool(esc.get("semaforos_adaptativos"))
    if esc.get("ramp_metering"):
        print("AVISO: ramp metering no implementado en SUMO (en el CTM no restringe; ver resultados/robustez.md)")
    cmd = ["sumo-gui" if a.gui else "sumo", "-n", str(red),
           "-r", str(out / f"demanda_{'dia_' if a.dia else ''}{a.escenario}.rou.xml"),
           "--begin", "0", "--end", str(t_fin), "--step-length", "0.5", "--seed", str(a.semilla),
           "--time-to-teleport", "300",           # SUPUESTO: teleporte tras 5 min bloqueado (evita gridlock artificial)
           "--fcd-output", str(out / f"fcd_{e}.xml.gz"), "--fcd-output.geo",
           "--device.fcd.period", "2" if a.dia else "1", "--device.fcd.probability", str(a.fcd_prob),
           "--fcd-output.attributes", "x,y,speed,lane",
           "--tripinfo-output", str(out / f"tripinfo_{e}.xml"),
           "--summary-output", str(out / f"summary_{e}.xml"), "--summary-output.period", "60",
           "--queue-output", str(out / f"queue_{e}.xml"), "--queue-output.period", "60",
           "--statistic-output", str(out / f"estadisticas_{e}.xml"),
           "--no-step-log", "--duration-log.statistics"]
    # edgeData cada 5 min (para comparar con CTM)
    add = out / ("medidas_edge.add.xml" if e == "actual" else f"medidas_edge_{e}.add.xml")
    add.write_text(f'<additional><edgeData id="ed5" period="300" file="edgedata_{e}.xml"/></additional>')
    cmd += ["-a", f"{tls},{add}"]
    print(" ".join(cmd))
    if adaptativo:
        import os, sys
        sys.path.append(os.path.join(os.environ.get("SUMO_HOME", ""), "tools"))   # traci viene con SUMO
        import traci
        traci.start(cmd)
        mp = semaforos.MaxPressure(traci, cfg, esc, red)
        while traci.simulation.getTime() < t_fin:
            mp.paso(traci.simulation.getTime())
            traci.simulationStep()
        traci.close()
        json.dump(mp.historial, open(out / f"verdes_{e}.json", "w"), separators=(",", ":"))
        print("Max-pressure:", len(mp.historial), "reprogramaciones")
    else:
        subprocess.run(cmd, check=True, cwd=out)
    if a.dia:
        print("Teselas FCD por hora:", fcd_a_teselas(out / f"fcd_{e}.xml.gz", nombre_caso(a.config), a.escenario))
        (out / f"fcd_{e}.xml.gz").unlink()   # crudo de 24 h: pesado, se regenera
        print(json.dumps(kpis(out, e, fin_punta_s, t_fin), indent=1, ensure_ascii=False))
        return
    v0, v1 = a.ventana.split("-")
    n = fcd_a_trips(out / f"fcd_{e}.xml.gz", (hhmm_a_s(v0, h0), hhmm_a_s(v1, h0)),
                    out / f"trips_{e}.json", a.paso_trips)
    print("Trips JSON:", n, "vehiculos")
    print(json.dumps(kpis(out, e, fin_punta_s, t_fin), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
