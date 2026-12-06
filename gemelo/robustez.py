"""Robustez de la propuesta (tareas B2 + B6): mapa "funciona / no funciona".

Cruza una grilla de INCERTIDUMBRE (parametros que no controlamos y no estan
calibrados: caida de capacidad, demanda de Kennedy, punta escolar) con una grilla
de CONTROL (lo que si podemos ajustar en la propuesta: peso_aledana del
max-pressure, ensanche de la salida y verde minimo). Para cada control cuenta en que
fraccion de la incertidumbre la propuesta funciona; la "robusta" es la que funciona
en mas puntos (desempate: menos traslado, mejor peor caso).

Clasificacion de cada punto (propuesta vs actual con la MISMA demanda):
  funciona   : pasa la prueba de no traslado y baja la demora total >= umbral (5 %)
  neutra     : pasa la prueba pero la demora baja menos del umbral o sube
  traslada   : no pasa la prueba de no traslado (sube demora o fila en calles vecinas)

Uso (desde la raiz del repo):
  python -m gemelo.robustez configs/kennedy_manquehue.yaml --out resultados/robustez
  python -m gemelo.robustez configs/kennedy_manquehue.yaml --rapido   # grilla chica
  python -m gemelo.robustez configs/kennedy_manquehue.yaml --grilla o3 --out resultados/robustez_o3/kennedy_manquehue
    (grilla centrada en el mejor ajuste O3 de Oscar; suma verde 35 s, metering, bahia y escalonamiento)
No modifica el YAML. Corre en paralelo (un proceso por punto de incertidumbre).
"""
import argparse, copy, itertools, os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .scenario import load_config, run
from .report import displacement_test

# Grillas por defecto. Rangos de incertidumbre: docs/VALIDACION_METRICAS.md, QC de Benjamin
# y calibracion O3 de Oscar (resultados/qc_oscar/calibracion.md):
#  - O_K 4.400-5.200: las velocidades observadas no respaldan bajar a 4.000.
#  - giro_R_off: fraccion de Kennedy que sale a Manquehue. 0,10 es el mejor ajuste O3
#    (la salida no tiene fila en lo observado); 0,20 es el YAML.
#  - forma: "base" = YAML; "corrida" = punta general y escolar 2 franjas mas tarde (O3).
INCERT = {
    "caida_cap": [0.0, 0.08, 0.15],
    "O_K": [4400, 4800, 5200],
    "giro_R_off": [0.10, 0.15, 0.20],
    "forma": ["base", "corrida"],
    "O_ESC": [300, 600, 1000],
}
FORMA_CORRIDA = [0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70]
FORMA_ESC_CORRIDA = [0.05, 0.05, 0.10, 0.30, 0.70, 1.00, 1.00, 0.80, 0.30, 0.10, 0.05, 0.05]
# Controles: peso_aledana del max-pressure, peso propio de Manquehue norte (MQN_up y MQN_mid;
# 0 = igual a peso_aledana), ensanche de la salida Kennedy->Manquehue (cap_mult de R_off) y
# verde minimo de los semaforos adaptativos. El metering (dens_obj, r_min) no se barre:
# en el CTM no restringe (misma demora con y sin metering).
CONTROL = {
    "peso_aledana": [1.5, 2.0, 2.5, 3.0, 3.5],
    "peso_MQN": [0, 4.0, 6.0, 8.0],
    "ensanche_R_off": [1.0, 2.0],
    "verde_min_s": [15, 25],
}
RAPIDO = ({"caida_cap": [0.08], "O_K": [4400, 4800], "giro_R_off": [0.10, 0.20], "forma": ["corrida"],
           "O_ESC": [600]},
          {"peso_aledana": [2.5], "peso_MQN": [0, 4.0], "ensanche_R_off": [1.0, 2.0], "verde_min_s": [15, 25]})
# Grilla "o3" (B2 sobre el mejor ajuste de Oscar, resultados/qc_oscar.md): forma corrida fija,
# salida 0,10-0,15, Kennedy 4.400-4.800, apoderados 165-1.058 (MINEDUC). Controles orientados a
# Manquehue sur en la punta escolar: prioridad a Manquehue en max-pressure, bahia, escalonamiento;
# metering on/off; sin ensanche (queda para la punta PM).
INCERT_O3 = {
    "caida_cap": [0.0, 0.08, 0.15],
    "O_K": [4400, 4800],
    "giro_R_off": [0.10, 0.15],
    "forma": ["corrida"],
    "O_ESC": [165, 484, 1058],
}
CONTROL_O3 = {
    "peso_aledana": [1.0, 2.5, 4.0],
    "peso_MQN": [0, 4.0, 8.0],
    "ensanche_R_off": [1.0],
    "verde_min_s": [15, 25, 35],
    "metering": [0, 1],
    "bahia": [0, 1],
    "escalonamiento": [0.0, 0.3],
}
GRILLAS = {"base": (INCERT, CONTROL), "o3": (INCERT_O3, CONTROL_O3)}
UMBRAL_MEJORA_PCT = -5.0
ESC_PROP = "propuesta"
# Punto de incertidumbre que se muestra en el mapa como "mejor ajuste O3"
AJUSTE_O3 = {"caida_cap": 0.08, "forma": "corrida"}


def _cfg_incert(base, u):
    cfg = copy.deepcopy(base)
    cfg["parametros"]["caida_cap"] = u["caida_cap"]
    cfg["origenes"]["O_K"]["punta_vehh"] = u["O_K"]
    cfg["origenes"]["O_ESC"]["punta_vehh"] = u["O_ESC"]
    cfg["nodos"]["N1"]["giros"]["K_up"] = {"K_mid": round(1 - u["giro_R_off"], 3), "R_off": u["giro_R_off"]}
    if u["forma"] == "corrida":
        cfg["demanda"]["forma"] = list(FORMA_CORRIDA)
        cfg["origenes"]["O_ESC"]["forma"] = list(FORMA_ESC_CORRIDA)
    return cfg


def _cfg_control(cfg, c):
    cfg = copy.copy(cfg)
    cfg["escenarios"] = dict(cfg["escenarios"])
    sc = copy.deepcopy(cfg["escenarios"][ESC_PROP])   # copia propia: el YAML comparte el ancla &metering
    sc["peso_aledana"] = c["peso_aledana"]
    if c.get("peso_MQN"):
        sc["peso_enlace"] = {"MQN_up": c["peso_MQN"], "MQN_mid": c["peso_MQN"]}
    else:
        sc.pop("peso_enlace", None)
    sc["cap_mult"] = {**sc.get("cap_mult", {}), "R_off": c["ensanche_R_off"]}
    if "metering" in c and not c["metering"]:
        sc["ramp_metering"] = {}
    if "bahia" in c and not c["bahia"]:
        sc["anular_restricciones"] = [r for r in sc.get("anular_restricciones", []) if r != "zona_escolar"]
    if c.get("escalonamiento"):
        # entrada escalonada: parte de los apoderados de la punta escolar (2 franjas de mayor
        # demanda de O_ESC) se mueve a las franjas vecinas; misma demanda diaria (complemento)
        f = cfg["origenes"]["O_ESC"].get("forma") or cfg["demanda"]["forma"]
        top = sorted(range(len(f)), key=lambda i: -f[i])[:2]
        lo, hi = min(top), max(top)
        sc["escalonamiento"] = {"origenes": ["O_ESC"], "bins_punta": sorted(top),
                                "bins_hombro": [max(0, lo - 2), min(len(f) - 1, hi + 2)],
                                "fraccion_traslado": c["escalonamiento"], "fraccion_cambio_modal": 0.0}
    else:
        sc.pop("escalonamiento", None)
    cfg["escenarios"][ESC_PROP] = sc
    cfg["nodos"] = copy.deepcopy(cfg["nodos"])
    for nid in sc.get("semaforos_adaptativos", []):   # verde minimo solo pesa en semaforos adaptativos
        cfg["nodos"][nid]["semaforo"]["verde_min_s"] = c["verde_min_s"]
    return cfg


def _clasificar(pasa, delta):
    if not pasa:
        return "traslada"
    return "funciona" if delta <= UMBRAL_MEJORA_PCT else "neutra"


def _punto(args):
    """Corre actual, semaforos y cada control para un punto de incertidumbre."""
    base, u, controles = args
    cfg = _cfg_incert(base, u)
    act = run(cfg, "actual")
    d_act = act["summary"]["demora_total_vehh"]
    filas = []

    def fila(nombre, cfg_i, res, c):
        dt = displacement_test(cfg_i, act, res)
        pasa = all(r["cumple"] for r in dt)
        delta = 100 * (res["summary"]["demora_total_vehh"] / d_act - 1)
        peor = max(dt, key=lambda r: r["delta_vehh"]) if dt else None
        return {**u, **c, "escenario": nombre,
                "demora_actual_vehh": d_act,
                "demora_vehh": res["summary"]["demora_total_vehh"],
                "delta_pct": delta,
                "delta_aledanas_vehh": res["summary"]["demora_aledanas_vehh"] - act["summary"]["demora_aledanas_vehh"],
                "peor_calle": peor["id"] if peor else None,
                "peor_delta_fila_m": max((r["delta_fila_m"] for r in dt), default=0.0),
                "pendientes_punta": res["summary"]["pendientes_punta"],
                "pendientes_punta_actual": act["summary"]["pendientes_punta"],
                "no_traslada": pasa, "clase": _clasificar(pasa, delta)}

    if "semaforos" in cfg["escenarios"]:
        filas.append(fila("semaforos", cfg, run(cfg, "semaforos"), {}))
    # la propuesta tal como esta en el YAML, como referencia
    filas.append(fila("propuesta_yaml", cfg, run(cfg, ESC_PROP), {}))
    for c in controles:
        cfg_c = _cfg_control(cfg, c)
        filas.append(fila(ESC_PROP, cfg_c, run(cfg_c, ESC_PROP), c))
    return filas


def _mapas(df, ctrl_sel, ctrl_base, out, fijo=AJUSTE_O3, filas="giro_R_off", cols="O_K", paneles="O_ESC"):
    """Heatmaps filas x cols por cada valor de 'paneles', con 'fijo' constante,
    para la propuesta del YAML y la robusta."""
    colores = {"funciona": 0, "neutra": 1, "traslada": 2}
    cmap = matplotlib.colors.ListedColormap(["#2e7d32", "#f9a825", "#c62828"])
    def fij(d):
        for k, v in fijo.items():
            d = d[d[k] == v]
        return d
    base = fij(df[df["escenario"] == ESC_PROP])
    pan_vals = sorted(base[paneles].unique())
    configs = [("Propuesta del YAML", None), ("Propuesta robusta", ctrl_sel)]
    fig, axes = plt.subplots(len(configs), len(pan_vals), figsize=(3.2 * len(pan_vals), 3.2 * len(configs)),
                             squeeze=False)
    for i, (titulo, c) in enumerate(configs):
        sub = base if c is not None else fij(df[df["escenario"] == "propuesta_yaml"])
        for k, v in (c or {}).items():
            sub = sub[np.isclose(sub[k], v)]
        for j, e in enumerate(pan_vals):
            s = sub[sub[paneles] == e]
            piv = s.pivot(index=filas, columns=cols, values="clase").sort_index(ascending=False)
            dl = s.pivot(index=filas, columns=cols, values="delta_pct").sort_index(ascending=False)
            ax = axes[i][j]
            ax.imshow(piv.replace(colores).values.astype(float), cmap=cmap, vmin=0, vmax=2, aspect="auto")
            for a in range(piv.shape[0]):
                for b in range(piv.shape[1]):
                    ax.text(b, a, f"{dl.values[a, b]:+.0f}%", ha="center", va="center", fontsize=8, color="white")
            ax.set_xticks(range(piv.shape[1]), [str(int(x)) for x in piv.columns], fontsize=7)
            ax.set_yticks(range(piv.shape[0]), [f"{x:.2f}" for x in piv.index], fontsize=7)
            if i == len(configs) - 1:
                ax.set_xlabel("Demanda Kennedy (veh/h)", fontsize=8)
            if j == 0:
                ax.set_ylabel(f"{titulo}\nfracción Kennedy→Manquehue", fontsize=8)
            ax.set_title(f"punta escolar {int(e)} veh/h", fontsize=8)
    txt_f = ", ".join(f"{k}={v}" for k, v in fijo.items())
    txt = ", ".join(f"{k}={v:g}" for k, v in ctrl_sel.items())
    fig.suptitle(f"Verde: funciona (demora ≤{UMBRAL_MEJORA_PCT:.0f} % y sin traslado). Amarillo: neutra. "
                 f"Rojo: traslada taco.\nFijo: {txt_f}. Robusta: {txt}", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    p = os.path.join(out, "mapa_robustez.png")
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--out", default="resultados/robustez")
    ap.add_argument("--rapido", action="store_true", help="grilla chica para probar")
    ap.add_argument("--grilla", choices=list(GRILLAS), default="base",
                    help="base = barrido de PR 8; o3 = mejor ajuste de Oscar con medidas de Manquehue sur")
    ap.add_argument("--procesos", type=int, default=None)
    a = ap.parse_args()

    incert, control = RAPIDO if a.rapido else GRILLAS[a.grilla]
    base = load_config(a.config)
    pm = base["escenarios"][ESC_PROP]
    t_ad = pm.get("semaforos_adaptativos", [])
    pe = pm.get("peso_enlace") or {}
    ctrl_base = {"peso_aledana": pm.get("peso_aledana", 1.0),
                 "peso_MQN": pe.get("MQN_up", 0),
                 "ensanche_R_off": pm.get("cap_mult", {}).get("R_off", 1.0),
                 "verde_min_s": base["nodos"][t_ad[0]]["semaforo"].get("verde_min_s", 12) if t_ad else 12}

    puntos = [dict(zip(incert, v)) for v in itertools.product(*incert.values())]
    controles = [dict(zip(control, v)) for v in itertools.product(*control.values())]
    print(f"{len(puntos)} puntos de incertidumbre x {len(controles)} controles "
          f"= {len(puntos) * (len(controles) + 3)} corridas")
    filas = []
    with ProcessPoolExecutor(max_workers=a.procesos) as ex:
        for k, f in enumerate(ex.map(_punto, [(base, u, controles) for u in puntos])):
            filas += f
            if (k + 1) % 10 == 0:
                print(f"  {k + 1}/{len(puntos)}")
    df = pd.DataFrame(filas)
    os.makedirs(a.out, exist_ok=True)
    df.round(3).to_csv(os.path.join(a.out, "robustez.csv"), index=False)

    # resumen por control: en que fraccion de la incertidumbre funciona
    ctrl_cols = list(control)
    prop = df[df["escenario"] == ESC_PROP]
    res = prop.groupby(ctrl_cols).agg(
        n=("clase", "size"),
        funciona=("clase", lambda s: (s == "funciona").mean()),
        no_traslada=("no_traslada", "mean"),
        delta_mediana_pct=("delta_pct", "median"),
        delta_peor_pct=("delta_pct", "max"),
        delta_mejor_pct=("delta_pct", "min"),
    ).reset_index().sort_values(["funciona", "no_traslada", "delta_peor_pct"],
                                ascending=[False, False, True])
    res.round(3).to_csv(os.path.join(a.out, "resumen_controles.csv"), index=False)
    sel = res.iloc[0]
    ctrl_sel = {k: sel[k] for k in ctrl_cols}

    # funciona / no funciona por parametro (marginales) para base, robusta y semaforos
    def marg(sub, nombre):
        out = []
        for p in incert:
            g = sub.groupby(p).agg(funciona=("clase", lambda s: (s == "funciona").mean()),
                                   no_traslada=("no_traslada", "mean"),
                                   delta_mediana_pct=("delta_pct", "median")).reset_index()
            g = g.rename(columns={p: "valor"})
            g.insert(0, "parametro", p)
            g.insert(0, "config", nombre)
            out.append(g)
        return pd.concat(out)

    def filtra(c):
        s = prop
        for k, v in c.items():
            s = s[np.isclose(s[k], v)]
        return s

    tabla = pd.concat([marg(df[df["escenario"] == "propuesta_yaml"], "propuesta_yaml"), marg(filtra(ctrl_sel), "propuesta_robusta"),
                       marg(df[df["escenario"] == "semaforos"], "solo_semaforos")])
    tabla.round(3).to_csv(os.path.join(a.out, "funciona_por_parametro.csv"), index=False)
    png = _mapas(df, ctrl_sel, ctrl_base, a.out)

    print("\nTop 8 controles (orden: fraccion donde funciona, luego sin traslado, luego peor caso):")
    print(res.head(8).round(3).to_string(index=False))
    print("\nControl del YAML:", ctrl_base)
    y = df[df["escenario"] == "propuesta_yaml"]
    print(f"  funciona {(y['clase'] == 'funciona').mean():.3f}, sin traslado {y['no_traslada'].mean():.3f}, "
          f"delta mediana {y['delta_pct'].median():.1f} %")
    print("\nFunciona por parametro:")
    print(tabla.round(2).to_string(index=False))
    print(f"\nCSV y mapa en {a.out}/ ({os.path.basename(png)})")


if __name__ == "__main__":
    main()
