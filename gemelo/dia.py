"""Día completo (24 h): mismo gemelo, de 00:00 a 24:00, para ver la punta PM además de la AM.

No cambia el YAML principal ni el motor. Construye un cfg de 24 h a partir de:
  - la ventana AM del YAML principal (hora_inicio + forma, típicamente 06:30–09:30), que se respeta tal cual
    (lo que se calibre ahí entra solo al día completo), y
  - configs/dia/<nudo>.yaml: factor horario por origen fuera de esa ventana, restricciones de la tarde
    (p. ej. retiro escolar) y medidas que sólo operan en punta (berma).

Uso (desde la raíz del repo):
  python -m gemelo.dia configs/kennedy_manquehue.yaml [--out visor/public/data]
Salidas: resultados/<nudo>/dia/periodos.csv, resultados/<nudo>/dia/resumen.md y visor/public/data/<nudo>_dia.json.
python -m gemelo.todo lo corre para ambos nudos (vía export_web).
"""
from __future__ import annotations
import argparse, copy, os

import numpy as np
import pandas as pd
import yaml

from . import scenario as scn
from .engine import Network
from .report import displacement_test

REC_S = 300.0          # registro cada 5 min (24 h -> 289 registros, mismo peso que la ventana AM a 1 min)
DT = 5.0


def spec_path(cfg_path):
    key = os.path.splitext(os.path.basename(cfg_path))[0]
    return os.path.join(os.path.dirname(os.path.abspath(cfg_path)), "dia", f"{key}.yaml")


def cargar_spec(cfg_path):
    p = spec_path(cfg_path)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def a_franjas(f24, intervalo_min):
    """24 factores horarios (centro de cada hora) -> franjas de intervalo_min, interpolación lineal circular."""
    n = 24 * 60 // intervalo_min
    t = (np.arange(n) + 0.5) * intervalo_min / 60
    return np.interp(t, np.arange(24) + 0.5, np.asarray(f24, dtype=float), period=24)


def expandir(cfg, spec):
    """cfg de la ventana AM -> cfg de 24 h (hora_inicio 0)."""
    c = copy.deepcopy(cfg)
    dem = c["demanda"]
    iv = dem["intervalo_min"]
    h0 = dem["hora_inicio"]
    off = int(round(h0 * 60 / iv))
    forma_am = np.asarray(dem["forma"], dtype=float)
    n = 24 * 60 // iv
    fh = spec["factores_horarios"]
    faltan = [o for o in c["origenes"] if o not in fh]
    if faltan:
        raise SystemExit(f"configs/dia: faltan factores horarios para los orígenes {faltan}")
    for oid, oc in c["origenes"].items():
        base = a_franjas(fh[oid], iv)
        if "perfil_vehh" in oc:                       # perfil absoluto: la punta es su máximo
            am = np.asarray(oc["perfil_vehh"], dtype=float)
            full = base * am.max()
            full[off:off + len(am)] = am
            oc["perfil_vehh"] = full.round(1).tolist()
        else:
            am = np.asarray(oc.get("forma", forma_am), dtype=float)
            full = base.copy()
            full[off:off + len(am)] = am
            oc["forma"] = full.round(3).tolist()
    gen = a_franjas(np.mean([fh[o] for o in c["origenes"]], axis=0), iv)
    gen[off:off + len(forma_am)] = forma_am
    dem["forma"] = gen.round(3).tolist()             # sólo fija el largo (todos los orígenes traen su forma)
    dem["hora_inicio"] = 0.0
    dem["fin_punta_min"] = 24 * 60
    dem["vaciado_min"] = 0
    # restricciones de la mañana: minutos relativos a hora_inicio -> absolutos; más las de la tarde
    rs = []
    for r in c.get("restricciones_temporales", []):
        rs.append({**r, "desde_min": r["desde_min"] + h0 * 60, "hasta_min": r["hasta_min"] + h0 * 60})
    for r in spec.get("restricciones_extra", []):
        rs.append({"id": r["id"], "enlace": r["enlace"], "cap_mult": r["cap_mult"],
                   "desde_min": r["desde_h"] * 60, "hasta_min": r["hasta_h"] * 60})
    c["restricciones_temporales"] = rs
    # incentivo / escalonamiento: franjas relativas a la ventana AM -> absolutas (sólo AM: la PM no está definida)
    for sc in c["escenarios"].values():
        for k in ("incentivo", "escalonamiento"):
            if sc.get(k):                              # copia: los anclas YAML comparten el mismo dict
                d = dict(sc[k])
                for b in ("bins_punta", "bins_hombro"):
                    if b in d:
                        d[b] = [x + off for x in d[b]]
                sc[k] = d
    return c


def cfg_escenario(c24, spec, name):
    """Medidas de capacidad que sólo operan en punta (p. ej. berma): pasan a restricciones horarias."""
    ventanas = (spec.get("cap_mult_en_ventanas") or {}).get(name)
    if not ventanas:
        return c24
    c = copy.deepcopy(c24)
    sc = c["escenarios"][name]
    for lid, m in (sc.pop("cap_mult", None) or {}).items():
        for a, b in ventanas:
            c["restricciones_temporales"].append({"id": f"ventana_{name}_{lid}", "enlace": lid,
                                                  "desde_min": a * 60, "hasta_min": b * 60, "cap_mult": m})
    return c


class DiaNetwork(Network):
    """Registra cada REC_S: densidad por celda y fila en origen (visor) y demora acumulada por elemento."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cell_rec = {lid: [] for lid in self.links}
        self.src_rec = {oid: [] for oid in self.sources}
        self.dem_rec = {**{lid: [] for lid in self.links}, **{oid: [] for oid in self.sources}}
        self._next = 0.0

    def step(self):
        super().step()
        if self.t >= self._next:
            self._next += REC_S
            for lid, L in self.links.items():
                self.cell_rec[lid].append(np.round(L.n / L.Lc * 1000 / L.lanes, 1).tolist())
                self.dem_rec[lid].append((L.vht - L.fft) / 3600)
            for oid, s in self.sources.items():
                self.src_rec[oid].append(round(float(s["buffer"]), 1))
                self.dem_rec[oid].append(s["wait"] / 3600)


def correr(c24, spec, name):
    if c24.get("parametros", {}).get("espera_semaforo"):     # espera en rojo (Webster), ver report.con_espera
        from . import espera_semaforo as es
        return es.agregar(c24, {name: es.correr_dia(c24, spec, name)})[name]
    orig = scn.Network
    scn.Network = DiaNetwork
    try:
        return scn.run(cfg_escenario(c24, spec, name), name, seed=None, dt=DT, record_every=REC_S)
    finally:
        scn.Network = orig


def elementos_periodo(r, a_h, b_h):
    """Demora (veh-h) y fila máxima (m) de cada elemento dentro de [a_h, b_h)."""
    net = r["net"]
    t = np.asarray(r["ts"]["t_min"]) / 60
    i0 = int(np.searchsorted(t, a_h - 1e-9))
    i1 = int(np.searchsorted(t, b_h - 1e-9))
    i1 = min(max(i1, i0 + 1), len(t)) - 1
    sel = slice(i0, i1 + 1)
    out = []
    for e in r["elementos"]:
        cum = net.dem_rec[e["id"]]
        dem = cum[i1] - (cum[i0 - 1] if i0 > 0 else 0.0)
        if e["tipo"] == "enlace":
            fila = max(r["q_ts"][e["id"]][sel], default=0.0)
        else:
            s = net.sources[e["id"]]
            fila = max(r["b_ts"][e["id"]][sel], default=0.0) * 7.0 / max(1, net.links[s["link"]].lanes)
        out.append({**e, "demora_vehh": dem, "fila_max_m": fila})
    comp = r["ts"]["completados"]
    completados = comp[i1] - (comp[i0 - 1] if i0 > 0 else 0.0)
    return out, completados


def resumen(cfg, spec, runs):
    if cfg.get("parametros", {}).get("espera_semaforo") and elementos_periodo.__module__ == __name__:
        from . import espera_semaforo as es       # misma tabla, con la espera de cada periodo
        return es.resumen(cfg, spec, runs)
    base = next(iter(runs))
    filas = []
    for per, (a, b) in spec.get("periodos", {"dia": [0, 24]}).items():
        eb, _ = elementos_periodo(runs[base], a, b)
        for n, r in runs.items():
            el, comp = elementos_periodo(r, a, b)
            prueba = displacement_test(cfg, {"elementos": eb}, {"elementos": el}) if n != base else []
            malas = [p["id"] for p in prueba if not p["cumple"]]
            filas.append({"periodo": per, "desde": a, "hasta": b, "escenario": n,
                          "etiqueta": cfg["escenarios"][n].get("etiqueta", n),
                          "completados": round(comp), "demora_total_vehh": round(max(0.0, sum(e["demora_vehh"] for e in el)), 1),
                          "demora_aledanas_vehh": round(max(0.0, sum(e["demora_vehh"] for e in el if e["aledana"])), 1),
                          "no_traslada": None if n == base else not malas, "calles_con_traslado": " ".join(malas)})
    return pd.DataFrame(filas)


def _md(key, df, cfg):
    base = df.escenario.iloc[0]
    lin = [f"# Día completo (24 h): {cfg.get('nombre', key)}", "",
           "Generado por `python -m gemelo.dia` (o `python -m gemelo.todo`). Corrida determinista, misma demanda en todos los escenarios.",
           "La ventana 06:30–09:30 es la del YAML principal; el resto del día usa `configs/dia/" + key + ".yaml` (factores [SUPUESTO]).", "",
           "| Periodo | Escenario | Demora total (veh-h) | Δ vs actual | Demora calles vecinas | ¿Traslada el taco? |",
           "|---|---|---|---|---|---|"]
    for per, g in df.groupby("periodo", sort=False):
        d0 = float(g[g.escenario == base].demora_total_vehh.iloc[0])
        for _, x in g.iterrows():
            dv = "–" if x.escenario == base or d0 < 5 else f"{(x.demora_total_vehh - d0) / d0 * 100:+.0f} %"
            tr = "–" if x.no_traslada is None else ("No" if x.no_traslada else f"Sí ({x.calles_con_traslado})")
            lin.append(f"| {per} {x.desde:g}–{x.hasta:g} h | {x.etiqueta} | {x.demora_total_vehh:.0f} | {dv} | {x.demora_aledanas_vehh:.0f} | {tr} |")
    lin += ["", "Notas: incentivo tarifario y escalonamiento sólo están definidos para la punta AM; "
            "no hay Monte Carlo del día completo; SUMO (micro) sigue sólo en la ventana AM."]
    return "\n".join(lin) + "\n"


def exportar(cfg_path, out_dir="visor/public/data", cfg=None, verbose=True):
    """Corre el día completo de un nudo y escribe resultados + JSON del visor. None si no hay configs/dia/<nudo>.yaml."""
    spec = cargar_spec(cfg_path)
    if not spec:
        return None
    from . import export_web
    cfg = cfg or scn.load_config(cfg_path)
    key = os.path.splitext(os.path.basename(cfg_path))[0]
    c24 = expandir(cfg, spec)
    runs = {n: correr(c24, spec, n) for n in c24["escenarios"]}
    df = resumen(c24, spec, runs)
    root = os.path.dirname(os.path.dirname(os.path.abspath(cfg_path)))
    res = os.path.join(root, "resultados", key, "dia")
    os.makedirs(res, exist_ok=True)
    df.to_csv(os.path.join(res, "periodos.csv"), index=False)
    with open(os.path.join(res, "resumen.md"), "w", encoding="utf-8") as fh:
        fh.write(_md(key, df, cfg))
    base = next(iter(runs))
    desp = {n: ([] if n == base else displacement_test(c24, runs[base], r)) for n, r in runs.items()}
    for n, r in runs.items():   # mismos campos que comparacion.csv que lee el visor
        r["summary"]["no_desplaza_taco"] = None if n == base else all(p["cumple"] for p in desp[n])
    periodos = [{"id": k, "desde_h": a, "hasta_h": b} for k, (a, b) in spec.get("periodos", {}).items()]
    # micro SUMO de la punta AM: mismas trayectorias, con sus tiempos desplazados a la hora del día (franja morada)
    fcd = {n: f for n, f in export_web.prepare_fcd(out_dir, key).items() if n in c24["escenarios"]}
    desfase = round((cfg["demanda"]["hora_inicio"] - c24["demanda"]["hora_inicio"]) * 3600)
    _, _, fn = export_web.export(cfg_path, out_dir, cfg=c24, runs=runs, sufijo="_dia", desplazamiento=desp,
                                 extra={"periodos": periodos, "resumen_periodos": df.where(df.notna(), None).to_dict("records"),
                                        "fcd": fcd, "fcd_desfase_s": desfase})
    if verbose:
        print(f"\n== Día completo: {cfg.get('nombre', key)} ==")
        print(df[["periodo", "etiqueta", "demora_total_vehh", "demora_aledanas_vehh", "no_traslada"]].to_string(index=False))
        print(f"{fn}  ({os.path.getsize(fn) / 1024:.0f} KB) · {res}/resumen.md")
    return fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--out", default="visor/public/data")
    a = ap.parse_args()
    for c in a.configs:
        if not exportar(c, a.out):
            print(f"{c}: sin {spec_path(c)}, no hay día completo")


if __name__ == "__main__":
    main()
