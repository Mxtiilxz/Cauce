"""Ahorro absoluto de la propuesta (ficha y pitch): veh-h/día, CLP/año, recuperación de la inversión y CO2.

Lee resultados ya generados por `python -m gemelo.todo` (no corre simulaciones):
  resultados/<nudo>/comparacion.csv   punta AM: determinista y mediana Monte Carlo
  resultados/<nudo>/dia/periodos.csv  día completo 24 h (determinista)
Uso:  python -m gemelo.ahorro [configs/kennedy_manquehue.yaml]
Salida: resultados/<nudo>/ahorro.md

Parámetros con fuente o [SUPUESTO] (SUPUESTOS.md):
  - valor social del tiempo 3.126 CLP/h-pasajero (MDSF, Precios Sociales 2025, tabla 2.1)
  - ocupación 1,4 pas/auto [SUPUESTO] (rango 1,2–1,6); días hábiles/año: parametros.periodos_anuales del YAML
  - UF 38.647,94 (28-02-2025, la de los precios M6) para pasar CAPEX en UF a CLP
  - CO2: demora = motor en ralentí [SUPUESTO]; consumo en ralentí 0,6–1,8 L/h (motor 1 a 3 L, Argonne,
    "To Idle or Not To Idle", tabla de la fig. 2, suponiendo 365 días/año) y 2,35 kg CO2/L de gasolina (EPA, 8.887 g/gal)
"""
from __future__ import annotations
import argparse, os

import pandas as pd

from . import scenario as scn

VST_PAX = 3126.0
OCUP = (1.2, 1.4, 1.6)
UF_CLP = 38647.94
L_H = (0.6, 1.2, 1.8)          # L/h en ralentí: motor 1 L, ~2 L (central), 3 L
KG_CO2_L = 8.887 / 3.785       # EPA: 8.887 kg CO2 por galón de gasolina
ESCENARIOS = ("propuesta", "propuesta_escalonada")
CAPEX_SEMAFOROS_UF = (20, 80)  # 2 controladores x 10–40 UF (catalogo_medidas: reprogramacion_semaforica)


def _fmt(x, d=0):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def calcular(cfg_path):
    cfg = scn.load_config(cfg_path)
    key = os.path.splitext(os.path.basename(cfg_path))[0]
    root = os.path.dirname(os.path.dirname(os.path.abspath(cfg_path)))
    res = os.path.join(root, "resultados", key)
    comp = pd.read_csv(os.path.join(res, "comparacion.csv")).set_index("escenario")
    dia_p = os.path.join(res, "dia", "periodos.csv")
    dia = pd.read_csv(dia_p) if os.path.exists(dia_p) else None
    dias = cfg.get("parametros", {}).get("periodos_anuales", 245)
    filas = []
    for n in ESCENARIOS:
        if n not in comp.index:
            continue
        am_det = comp.loc["actual", "demora_total_vehh"] - comp.loc[n, "demora_total_vehh"]
        am_mc = comp.loc["actual", "demora_total_mc_mediana"] - comp.loc[n, "demora_total_mc_mediana"]
        resto = 0.0
        if dia is not None:   # resto del día (fuera de la punta AM), determinista
            d = dia[dia.periodo != "punta_am"].groupby("escenario").demora_total_vehh.sum()
            resto = float(d.get("actual", 0) - d.get(n, 0))
        capex = float(comp.loc[n, "capex_uf"] or 0)
        for fuente, vehh_am in (("determinista", am_det), ("mediana Monte Carlo", am_mc)):
            vehh_dia = vehh_am + resto
            anual = vehh_dia * dias
            clp = [anual * o * VST_PAX for o in OCUP]
            co2 = [anual * l * KG_CO2_L / 1000 for l in L_H]
            capex_clp = [(capex + c) * UF_CLP for c in CAPEX_SEMAFOROS_UF]
            meses = [capex_clp[1] / clp[1] * 12, capex_clp[0] / clp[1] * 12] if clp[1] > 0 else [None, None]
            filas.append({"escenario": n, "etiqueta": comp.loc[n, "etiqueta"], "fuente": fuente,
                          "vehh_dia_am": vehh_am, "vehh_dia_resto": resto, "vehh_dia": vehh_dia, "vehh_anual": anual,
                          "pct_am": vehh_am / comp.loc["actual", "demora_total_vehh" if fuente == "determinista"
                                                       else "demora_total_mc_mediana"] * 100,
                          "clp_anual_min": clp[0], "clp_anual": clp[1], "clp_anual_max": clp[2],
                          "capex_uf_min": capex + CAPEX_SEMAFOROS_UF[0], "capex_uf_max": capex + CAPEX_SEMAFOROS_UF[1],
                          "meses_recupera_min": meses[1], "meses_recupera_max": meses[0],
                          "t_co2_anual_min": co2[0], "t_co2_anual": co2[1], "t_co2_anual_max": co2[2]})
    return cfg, key, res, dias, pd.DataFrame(filas)


def _md(cfg, dias, df):
    lin = [f"# Ahorro absoluto: {cfg.get('nombre', '')}", "",
           "Generado por `python -m gemelo.ahorro` a partir de `comparacion.csv` y `dia/periodos.csv` "
           "(correr antes `python -m gemelo.todo`). Misma demanda que el actual.", "",
           "| Escenario | Cifra base | veh-h/día ahorradas (punta AM + resto del día) | Δ punta AM | veh-h/año | "
           "MM CLP/año (ocupación 1,2–1,6) | CAPEX UF | Recupera en (meses) | t CO2/año (rango) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for _, x in df.iterrows():
        mr = "n/d" if x.meses_recupera_min is None else f"{_fmt(x.meses_recupera_min, 0)}–{_fmt(x.meses_recupera_max, 0)}"
        lin.append(f"| {x.etiqueta} | {x.fuente} | {_fmt(x.vehh_dia, 1)} ({_fmt(x.vehh_dia_am, 1)} + {_fmt(x.vehh_dia_resto, 1)}) | "
                   f"−{_fmt(x.pct_am, 0)} % | {_fmt(x.vehh_anual)} | {_fmt(x.clp_anual / 1e6, 1)} "
                   f"({_fmt(x.clp_anual_min / 1e6, 1)}–{_fmt(x.clp_anual_max / 1e6, 1)}) | "
                   f"{_fmt(x.capex_uf_min)}–{_fmt(x.capex_uf_max)} | {mr} | "
                   f"{_fmt(x.t_co2_anual, 0)} ({_fmt(x.t_co2_anual_min, 0)}–{_fmt(x.t_co2_anual_max, 0)}) |")
    lin += ["", "Supuestos:",
            f"- {dias} días hábiles/año [SUPUESTO] (`parametros.periodos_anuales`); fines de semana sin ahorro.",
            "- Valor social del tiempo 3.126 CLP/h por pasajero (MDSF, Precios Sociales Vigentes 2025, tabla 2.1: "
            "https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf) × 1,4 pasajeros/auto [SUPUESTO] (rango 1,2–1,6).",
            "- CAPEX: bahía escolar 562 UF (M6) + max-pressure en 2 controladores, 20–80 UF (reprogramación 10–40 UF c/u, "
            "La Tercera 2021; el control adaptativo con detectores no tiene costo publicado, n/d). OPEX n/d. "
            "UF 38.647,94 (28-02-2025). Recuperación = CAPEX / beneficio social anual con ocupación 1,4.",
            "- CO2 [SUPUESTO]: cada veh-h de demora = 1 h de motor en ralentí, 0,6–1,8 L/h (central 1,2) según motor de 1 a 3 L "
            "(Argonne, \"To Idle or Not To Idle\", fig. 2: https://afdc.energy.gov/files/pdfs/argonne_idling_handout.pdf, "
            "gal/año supuesto con 365 días); gasolina 2,35 kg CO2/L (EPA, 8.887 g/gal: "
            "https://www.epa.gov/greenvehicles/greenhouse-gas-emissions-typical-passenger-vehicle). Ignora arranque-detención.",
            "- Resto del día: día completo 24 h determinista (`gemelo/dia.py`); en la punta PM la propuesta es neutra.",
            "- Micro SUMO (−35 % en la punta AM, 1 semilla) no entra a esta tabla: su escala de demora no es comparable con el CTM."]
    return "\n".join(lin) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?", default="configs/kennedy_manquehue.yaml")
    cfg, key, res, dias, df = calcular(ap.parse_args().config)
    with open(os.path.join(res, "ahorro.md"), "w", encoding="utf-8") as fh:
        fh.write(_md(cfg, dias, df))
    print(df[["etiqueta", "fuente", "vehh_dia", "vehh_anual", "clp_anual", "meses_recupera_min",
              "meses_recupera_max", "t_co2_anual"]].round(1).to_string(index=False))
    print(f"{res}/ahorro.md")


if __name__ == "__main__":
    main()
