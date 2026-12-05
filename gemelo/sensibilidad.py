"""Barrido de sensibilidad de parametros sin editar el YAML.

Uso (desde la raiz del repo):
  python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml \
      --param origenes.O_ESC.punta_vehh=300,600,900 \
      --escenarios actual,propuesta --mc 0 --out resultados/<nombre>/sens_escolar

--param acepta ruta con puntos dentro del YAML (claves de dict o indices de lista).
Se puede repetir --param: se corre el producto cartesiano de todos los valores.
Salida: <out>/sensibilidad.csv con una fila por combinacion x escenario, incluida
la prueba de no desplazamiento contra 'actual' de la misma combinacion.
"""
import argparse, copy, itertools, os
import pandas as pd
import yaml
from .scenario import load_config, run
from .report import displacement_test


def _set(cfg, path, value):
    keys = path.split(".")
    d = cfg
    for k in keys[:-1]:
        d = d[int(k)] if isinstance(d, list) else d[k]
    last = keys[-1]
    if isinstance(d, list):
        d[int(last)] = value
    else:
        d[last] = value


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--param", action="append", default=[], help="ruta.en.yaml=v1,v2,v3")
    ap.add_argument("--escenarios", default=None, help="lista separada por comas (por defecto todos)")
    ap.add_argument("--mc", type=int, default=0, help="replicas Monte Carlo por combinacion")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    base_cfg = load_config(a.config)
    grid = []
    for p in a.param:
        path, vals = p.split("=", 1)
        grid.append([(path, yaml.safe_load(v)) for v in vals.split(",")])
    combos = list(itertools.product(*grid)) if grid else [()]
    names = a.escenarios.split(",") if a.escenarios else list(base_cfg["escenarios"])
    if "actual" not in names:
        names = ["actual"] + names

    rows = []
    for combo in combos:
        cfg = copy.deepcopy(base_cfg)
        for path, v in combo:
            _set(cfg, path, v)
        tag = {path: v for path, v in combo}
        seeds = [None] + [1000 + k for k in range(a.mc)]
        for seed in seeds:
            res = {n: run(cfg, n, seed=seed) for n in names}
            for n in names:
                s = dict(res[n]["summary"])
                if n != "actual":
                    dt = displacement_test(cfg, res["actual"], res[n])
                    s["no_desplaza_taco"] = all(r["cumple"] for r in dt) if dt else None
                    s["delta_demora_vs_actual_pct"] = 100 * (s["demora_total_vehh"] /
                                                       res["actual"]["summary"]["demora_total_vehh"] - 1)
                rows.append({**tag, **s})
        print("listo:", tag or "base")

    os.makedirs(a.out, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(a.out, "sensibilidad.csv"), index=False)
    cols = ["escenario", "semilla", "demora_total_vehh",
            "demora_aledanas_vehh", "pendientes_punta", "no_desplaza_taco", "delta_demora_vs_actual_pct"]
    show = [c for c in list({p: 0 for g in grid for p, _ in g}) + cols if c in df.columns]
    print(df[show].round(1).to_string(index=False))
    print(f"\nCSV: {a.out}/sensibilidad.csv")


if __name__ == "__main__":
    main()
