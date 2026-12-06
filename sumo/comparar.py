"""Paso 5: compara SUMO actual vs propuesta (misma demanda, rutas y semilla).

Uso: python comparar.py --config ../configs/kennedy_manquehue.yaml [--escenarios actual,propuesta]
Lee edgedata_/tripinfo_/queue_/summary_<esc>.xml de salidas/<caso>/ y escribe:
  comparacion_sumo.json   KPIs por escenario, por enlace y prueba de no traslado
  comparacion_sumo.md     tabla resumen
Demora por enlace = timeLoss de edgedata (veh-h). Demora en origen = departDelay de tripinfo
(fila virtual antes de entrar a la red). La prueba de no traslado usa las tolerancias del YAML
(prueba_desplazamiento) sobre los enlaces aledana: true y los origenes locales.
"""
import argparse, json
import xml.etree.ElementTree as ET
from collections import defaultdict
from comun import cargar_config, dir_salida


def base(e):
    return e.split(".")[0]


def kpis(out, cfg, esc):
    dem = cfg["demanda"]
    fin_punta = dem["fin_punta_min"] * 60
    demora = defaultdict(float)
    for ed in ET.parse(out / f"edgedata_{esc}.xml").getroot().iter("edge"):
        if not ed.get("id").startswith(":"):
            demora[base(ed.get("id"))] += float(ed.get("timeLoss", 0)) / 3600
    fila = defaultdict(float)
    for ln in ET.parse(out / f"queue_{esc}.xml").getroot().iter("lane"):
        if not ln.get("id").startswith(":"):
            e = base(ln.get("id").rsplit("_", 1)[0])
            fila[e] = max(fila[e], float(ln.get("queueing_length", 0)))
    espera_origen = defaultdict(float)
    llegadas, perdida = [], 0.0
    for t in ET.parse(out / f"tripinfo_{esc}.xml").getroot().iter("tripinfo"):
        o = "_".join(t.get("id").split("_")[:2])
        espera_origen[o] += float(t.get("departDelay")) / 3600
        perdida += float(t.get("timeLoss")) / 3600
        llegadas.append(float(t.get("arrival")))
    summ = ET.parse(out / f"summary_{esc}.xml").getroot()
    s_fin = list(summ)[-1]
    s_fp = max((s for s in summ if float(s.get("time")) <= fin_punta), key=lambda s: float(s.get("time")))
    en_sistema = sum((int(s.get("running")) + int(s.get("waiting"))) * 60 for s in summ) / 3600
    enlaces = {e: {"demora_vehh": round(demora.get(e, 0.0), 1), "fila_max_m": round(fila.get(e, 0.0)),
                   "aledana": bool(d.get("aledana"))} for e, d in cfg["enlaces"].items()}
    origenes = {o: {"demora_vehh": round(v, 1),
                    "aledana": o not in cfg["origenes"] or cfg["origenes"][o].get("grupo") == "local"}
                for o, v in sorted(espera_origen.items())}
    return {
        "escenario": esc,
        "cargados": int(s_fin.get("loaded")),
        "completados_fin_punta": sum(1 for x in llegadas if x <= fin_punta),
        "pendientes_fin_punta": int(s_fp.get("loaded")) - int(s_fp.get("arrived")),
        "pendientes_fin_simulacion": int(s_fin.get("loaded")) - int(s_fin.get("arrived")),
        "veh_h_en_sistema": round(en_sistema),
        "demora_red_vehh": round(perdida),
        "demora_origen_vehh": round(sum(espera_origen.values())),
        "demora_total_vehh": round(perdida + sum(espera_origen.values())),
        "enlaces": enlaces, "origenes": origenes,
    }


def prueba(cfg, b, p):
    tol = cfg.get("prueba_desplazamiento", {})
    rel, ab, tm = tol.get("tolerancia_rel", 0.05), tol.get("tolerancia_vehh", 5.0), tol.get("tolerancia_fila_m", 50.0)
    filas = []
    for tipo in ["enlaces", "origenes"]:
        for e, d in p[tipo].items():
            if not d["aledana"]:
                continue
            db = b[tipo].get(e, {"demora_vehh": 0.0, "fila_max_m": 0})
            dd = d["demora_vehh"] - db["demora_vehh"]
            dq = d.get("fila_max_m", 0) - db.get("fila_max_m", 0)
            filas.append({"id": e, "demora_base_vehh": db["demora_vehh"], "demora_prop_vehh": d["demora_vehh"],
                          "delta_vehh": round(dd, 1), "delta_fila_m": dq,
                          "cumple": dd <= max(rel * db["demora_vehh"], ab) and dq <= tm})
    return filas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--escenarios", default="actual,propuesta")
    a = ap.parse_args()
    cfg = cargar_config(a.config)
    out = dir_salida(a.config)
    escs = a.escenarios.split(",")
    res = {e: kpis(out, cfg, e) for e in escs}
    b = res[escs[0]]
    for e in escs[1:]:
        pr = prueba(cfg, b, res[e])
        res[e]["prueba_no_traslado"] = pr
        res[e]["no_traslada"] = all(r["cumple"] for r in pr)
        res[e]["delta_demora_total_pct"] = round(100 * (res[e]["demora_total_vehh"] / b["demora_total_vehh"] - 1), 1)
    json.dump(res, open(out / "comparacion_sumo.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    L = [f"# SUMO {out.name}: " + " vs ".join(escs), "",
         "| KPI | " + " | ".join(escs) + " |", "|---|" + "---|" * len(escs)]
    for k in ["cargados", "completados_fin_punta", "pendientes_fin_punta", "pendientes_fin_simulacion",
              "demora_red_vehh", "demora_origen_vehh", "demora_total_vehh", "veh_h_en_sistema"]:
        L.append(f"| {k} | " + " | ".join(str(res[e][k]) for e in escs) + " |")
    L += ["", "Demora por enlace y origen (veh-h) y fila máx (m):", "",
          "| Elemento | aledaña | " + " | ".join(escs) + " |", "|---|---|" + "---|" * len(escs)]
    for tipo in ["enlaces", "origenes"]:
        for el in b[tipo]:
            cel = []
            for e in escs:
                d = res[e][tipo].get(el, {})
                cel.append(f"{d.get('demora_vehh', 0)}" + (f" / {d['fila_max_m']} m" if "fila_max_m" in d else ""))
            L.append(f"| {el} | {'sí' if b[tipo][el]['aledana'] else 'no'} | " + " | ".join(cel) + " |")
    for e in escs[1:]:
        malas = [r["id"] for r in res[e]["prueba_no_traslado"] if not r["cumple"]]
        L += ["", f"**{e}**: delta demora total {res[e]['delta_demora_total_pct']:+.1f} %; "
              + ("no traslada taco." if not malas else f"traslada taco a: {', '.join(malas)}.")]
    (out / "comparacion_sumo.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
