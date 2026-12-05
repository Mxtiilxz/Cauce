"""Construccion de escenarios y ejecucion (incluye Monte Carlo reproducible)."""
from __future__ import annotations
import copy
import numpy as np
import yaml
from .engine import Network


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def base_profiles(cfg):
    dem = cfg["demanda"]
    shape = np.array(dem["forma"], dtype=float)
    out = {}
    for oid, oc in cfg["origenes"].items():
        if "perfil_vehh" in oc:
            out[oid] = np.array(oc["perfil_vehh"], dtype=float)
        else:
            sh = np.array(oc["forma"], dtype=float) if "forma" in oc else shape
            out[oid] = sh * float(oc["punta_vehh"])
    return out


def apply_incentive(profiles, cfg, inc):
    """Incentivo tarifario: traslada una fraccion de la demanda elastica de la
    punta a los hombros (peak spreading) y opcionalmente retira una fraccion
    (cambio modal / desistimiento). Conserva el total salvo cambio modal."""
    if not inc:
        return profiles
    punta = inc["bins_punta"]
    hombro = inc["bins_hombro"]
    f = float(inc.get("fraccion_traslado", 0.0))
    m = float(inc.get("fraccion_cambio_modal", 0.0))
    out = {}
    solo = inc.get("origenes")
    for oid, p in profiles.items():
        p = p.copy()
        if (solo is None and cfg["origenes"][oid].get("elastica", True)) or (solo is not None and oid in solo):
            moved = 0.0
            for b in punta:
                d = p[b] * f
                p[b] -= d
                moved += d
                p[b] -= p[b] * m
            for b in hombro:
                p[b] += moved / len(hombro)
        out[oid] = p
    return out


def build_scenario(cfg, name, seed=None):
    sc = copy.deepcopy(cfg["escenarios"][name])
    prof = base_profiles(cfg)
    prof = apply_incentive(prof, cfg, sc.get("incentivo"))
    # escalonamiento de horarios (p.ej. entrada escalonada de colegios): mueve viajes
    # de ciertos origenes entre intervalos sin cambiar el total diario
    prof = apply_incentive(prof, cfg, sc.get("escalonamiento"))
    cv = cfg["demanda"].get("cv_ruido", 0.0)
    if seed is not None and cv > 0:
        rng = np.random.default_rng(seed)
        prof = {k: np.maximum(0, v * rng.normal(1, cv, size=v.shape)) for k, v in prof.items()}
    sc["demanda"] = {k: v.tolist() for k, v in prof.items()}
    return sc


def tariff_for(cfg, gantry, t_s, sc):
    g = cfg["porticos"][gantry]
    hora0 = cfg["demanda"]["hora_inicio"]
    h = hora0 + t_s / 3600
    tipo = "TBFP"
    for a, b in g.get("horario_TBP", []):
        if a <= h < b:
            tipo = "TBP"
    for a, b in g.get("horario_TS", []):
        if a <= h < b:
            tipo = "TS"
    val = g["tarifa"][tipo]
    inc = sc.get("incentivo") or {}
    desc = inc.get("descuento_hombro", 0.0)
    recargo = inc.get("recargo_punta", 0.0)
    b = int(t_s // (cfg["demanda"]["intervalo_min"] * 60))
    if b in inc.get("bins_hombro", []):
        val *= (1 - desc)
    if b in inc.get("bins_punta", []):
        val *= (1 + recargo)
    return val


def run(cfg, name, seed=None, dt=5.0, record_every=60):
    sc = build_scenario(cfg, name, seed)
    net = Network(cfg, sc, dt=dt)
    dem = cfg["demanda"]
    T_dem = len(dem["forma"]) * dem["intervalo_min"] * 60
    T_peak = dem.get("fin_punta_min", len(dem["forma"]) * dem["intervalo_min"]) * 60
    T_end = T_dem + dem.get("vaciado_min", 60) * 60
    ts = {"t_min": [], "completados": [], "en_red": [], "en_origen": []}
    q_ts = {lid: [] for lid in net.links}
    b_ts = {oid: [] for oid in net.sources}
    gantry_links = {lid: L.gantry for lid, L in net.links.items() if L.gantry}
    revenue = {g: 0.0 for g in gantry_links.values()}
    gantry_veh = {g: 0.0 for g in gantry_links.values()}
    prev_out = {lid: 0.0 for lid in gantry_links}
    snap_peak = None
    next_rec = 0.0
    while net.t < T_end - 1e-9:
        net.step()
        for lid, g in gantry_links.items():
            L = net.links[lid]
            d = L.out_total - prev_out[lid]
            prev_out[lid] = L.out_total
            revenue[g] += d * tariff_for(cfg, g, net.t, sc)
            gantry_veh[g] += d
        if snap_peak is None and net.t >= T_peak:
            snap_peak = {
                "completados": net.completed,
                "generados": sum(s["generated"] for s in net.sources.values()),
                "en_red": net.in_network(), "en_origen": net.in_buffers(),
            }
        if net.t >= next_rec:
            next_rec += record_every
            ts["t_min"].append(net.t / 60)
            ts["completados"].append(net.completed)
            ts["en_red"].append(net.in_network())
            ts["en_origen"].append(net.in_buffers())
            for lid, L in net.links.items():
                q_ts[lid].append(L.queue_m())
            for oid, s in net.sources.items():
                b_ts[oid].append(s["buffer"])
    # resumen por elemento
    elems = []
    maxq = {lid: max(v) if v else 0 for lid, v in q_ts.items()}
    for lid, L in net.links.items():
        elems.append({
            "id": lid, "nombre": L.name, "tipo": "enlace", "grupo": L.group,
            "aledana": L.aledana, "demora_vehh": (L.vht - L.fft) / 3600,
            "fila_max_m": maxq[lid], "fila_media_m": float(np.mean(q_ts[lid])),
        })
    for oid, s in net.sources.items():
        elems.append({
            "id": oid, "nombre": s["nombre"] + " (fila aguas arriba)", "tipo": "origen",
            "grupo": s["grupo"], "aledana": s["aledana"], "demora_vehh": s["wait"] / 3600,
            "fila_max_m": s["max_buffer"] * 7.0 / max(1, net.links[s["link"]].lanes),
            "fila_media_m": float(np.mean(b_ts[oid])) * 7.0 / max(1, net.links[s["link"]].lanes),
        })
    generated = sum(s["generated"] for s in net.sources.values())
    total_delay = sum(e["demora_vehh"] for e in elems)
    summary = {
        "escenario": name, "semilla": seed,
        "generados": generated,
        "completados_punta": snap_peak["completados"],
        "pendientes_punta": snap_peak["generados"] - snap_peak["completados"],
        "completados_total": net.completed,
        "pendientes_final": generated - net.completed,
        "demora_total_vehh": total_delay,
        "demora_media_min_veh": total_delay * 60 / max(generated, 1),
        "demora_aledanas_vehh": sum(e["demora_vehh"] for e in elems if e["aledana"]),
        "demora_principal_vehh": sum(e["demora_vehh"] for e in elems if not e["aledana"]),
        "ingresos_peaje_clp": sum(revenue.values()),
        "veh_porticos": sum(gantry_veh.values()),
    }
    return {"summary": summary, "elementos": elems, "ts": ts, "q_ts": q_ts, "b_ts": b_ts,
            "net": net, "scenario": sc}
