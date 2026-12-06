"""Punta PM con metering y ensanche de la salida (C2: "metering y ensanche quedan para la PM").

Usa el día completo de gemelo/dia.py (misma demanda en todos los escenarios) y compara, en la punta PM,
la propuesta AM sola contra la propuesta con semáforo de acceso a Kennedy, con salida a 2 pistas y con ambos.
La prueba de no traslado es la del gemelo (report.displacement_test), por periodo.

Uso (desde la raíz del repo):
  python -m gemelo.punta_pm configs/kennedy_manquehue.yaml
Salidas: resultados/<nudo>/punta_pm/periodos.csv y resultados/<nudo>/punta_pm/resumen.md
No cambia el YAML ni el visor.
"""
from __future__ import annotations
import argparse, copy, os

from . import scenario as scn
from . import dia

PERIODOS = ("punta_am", "punta_pm")


def escenarios_pm(cfg):
    """Escenarios extra sobre la propuesta AM. Metering: el del escenario "semaforos" del YAML."""
    esc = cfg["escenarios"]
    prop = esc["propuesta"]
    meter = esc.get("semaforos", {}).get("ramp_metering")
    if not meter:
        raise SystemExit("punta_pm: el YAML no define ramp_metering en el escenario 'semaforos'")
    ens = {"R_off": 2.0}     # 2ª pista en todo R_off (300 m), como el escenario 'salida saturada'
    def con(etq, medidas, **k):
        d = copy.deepcopy(prop)
        d["etiqueta"] = etq
        d["medidas"] = list(prop.get("medidas", [])) + medidas
        d.update(k)
        return d
    return {
        "actual": esc["actual"],
        "propuesta": prop,
        "propuesta_metering": con("Propuesta + semaforo de acceso a Kennedy", ["ramp_metering"], ramp_metering=meter),
        "propuesta_ensanche": con("Propuesta + salida a 2 pistas", ["ensanche_salida"], cap_mult=ens),
        "propuesta_pm": con("Propuesta + acceso + salida a 2 pistas", ["ramp_metering", "ensanche_salida"],
                            ramp_metering=meter, cap_mult=ens),
    }


def _md(cfg, df):
    lin = [f"# Punta PM con semáforo de acceso y salida a 2 pistas: {cfg.get('nombre', '')}", "",
           "Generado por `python -m gemelo.punta_pm`. Día completo de `gemelo/dia.py`, corrida determinista, "
           "misma demanda en todos los escenarios. Punta PM 16–20 h: demanda de la tarde [SUPUESTO] "
           "(`configs/dia/`), horario de la punta según velocidades medidas.", "",
           "| Periodo | Escenario | Demora total (veh-h) | Δ vs actual | Δ vs propuesta AM | Demora por veh (s) | "
           "Demora calles vecinas | ¿Traslada el taco? | Veredicto |",
           "|---|---|---|---|---|---|---|---|---|"]
    for per, g in df.groupby("periodo", sort=False):
        d0 = float(g[g.escenario == "actual"].demora_total_vehh.iloc[0])
        dp = float(g[g.escenario == "propuesta"].demora_total_vehh.iloc[0])
        for _, x in g.iterrows():
            dv = "–" if x.escenario == "actual" else f"{(x.demora_total_vehh - d0) / d0 * 100:+.1f} %".replace(".", ",")
            dpv = "–" if x.escenario in ("actual", "propuesta") else f"{(x.demora_total_vehh - dp) / dp * 100:+.1f} %".replace(".", ",")
            tr = "–" if x.no_traslada is None else ("No" if x.no_traslada else f"Sí ({x.calles_con_traslado})")
            if x.escenario in ("actual", "propuesta"):
                ver = "–"
            elif x.no_traslada and x.demora_total_vehh < dp - 0.5:
                ver = "Viable"
            else:
                ver = "No viable"
            lin.append(f"| {per} | {x.etiqueta} | {x.demora_total_vehh:.0f} | {dv} | {dpv} | "
                       f"{x.demora_media_s:.0f} | {x.demora_aledanas_vehh:.0f} | {tr} | {ver} |")
    lin += ["", "Lectura: con la salida Kennedy→Manquehue en 10 % (mejor ajuste O3) el ramal no se satura ni en la AM ni en la PM, "
            "así que la 2ª pista no cambia nada; el semáforo de acceso retiene autos en Manquehue para cuidar Kennedy y "
            "en la PM traslada fila a Manquehue sur. Ambas medidas quedan como No viable con la demanda actual; el ensanche "
            "sólo se justifica en el escenario 'salida saturada' (salida 20 %). Límite: el giro Kennedy→Manquehue sur medido "
            "llega a 2,0 veces su tiempo libre a las 18:00 y el CTM no lo reproduce, porque la demanda PM es [SUPUESTO]: "
            "con conteos PM el veredicto puede cambiar.",
            "", "Veredicto: viable si baja la demora total respecto de la propuesta AM sin trasladar el taco.",
            "Ensanche modelado como 2ª pista en los 300 m de `R_off` (`cap_mult` 2,0): es la variante de 3.166 UF "
            "de `docs/investigacion/benjamin/costos_m6.md`; la base de 1.173 UF (100 m) da a lo más el mismo efecto.",
            "Metering: el del escenario 'Solo semáforos' del YAML (r_min 300, r_max 1.800 veh/h, override 85 %)."]
    return "\n".join(lin) + "\n"


def correr(cfg_path, verbose=True):
    spec = dia.cargar_spec(cfg_path)
    if not spec:
        raise SystemExit(f"{cfg_path}: sin {dia.spec_path(cfg_path)}")
    cfg = scn.load_config(cfg_path)
    cfg["escenarios"] = escenarios_pm(cfg)
    c24 = dia.expandir(cfg, spec)
    runs = {n: dia.correr(c24, spec, n) for n in c24["escenarios"]}
    sp = dict(spec)
    sp["periodos"] = {k: v for k, v in spec["periodos"].items() if k in PERIODOS}
    df = dia.resumen(c24, sp, runs)
    df["demora_media_s"] = (df.demora_total_vehh * 3600 / df.completados.clip(lower=1)).round(1)
    key = os.path.splitext(os.path.basename(cfg_path))[0]
    root = os.path.dirname(os.path.dirname(os.path.abspath(cfg_path)))
    out = os.path.join(root, "resultados", key, "punta_pm")
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, "periodos.csv"), index=False)
    with open(os.path.join(out, "resumen.md"), "w", encoding="utf-8") as fh:
        fh.write(_md(cfg, df))
    if verbose:
        print(df[["periodo", "etiqueta", "demora_total_vehh", "demora_media_s", "demora_aledanas_vehh",
                  "no_traslada", "calles_con_traslado"]].to_string(index=False))
        print(f"{out}/resumen.md")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", default="configs/kennedy_manquehue.yaml")
    correr(ap.parse_args().config)


if __name__ == "__main__":
    main()
