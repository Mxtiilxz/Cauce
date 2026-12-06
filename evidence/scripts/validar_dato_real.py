"""Valida la vista "Dato real" y la tabla "Gemelo vs dato real" del visor (O7).

Lee los mismos JSON que el visor (visor/public/data/) y reproduce sus cálculos:
  - real: razón v/v_libre observada por enlace y franja (export_evidencia.py), comparada con la
    calibración O3 (resultados/qc_oscar/calibracion/velocidades_observadas.csv);
  - gemelo: razón v/v_libre del CTM por enlace, como la calcula el visor (media aritmética de celdas,
    `linkR` en visor/src/App.jsx) y como media armónica (velocidad media espacial, igual que el dato real).

Uso (desde la raíz del repo, después de python -m gemelo.todo):
  python evidence/scripts/validar_dato_real.py [--escenario actual] [--out resultados/qc_oscar/validacion_dato_real.csv]
"""
import argparse, json, os

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CORTES = (0.8, 0.6, 0.4)                                  # mismos que visor/src/colors.js y evidence/viewer
CLASES = ("Fluido", "Moderado", "Lento", "Congestionado")


def clase(r):
    if r is None or np.isnan(r):
        return "n/d"
    return next((c for c, m in zip(CLASES, CORTES) if r >= m), CLASES[-1])


def razon(k, kc, kj):
    """CTM triangular (visor/src/colors.js `ratio`)."""
    return 1.0 if k <= kc else max(0.0, kc * (kj - k) / (k * (kj - kc)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nudo", default="kennedy_manquehue")
    ap.add_argument("--escenario", default="actual")
    ap.add_argument("--ventana", choices=["am", "dia"], default="am", help="dia = día completo 24 h (gemelo/dia.py)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    a.out = a.out or os.path.join(RAIZ, "resultados", "qc_oscar", "validacion_dato_real" + ("_dia" if a.ventana == "dia" else "") + ".csv")
    web = os.path.join(RAIZ, "visor", "public", "data")
    d = json.load(open(os.path.join(web, f"{a.nudo}{'_dia' if a.ventana == 'dia' else ''}.json"), encoding="utf-8"))
    ev = json.load(open(os.path.join(web, f"evidencia_{a.nudo}.json"), encoding="utf-8"))
    enl = {e["id"]: e for e in d["enlaces"]}
    S = d["escenarios"][a.escenario]
    t_min = np.array(d["t_min"])
    h0 = d["hora_inicio"] * 60
    cal = os.path.join(RAIZ, "resultados", "qc_oscar", "calibracion", "velocidades_observadas.csv")
    obs = pd.read_csv(cal) if os.path.exists(cal) else None

    filas = []
    for b in range(int(t_min[-1] // 15)):                 # franjas de 15 min de la ventana simulada
        m = h0 + b * 15
        slot = int(m // 15)
        ti = int(np.argmin(np.abs(t_min - (m - h0 + 7.5))))   # mitad de la franja
        hora = f"{int(m // 60):02d}:{int(m % 60):02d}"
        for lid, v in ev["enlaces"].items():
            e = enl[lid]
            rs = [razon(k, e["kc"], e["kj"]) for k in S["dens"][lid][ti]]
            g_ar = float(np.mean(rs))
            g_ha = len(rs) / sum(1 / max(x, 0.02) for x in rs)
            o = v["r"][slot]
            o = np.nan if o is None else float(o)
            oc = np.nan
            if obs is not None:
                q = obs[(obs.enlace == lid) & (obs.hora == hora)].razon_obs
                oc = float(q.iloc[0]) if len(q) else np.nan
            filas.append({"hora": hora, "enlace": lid, "nombre": e.get("nombre", lid), "celdas": len(rs),
                          "gemelo_visor": round(g_ar, 3), "gemelo_armonica": round(g_ha, 3),
                          "real": round(o, 3), "real_calibracion_O3": round(oc, 3),
                          "dif_visor": round(g_ar - o, 3), "clase_gemelo": clase(g_ar), "clase_real": clase(o),
                          "gemelo_en_flujo_libre": all(x >= 1 for x in rs)})
    t = pd.DataFrame(filas)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    t.to_csv(a.out, index=False)

    ok = t.dropna(subset=["real"])
    print(f"{a.nudo} / {a.escenario}: {len(t)} filas ({t.hora.nunique()} franjas x {t.enlace.nunique()} enlaces) -> {a.out}")
    print(f"  real del visor vs calibración O3: máx |dif| = {(ok.real - ok.real_calibracion_O3).abs().max():.3f}")
    print(f"  clase gemelo = clase real: {(ok.clase_gemelo == ok.clase_real).mean():.0%} de las filas")
    print(f"  error medio |gemelo - real|: visor {ok.dif_visor.abs().mean() * 100:.0f} pts, "
          f"armónica {(ok.gemelo_armonica - ok.real).abs().mean() * 100:.0f} pts")
    print(f"  clase distinta visor vs armónica: {(ok.gemelo_visor.map(clase) != ok.gemelo_armonica.map(clase)).sum()} filas")
    lib = ok[ok.gemelo_en_flujo_libre]
    print(f"  filas con el gemelo en flujo libre (100 %): {len(lib) / len(ok):.0%}; "
          f"ahí el real está bajo 80 % en {(lib.real < 0.8).mean():.0%} y bajo 60 % en {(lib.real < 0.6).mean():.0%}")
    p = (ok.assign(fila_gemelo=ok.gemelo_visor < 0.4, fila_real=ok.real < 0.4)
         .groupby("enlace")[["fila_gemelo", "fila_real"]].sum().mul(15))
    p = p[(p.fila_gemelo > 0) | (p.fila_real > 0)]
    print("  minutos con congestión (< 40 %) por enlace, gemelo vs real:")
    print(p.rename(columns={"fila_gemelo": "gemelo_min", "fila_real": "real_min"}).to_string())
    if a.ventana == "dia":   # por hora: n° de enlaces con congestión (< 40 %) y razón media, gemelo vs real
        h = ok.assign(h=ok.hora.str[:2], cg=ok.gemelo_visor < 0.4, cr=ok.real < 0.4).groupby("h")
        print("  por hora (enlaces-franja con < 40 %; razón media): gemelo | real")
        print(h.agg(gemelo_cong=("cg", "sum"), real_cong=("cr", "sum"), gemelo_r=("gemelo_visor", "mean"), real_r=("real", "mean")).round(2).T.to_string())


if __name__ == "__main__":
    main()
