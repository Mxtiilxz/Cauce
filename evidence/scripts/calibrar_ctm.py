"""O3: calibración del CTM de Kennedy x Manquehue contra velocidades observadas (Mapbox).

Compara, por enlace del CTM y franja de 15 min de la punta AM, la velocidad simulada
(VKT/VHT del enlace) con la velocidad típica observada de los tramos OSM equivalentes
(promedio lun-vie, semana 5-11 oct 2026, `evidence/data/case2.json`).

No modifica el YAML ni el motor: los valores alternativos se aplican en memoria
(misma ruta con puntos que `gemelo.sensibilidad`).

Uso (desde la raíz del repo):
  python evidence/scripts/calibrar_ctm.py --out resultados/qc_oscar/calibracion \
      --param origenes.O_K.punta_vehh=3600,4000,4400,4800 --escenarios semaforos,propuesta --mc 10

Valores con comas (listas o dicts YAML) se separan con ';' en vez de ','.

Salidas en --out:
  velocidades_observadas.csv   franja x enlace, km/h y razón v/v_libre observada
  velocidades_ctm.csv.gz       franja x enlace x combinación, km/h y razón v/v_libre del CTM
  error.csv                    error por combinación (global y por grupo de enlaces)
"""
import argparse, copy, itertools, json, os, sys

import numpy as np
import pandas as pd
import yaml

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from gemelo.engine import Network  # noqa: E402
from gemelo.report import displacement_test  # noqa: E402
from gemelo.scenario import build_scenario, load_config, run  # noqa: E402
from gemelo.sensibilidad import _set  # noqa: E402

# Enlace del CTM -> tramos OSM observados en el mismo sentido de circulación.
# Kennedy al poniente; el CTM es un diamante esquemático, la vía real tiene expresa
# + calzadas laterales, por lo que R_off / R_on se aproximan con el recorrido por la
# lateral (ver `evidence/data/case2.json`, movimientos KE->MS y MN->KW).
MAPEO = {
    "K_up":    ["c2-s045", "c2-s020", "c2-s058"],
    "K_mid":   ["c2-s059"],
    "K_dn":    ["c2-s060", "c2-s061", "c2-s053"],
    "R_off":   ["c2-s062", "c2-s021", "c2-s041", "c2-s044"],
    "R_on":    ["c2-s011", "c2-s012", "c2-s049"],
    "MQS_up":  ["c2-s023", "c2-s024", "c2-s025", "c2-s055"],
    "MQS_mid": ["c2-s005"],
    "MQS_out": ["c2-s014", "c2-s026", "c2-s027", "c2-s028"],
    "MQN_up":  ["c2-s064", "c2-s065", "c2-s066", "c2-s050"],
    "MQN_mid": ["c2-s019"],
    "MQN_out": ["c2-s034", "c2-s000", "c2-s001"],
}
GRUPOS = {
    "kennedy": ["K_up", "K_mid", "K_dn"],
    "manquehue_sur": ["MQS_up", "MQS_mid", "MQS_out"],
    "manquehue_norte": ["MQN_up", "MQN_mid", "MQN_out"],
    "ramales": ["R_off", "R_on"],
}
DIAS_HABILES = range(5)   # lun 5 a vie 9 oct 2026
FRANJAS_DIA = 96


def observadas(cfg, case_json):
    """Velocidad observada por enlace y franja (media de días hábiles, media armónica por largo)."""
    d = json.load(open(case_json))
    largo = {f["properties"]["id"]: f["properties"]["length_m"] for f in d["features"]}
    mb = d["mb"]
    dem = cfg["demanda"]
    b0 = int(round(dem["hora_inicio"] * 60 / dem["intervalo_min"]))
    nb = len(dem["forma"])
    filas = []
    for lid, tramos in MAPEO.items():
        tot = sum(largo[s] for s in tramos)
        v_libre = tot / sum(largo[s] / mb[s]["ff"] for s in tramos)
        for b in range(nb):
            vs = [tot / sum(largo[s] / mb[s]["kmh"][dia * FRANJAS_DIA + b0 + b] for s in tramos)
                  for dia in DIAS_HABILES]
            filas.append({"franja": b, "hora": _hora(cfg, b), "enlace": lid,
                          "kmh_obs": float(np.mean(vs)), "kmh_obs_min": float(np.min(vs)),
                          "kmh_obs_max": float(np.max(vs)), "v_libre_obs": v_libre,
                          "razon_obs": float(np.mean(vs)) / v_libre, "largo_obs_m": tot})
    return pd.DataFrame(filas)


def _hora(cfg, b):
    dem = cfg["demanda"]
    m = int(round(dem["hora_inicio"] * 60 + b * dem["intervalo_min"]))
    return f"{m // 60:02d}:{m % 60:02d}"


def velocidades_ctm(cfg, escenario="actual", dt=5.0):
    """Velocidad del CTM por enlace y franja: VKT/VHT acumulados en la franja."""
    sc = build_scenario(cfg, escenario, None)
    net = Network(cfg, sc, dt=dt)
    dem = cfg["demanda"]
    bin_s = dem["intervalo_min"] * 60
    nb = len(dem["forma"])
    prev = {lid: (L.vht, L.fft) for lid, L in net.links.items()}
    acc = {lid: np.zeros((nb, 2)) for lid in net.links}  # [vkt_m, vht_s]
    buf = {oid: np.zeros(nb) for oid in net.sources}
    while net.t < nb * bin_s - 1e-9:
        b = int(net.t // bin_s)
        net.step()
        for lid, L in net.links.items():
            vht0, fft0 = prev[lid]
            acc[lid][b, 0] += (L.fft - fft0) * L.vf     # fft = sum(salida * Lc / vf)
            acc[lid][b, 1] += L.vht - vht0
            prev[lid] = (L.vht, L.fft)
        for oid, s in net.sources.items():
            buf[oid][b] = max(buf[oid][b], s["buffer"])
    filas = []
    for lid, L in net.links.items():
        vf_kmh = L.vf * 3.6
        for b in range(nb):
            vkt, vht = acc[lid][b]
            kmh = vkt / vht * 3.6 if vht > 1e-6 else vf_kmh
            filas.append({"franja": b, "hora": _hora(cfg, b), "enlace": lid,
                          "kmh_ctm": kmh, "v_libre_ctm": vf_kmh, "razon_ctm": kmh / vf_kmh})
    df = pd.DataFrame(filas)
    cola = pd.DataFrame({f"cola_origen_max_veh_{o}": v for o, v in buf.items()})
    cola["franja"] = range(nb)
    return df, cola


def con_espera(cfg, ctm):
    """Suma a cada acceso semaforizado la espera en rojo de Webster por franja (gemelo/espera_semaforo.py):
    v' = L / (L/v + d1). Es lo que hace parametros.espera_semaforo: true en las cifras del gemelo."""
    from gemelo import espera_semaforo as es
    r = es.correr(cfg, "actual")
    net, esp = r["net"], es.espera_por_acceso(r)
    ctm = ctm.copy()
    for lid, serie in esp.items():
        L = cfg["enlaces"][lid]["largo_m"]
        for b in range(len(cfg["demanda"]["forma"])):
            veh = net.reg_out[b + 1][lid] - net.reg_out[b][lid]
            if veh <= 0:
                continue
            m = (ctm.enlace == lid) & (ctm.franja == b)
            v = ctm.loc[m, "kmh_ctm"].iloc[0] / 3.6
            v2 = L / (L / v + serie[b] * 3600 / veh) * 3.6
            ctm.loc[m, "kmh_ctm"] = v2
            ctm.loc[m, "razon_ctm"] = v2 / ctm.loc[m, "v_libre_ctm"].iloc[0]
    return ctm


def error(comp):
    """Errores de la razón v/v_libre (adimensional) y de la velocidad (km/h)."""
    out = {}
    e = comp["razon_ctm"] - comp["razon_obs"]
    out["rmse_razon"] = float(np.sqrt((e ** 2).mean()))
    out["sesgo_razon"] = float(e.mean())
    out["rmse_kmh"] = float(np.sqrt(((comp["kmh_ctm"] - comp["kmh_obs"]) ** 2).mean()))
    for g, ls in GRUPOS.items():
        c = comp[comp["enlace"].isin(ls)]
        eg = c["razon_ctm"] - c["razon_obs"]
        out[f"rmse_razon_{g}"] = float(np.sqrt((eg ** 2).mean()))
        out[f"sesgo_razon_{g}"] = float(eg.mean())
    # franjas de 15 min x enlace donde el CTM y lo observado discrepan en el régimen:
    # "fantasma" = el CTM tiene taco fuerte que no se observa; "faltante" = al revés
    out["franjas_taco_fantasma"] = int(((comp["razon_ctm"] < 0.35) & (comp["razon_obs"] > 0.55)).sum())
    out["franjas_taco_faltante"] = int(((comp["razon_ctm"] > 0.9) & (comp["razon_obs"] < 0.6)).sum())
    k = comp[comp["enlace"].isin(GRUPOS["kennedy"] + GRUPOS["ramales"])]
    out["fantasma_kennedy_ramales"] = int(((k["razon_ctm"] < 0.35) & (k["razon_obs"] > 0.55)).sum())
    # franja de velocidad mínima en Manquehue sur (la observada es 08:30)
    c = comp[comp["enlace"] == "MQS_mid"]
    out["hora_min_MQS_mid_ctm"] = c.loc[c["razon_ctm"].idxmin(), "hora"]
    out["hora_min_MQS_mid_obs"] = c.loc[c["razon_obs"].idxmin(), "hora"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(RAIZ, "configs", "kennedy_manquehue.yaml"))
    ap.add_argument("--evidencia", default=os.path.join(RAIZ, "evidence", "data", "case2.json"))
    ap.add_argument("--param", action="append", default=[], help="ruta.en.yaml=v1,v2,v3")
    ap.add_argument("--escenarios", default="",
                    help="además, correr estos escenarios vs actual (p. ej. semaforos,propuesta)")
    ap.add_argument("--mc", type=int, default=0,
                    help="réplicas Monte Carlo de los escenarios (requiere --escenarios)")
    ap.add_argument("--espera", action="store_true",
                    help="sumar la espera en rojo de Webster a los accesos semaforizados (resultados/precision_modelo.md)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    base = load_config(a.config)
    obs = observadas(base, a.evidencia)
    grid = []
    for p in a.param:
        ruta, vals = p.split("=", 1)
        if ";" in vals:
            partes = vals.split(";")
        elif vals.strip()[:1] in "[{":
            partes = [vals]          # una sola lista/dict YAML
        else:
            partes = vals.split(",")
        grid.append([(ruta, yaml.safe_load(v)) for v in partes])
    combos = list(itertools.product(*grid)) if grid else [()]

    os.makedirs(a.out, exist_ok=True)
    obs.to_csv(os.path.join(a.out, "velocidades_observadas.csv"), index=False)
    todas, errores = [], []
    for combo in combos:
        cfg = copy.deepcopy(base)
        for ruta, v in combo:
            _set(cfg, ruta, v)
        tag = {ruta: (json.dumps(v) if isinstance(v, (list, dict)) else v) for ruta, v in combo}
        ctm, cola = velocidades_ctm(cfg)
        if a.espera:
            ctm = con_espera(cfg, ctm)
        comp = ctm.merge(obs, on=["franja", "hora", "enlace"])
        for k, v in tag.items():
            comp[k] = v
        todas.append(comp)
        fila = {**tag, **error(comp),
                "cola_origen_max_veh_O_K": float(cola["cola_origen_max_veh_O_K"].max())}
        if a.escenarios:
            res = {n: run(cfg, n) for n in ["actual"] + a.escenarios.split(",")}
            base_d = res["actual"]["summary"]["demora_total_vehh"]
            fila["demora_actual_vehh"] = base_d
            for n in a.escenarios.split(","):
                s = res[n]["summary"]
                prueba = displacement_test(cfg, res["actual"], res[n])
                fila[f"demora_{n}_vehh"] = s["demora_total_vehh"]
                fila[f"delta_{n}_pct"] = 100 * (s["demora_total_vehh"] / base_d - 1)
                fila[f"no_desplaza_{n}"] = all(r["cumple"] for r in prueba) if prueba else None
            if a.mc:
                deltas = {n: [] for n in a.escenarios.split(",")}
                pasa = {n: 0 for n in a.escenarios.split(",")}
                for k in range(a.mc):
                    rr = {n: run(cfg, n, seed=1000 + k) for n in ["actual"] + a.escenarios.split(",")}
                    d0 = rr["actual"]["summary"]["demora_total_vehh"]
                    for n in deltas:
                        deltas[n].append(100 * (rr[n]["summary"]["demora_total_vehh"] / d0 - 1))
                        pr = displacement_test(cfg, rr["actual"], rr[n])
                        pasa[n] += int(all(r["cumple"] for r in pr) if pr else 1)
                for n in deltas:
                    fila[f"mc_delta_{n}_pct_mediana"] = float(np.median(deltas[n]))
                    fila[f"mc_delta_{n}_pct_p10"] = float(np.percentile(deltas[n], 10))
                    fila[f"mc_delta_{n}_pct_p90"] = float(np.percentile(deltas[n], 90))
                    fila[f"mc_no_desplaza_{n}"] = f"{pasa[n]}/{a.mc}"
        errores.append(fila)
        print("listo:", tag or "base", f"rmse_razon={errores[-1]['rmse_razon']:.3f}")
    pd.concat(todas).round(4).to_csv(os.path.join(a.out, "velocidades_ctm.csv.gz"), index=False)
    err = pd.DataFrame(errores).sort_values("rmse_razon")
    err.to_csv(os.path.join(a.out, "error.csv"), index=False)
    print(err.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
