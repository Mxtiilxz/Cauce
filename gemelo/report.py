"""Comparacion de escenarios, prueba de no desplazamiento, costos y reporte HTML."""
from __future__ import annotations
import base64, io, json, os, html
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .scenario import run

# Paleta categorica de referencia (orden fijo, nunca ciclado)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"


def _style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=TXT2, labelsize=8)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def displacement_test(cfg, base, prop):
    tol = cfg.get("prueba_desplazamiento", {})
    rel = tol.get("tolerancia_rel", 0.05)
    ab = tol.get("tolerancia_vehh", 5.0)
    tm = tol.get("tolerancia_fila_m", 50.0)
    b = {e["id"]: e for e in base["elementos"]}
    rows = []
    for e in prop["elementos"]:
        if not e["aledana"]:
            continue
        eb = b[e["id"]]
        dd = e["demora_vehh"] - eb["demora_vehh"]
        dq = e["fila_max_m"] - eb["fila_max_m"]
        ok = dd <= max(rel * eb["demora_vehh"], ab) and dq <= tm
        rows.append({"id": e["id"], "nombre": e["nombre"], "demora_base_vehh": eb["demora_vehh"],
                     "demora_prop_vehh": e["demora_vehh"], "delta_vehh": dd,
                     "fila_max_base_m": eb["fila_max_m"], "fila_max_prop_m": e["fila_max_m"],
                     "delta_fila_m": dq, "cumple": ok})
    return rows


def costs(cfg, sc):
    med = cfg.get("medidas", {})
    capex, opex, faltan, permisos = 0.0, 0.0, [], []
    for m in sc.get("medidas", []):
        d = med.get(m, {})
        if d.get("capex_uf") is None or d.get("opex_uf_anual") is None:
            faltan.append(m)
        capex += d.get("capex_uf") or 0
        opex += d.get("opex_uf_anual") or 0
        permisos += d.get("permisos", [])
    return {"capex_uf": capex, "opex_uf_anual": opex, "medidas_sin_costo": faltan,
            "permisos": list(dict.fromkeys(permisos))}


def con_espera(cfg):
    """parametros.espera_semaforo (por defecto false): suma la espera en rojo bajo saturación (Webster,
    gemelo/espera_semaforo.py) a la demora del CTM, igual que Explorar. Ver docs/MODELO.md."""
    return bool(cfg.get("parametros", {}).get("espera_semaforo", False))


def correr(cfg, name, seed=None, dt=5.0):
    """scenario.run, con la espera semafórica sumada si el YAML la activa."""
    if not con_espera(cfg):
        return run(cfg, name, seed=seed, dt=dt)
    from . import espera_semaforo as es
    r = es.correr(cfg, name, seed=seed, dt=dt)
    return es.agregar(cfg, {name: r})[name]


def run_all(cfg, n_mc=10, dt=5.0):
    det, mc = {}, []
    for name in cfg["escenarios"]:
        det[name] = correr(cfg, name, seed=None, dt=dt)
        for k in range(n_mc):
            s = correr(cfg, name, seed=1000 + k, dt=dt)["summary"]
            mc.append(s)
    return det, pd.DataFrame(mc)


def build_report(cfg, det, mc, outdir):
    os.makedirs(outdir, exist_ok=True)
    names = list(cfg["escenarios"])
    labels = {n: cfg["escenarios"][n].get("etiqueta", n) for n in names}
    color = {n: SERIES[i % len(SERIES)] for i, n in enumerate(names)}
    base = det[names[0]]
    par = cfg.get("parametros", {})
    vst = par.get("valor_social_tiempo_clp_h")
    per = par.get("periodos_anuales", 245)

    # --- tablas
    rows = []
    for n in names:
        s = dict(det[n]["summary"])
        g = mc[mc.escenario == n] if len(mc) else None
        if g is not None and len(g):
            s["demora_total_p10"] = g.demora_total_vehh.quantile(0.1)
            s["demora_total_p90"] = g.demora_total_vehh.quantile(0.9)
            s["demora_total_mc_mediana"] = g.demora_total_vehh.median()
            s["pendientes_punta_mc_media"] = g.pendientes_punta.mean()
        s["etiqueta"] = labels[n]
        ahorro = base["summary"]["demora_total_vehh"] - s["demora_total_vehh"]
        s["ahorro_vehh_punta"] = ahorro
        s["ahorro_vehh_anual"] = ahorro * per
        s["ahorro_clp_anual"] = ahorro * per * vst if vst else None
        s["delta_ingresos_peaje_clp_punta"] = s["ingresos_peaje_clp"] - base["summary"]["ingresos_peaje_clp"]
        c = costs(cfg, cfg["escenarios"][n])
        s.update({"capex_uf": c["capex_uf"], "opex_uf_anual": c["opex_uf_anual"],
                  "medidas_sin_costo": ", ".join(c["medidas_sin_costo"])})
        test = displacement_test(cfg, base, det[n]) if n != names[0] else []
        s["no_desplaza_taco"] = all(r["cumple"] for r in test) if test else None
        s["delta_demora_aledanas_vehh"] = s["demora_aledanas_vehh"] - base["summary"]["demora_aledanas_vehh"]
        rows.append(s)
        pd.DataFrame(det[n]["elementos"]).to_csv(f"{outdir}/elementos_{n}.csv", index=False)
        if test:
            pd.DataFrame(test).to_csv(f"{outdir}/prueba_desplazamiento_{n}.csv", index=False)
        ts = pd.DataFrame(det[n]["ts"])
        for lid, v in det[n]["q_ts"].items():
            ts[f"fila_m_{lid}"] = v
        for oid, v in det[n]["b_ts"].items():
            ts[f"cola_origen_veh_{oid}"] = v
        ts.to_csv(f"{outdir}/series_{n}.csv", index=False)
    comp = pd.DataFrame(rows)
    comp.to_csv(f"{outdir}/comparacion.csv", index=False)
    if len(mc):
        mc.to_csv(f"{outdir}/montecarlo.csv", index=False)

    imgs = {}
    # --- 1. filas en el tiempo: corredor principal vs calles aledanas (small multiples)
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), sharey=False)
    h0 = cfg["demanda"]["hora_inicio"]
    for n in names:
        d = det[n]
        net = d["net"]
        t = np.array(d["ts"]["t_min"]) / 60 + h0
        prin = np.zeros(len(t)); ale = np.zeros(len(t))
        for lid, v in d["q_ts"].items():
            (ale if net.links[lid].aledana else prin)[:] += np.array(v)
        for oid, v in d["b_ts"].items():
            src = net.sources[oid]
            lanes = net.links[src["link"]].lanes
            (ale if src["aledana"] else prin)[:] += np.array(v) * 7.0 / lanes
        for ax, y in zip(axs, [prin / 1000, ale / 1000]):
            ax.plot(t, y, color=color[n], lw=2, label=labels[n])
    for ax, ttl in zip(axs, ["Corredor principal", "Calles aledañas (prueba de no desplazamiento)"]):
        _style(ax); ax.set_title(ttl, fontsize=10, color=TXT, loc="left")
        ax.set_xlabel("Hora", fontsize=8, color=TXT2); ax.set_ylabel("Fila total (km)", fontsize=8, color=TXT2)
    for ax in axs:
        lo, hi = ax.get_ylim(); ax.set_ylim(0, max(hi, 0.5))
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=len(names), frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.08))
    imgs["filas"] = _png(fig)

    # --- 2. demora total por escenario (barras apiladas, rango Monte Carlo)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    x = np.arange(len(names))
    p = comp.demora_principal_vehh.values; a = comp.demora_aledanas_vehh.values
    ax.bar(x, p, width=0.55, color=SERIES[0], label="Corredor principal", edgecolor="white", linewidth=2)
    ax.bar(x, a, width=0.55, bottom=p, color=SERIES[1], label="Calles aledañas", edgecolor="white", linewidth=2)
    if "demora_total_p10" in comp:
        # rango Monte Carlo p10-p90 (variabilidad diaria de demanda) junto a cada barra
        ax.vlines(x + 0.34, comp.demora_total_p10.values, comp.demora_total_p90.values, color=TXT2, lw=1.5,
                  label="Rango p10–p90 Monte Carlo")
    for xi, tv in zip(x, comp.demora_total_vehh.values):
        ax.text(xi, tv, f"{tv:,.0f}".replace(",", "."), ha="center", va="bottom", fontsize=8, color=TXT)
    ax.set_xticks(x); ax.set_xticklabels([labels[n] for n in names], fontsize=8, rotation=10)
    ax.set_ylabel("Demora total (veh-h, punta)", fontsize=8, color=TXT2)
    _style(ax); ax.legend(frameon=False, fontsize=8)
    imgs["demora"] = _png(fig)

    # --- 3. viajes completados acumulados
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for n in names:
        d = det[n]
        t = np.array(d["ts"]["t_min"]) / 60 + h0
        ax.plot(t, np.array(d["ts"]["en_red"]) + np.array(d["ts"]["en_origen"]), color=color[n], lw=2, label=labels[n])
    ax.set_title("Vehículos en el sistema (en red + en fila de origen)", fontsize=10, color=TXT, loc="left")
    ax.set_xlabel("Hora", fontsize=8, color=TXT2); ax.set_ylabel("Vehículos", fontsize=8, color=TXT2)
    _style(ax); ax.legend(frameon=False, fontsize=8, loc="upper right")
    imgs["pendientes"] = _png(fig)

    # --- 4. mapa esquematico: fila maxima / largo de cada enlace (actual vs mejor)
    if "enlace_xy" in cfg:
        best = min(names[1:], key=lambda n: comp.set_index("escenario").loc[n, "demora_total_vehh"]) if len(names) > 1 else names[0]
        fig, axs = plt.subplots(1, 2, figsize=(11, 4))
        cmap = plt.get_cmap("Blues")
        for ax, n in zip(axs, [names[0], best]):
            el = {e["id"]: e for e in det[n]["elementos"]}
            for lid, ((x0, y0), (x1, y1)) in cfg["enlace_xy"].items():
                L = det[n]["net"].links[lid]
                frac = min(1.0, el[lid]["fila_max_m"] / L.length)
                ax.plot([x0, x1], [y0, y1], color=cmap(0.15 + 0.85 * frac), lw=1.5 + L.lanes * 1.5,
                        solid_capstyle="round")
                if frac > 0.3:
                    ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.15, f"{el[lid]['fila_max_m']:.0f} m", fontsize=7, color=TXT, ha="center")
            ax.set_title(labels[n], fontsize=10, color=TXT, loc="left"); ax.axis("off"); ax.set_aspect("equal")
        sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 100))
        cb = fig.colorbar(sm, ax=axs, fraction=0.025, pad=0.02); cb.set_label("Fila máxima (% del largo)", fontsize=8, color=TXT2)
        cb.ax.tick_params(labelsize=7, colors=TXT2)
        imgs["mapa"] = _png(fig)

    for k, v in imgs.items():
        with open(f"{outdir}/{k}.png", "wb") as f:
            f.write(v)

    _html(cfg, comp, det, names, labels, imgs, outdir, base)
    return comp


def _fmt(v, d=0):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/d"
    if isinstance(v, (bool, np.bool_)):
        return "Sí" if v else "No"
    if isinstance(v, (int, float, np.floating)):
        return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return html.escape(str(v))


def _html(cfg, comp, det, names, labels, imgs, outdir, base):
    b64 = {k: base64.b64encode(v).decode() for k, v in imgs.items()}
    cols = [("etiqueta", "Escenario", 0), ("completados_punta", "Viajes completados (punta)", 0),
            ("pendientes_punta", "Pendientes al cierre", 0), ("demora_total_vehh", "Demora total veh-h", 0),
            ("demora_total_mc_mediana", "Demora veh-h mediana MC", 0), ("demora_media_min_veh", "Demora media min/veh", 2), ("demora_aledanas_vehh", "Demora aledañas veh-h", 0),
            ("no_desplaza_taco", "No desplaza el taco", 0), ("ahorro_vehh_anual", "Ahorro anual veh-h", 0),
            ("delta_ingresos_peaje_clp_punta", "Δ ingreso peaje CLP/punta", 0), ("capex_uf", "CAPEX UF", 0),
            ("medidas_sin_costo", "Medidas sin costo cargado", 0)]
    th = "".join(f"<th>{c[1]}</th>" for c in cols)
    trs = ""
    for _, r in comp.iterrows():
        trs += "<tr>" + "".join(f"<td>{_fmt(r[c[0]], c[2])}</td>" for c in cols) + "</tr>"
    tests = ""
    for n in names[1:]:
        rows = displacement_test(cfg, base, det[n])
        fails = [r for r in rows if not r["cumple"]]
        if fails:
            items = "".join(f"<li>{html.escape(r['nombre'])}: +{_fmt(r['delta_vehh'],1)} veh-h, fila máx +{_fmt(r['delta_fila_m'])} m</li>" for r in fails)
            tests += f"<p><b>{html.escape(labels[n])}</b>: desplaza congestión a {len(fails)} elemento(s):</p><ul>{items}</ul>"
        else:
            tests += f"<p><b>{html.escape(labels[n])}</b>: cumple en todas las calles aledañas.</p>"
    perm = ""
    for m, d in cfg.get("medidas", {}).items():
        perm += f"<tr><td>{html.escape(m)}</td><td>{html.escape(d.get('descripcion',''))}</td><td>{_fmt(d.get('capex_uf'))}</td><td>{_fmt(d.get('opex_uf_anual'))}</td><td>{'<br>'.join(html.escape(p) for p in d.get('permisos', []))}</td></tr>"
    mapa = f'<h2>Mapa esquemático de filas máximas</h2><img src="data:image/png;base64,{b64["mapa"]}">' if "mapa" in b64 else ""
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{html.escape(cfg['nombre'])}</title>
<style>body{{font-family:system-ui,sans-serif;color:#191919;max-width:1100px;margin:24px auto;padding:0 16px}}
table{{border-collapse:collapse;font-size:13px;width:100%}}th,td{{border-bottom:1px solid #e6e6e6;padding:6px;text-align:right}}
th:first-child,td:first-child{{text-align:left}}img{{max-width:100%}}.nota{{color:#666;font-size:13px}}</style></head><body>
<h1>Gemelo digital: {html.escape(cfg['nombre'])}</h1>
<p class="nota">Modelo macroscópico CTM con caída de capacidad, semáforos y ramp metering. Geometría esquemática y demandas supuestas: ver SUPUESTOS.md. Rango Monte Carlo p10–p90 en el gráfico de demora.</p>
<h2>Comparación de escenarios</h2><table><tr>{th}</tr>{trs}</table>
<h2>Prueba de no desplazamiento del taco</h2>{tests}
<img src="data:image/png;base64,{b64['filas']}">
<img src="data:image/png;base64,{b64['demora']}">
<img src="data:image/png;base64,{b64['pendientes']}">
{mapa}
<h2>Medidas, costos y permisos</h2><table><tr><th>Medida</th><th>Descripción</th><th>CAPEX UF</th><th>OPEX UF/año</th><th>Permisos</th></tr>{perm}</table>
<p class="nota">Costos en blanco (n/d) no tienen fuente: completar en el YAML. Valor social del tiempo: {'n/d (completar)' if not cfg.get('parametros',{}).get('valor_social_tiempo_clp_h') else cfg['parametros']['valor_social_tiempo_clp_h']}.</p>
</body></html>"""
    with open(f"{outdir}/reporte.html", "w", encoding="utf-8") as f:
        f.write(doc)
