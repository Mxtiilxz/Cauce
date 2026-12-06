"""Espera en semáforo bajo saturación (demora uniforme de Webster) para el reporte de Explorar.

El CTM trata el semáforo como capacidad x fracción de verde: solo hay demora cuando el acceso se satura.
Bajo capacidad, un auto igual espera en rojo en promedio
    d1 = 0,5 C (1 - g/C)^2 / (1 - min(1, x) g/C)          [s/veh]   (Webster, término uniforme)
con C el ciclo, g el verde efectivo de su fase y x = q / (s g/C) el grado de saturación. Este módulo suma
d1 x (vehículos que pasan la línea de detención) a la demora del CTM, por acceso semaforizado. Como x se
limita a 1, la parte sobresaturada (fila que crece) la sigue contando solo el CTM: no hay doble conteo de
la fila; sí de la espera dentro del ciclo en accesos saturados, que el CTM promedia (cota conservadora).

No modifica engine, scenario ni dia: corre el mismo modelo con una subclase de Network que registra, en
cada franja, el split vigente de cada semáforo (cambia con max-pressure) y lo que descarga cada acceso.
Lo usa la autoconfiguración (Explorar); las cifras de Kennedy y Vespucio no cambian.

    from gemelo import espera_semaforo as es
    runs = {n: es.correr(cfg, n) for n in cfg["escenarios"]}        # = scenario.run + registro
    es.agregar(cfg, runs)       # demora_total_vehh y elementos con la espera sumada; demora_ctm_vehh aparte
    # 24 h: runs = es.agregar(c24, {n: es.correr_dia(c24, spec, n) ...}); df = es.resumen(c24, spec, runs)
"""
from __future__ import annotations
import numpy as np

from . import scenario as scn
from .engine import Network


def _registrar(net):
    net.reg_split.append({nid: [float(x) for x in s["split"]] for nid, s in net.signals.items()})
    net.reg_out.append({lid: float(L.out_total) for lid, L in net.links.items()})
    net.reg_t.append(float(net.t))


def _con_registro(base):
    class RegistroNetwork(base):
        """Network (o DiaNetwork) que guarda split por semáforo y descarga acumulada por enlace cada franja."""
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.reg_split, self.reg_out, self.reg_t = [], [], []
            self._next_reg = 0.0
            _registrar(self)

        def step(self):
            super().step()
            if self.t >= self._next_reg + self.bin_s - 1e-9:
                self._next_reg += self.bin_s
                _registrar(self)
    return RegistroNetwork


def correr(cfg, name, seed=None, dt=5.0, record_every=60, base=Network):
    """scenario.run con registro de splits y descargas (mismos resultados que scenario.run)."""
    orig = scn.Network
    scn.Network = _con_registro(base)
    try:
        r = scn.run(cfg, name, seed=seed, dt=dt, record_every=record_every)
    finally:
        scn.Network = orig
    _registrar(r["net"])           # cierre (fin del vaciado)
    return r


def correr_dia(c24, spec, name):
    """Como dia.correr (24 h), con registro."""
    from . import dia
    return correr(dia.cfg_escenario(c24, spec, name), name, dt=dia.DT, record_every=dia.REC_S, base=dia.DiaNetwork)


def espera_por_acceso(run):
    """{enlace: [veh-h de espera uniforme por franja]} para cada acceso semaforizado.
    Las franjas son las del registro (intervalo de la demanda); la última cierra en el fin del vaciado."""
    net = run["net"]
    out = {}
    for nid, s in net.signals.items():
        C = s["ciclo"]
        usable = C - s["perdido"]
        for k, f in enumerate(s["fases"]):
            for lid in f["entradas"]:
                L = net.links[lid]
                serie = []
                for i in range(1, len(net.reg_t)):
                    h = (net.reg_t[i] - net.reg_t[i - 1]) / 3600
                    if h <= 0:
                        serie.append(0.0)
                        continue
                    veh = net.reg_out[i][lid] - net.reg_out[i - 1][lid]
                    lam = net.reg_split[i - 1][nid][k] * usable / C
                    sat = L.lanes * L.cap_mult * s["sat"]                  # veh/h de verde
                    x = min(1.0, (veh / h) / max(1e-9, sat * lam))
                    d1 = 0.5 * C * (1 - lam) ** 2 / max(1e-9, 1 - x * lam)
                    serie.append(veh * d1 / 3600)
                out[lid] = serie
    return out


def agregar(cfg, runs):
    """Suma la espera semafórica a cada corrida (in situ): elementos y totales del summary quedan con la
    espera incluida (lo que leen export_web, el visor y report.displacement_test). La demora del CTM se
    conserva en `demora_ctm_vehh` (summary y elementos) y la espera en `espera_semaforo_vehh`."""
    for r in runs.values():
        if "espera_semaforo" in r:
            continue                                   # ya agregada
        esp = {lid: float(np.sum(v)) for lid, v in espera_por_acceso(r).items()}
        r["espera_semaforo"] = esp
        for e in r["elementos"]:
            e["demora_ctm_vehh"] = e["demora_vehh"]
            e["espera_semaforo_vehh"] = esp.get(e["id"], 0.0) if e["tipo"] == "enlace" else 0.0
            e["demora_vehh"] = e["demora_ctm_vehh"] + e["espera_semaforo_vehh"]
        s = r["summary"]
        links = r["net"].links
        tot = sum(esp.values())
        ale = sum(v for lid, v in esp.items() if links[lid].aledana)
        s["demora_ctm_vehh"] = s["demora_total_vehh"]
        s["espera_semaforo_vehh"] = tot
        s["demora_total_vehh"] += tot
        s["demora_aledanas_vehh"] += ale
        s["demora_principal_vehh"] += tot - ale
        s["demora_total_con_espera_vehh"] = s["demora_total_vehh"]
        s["demora_media_min_veh"] = s["demora_total_vehh"] * 60 / max(s["generados"], 1)
    return runs


def elementos_periodo(r, a_h, b_h):
    """Como dia.elementos_periodo, con la espera semafórica de las franjas dentro de [a_h, b_h)."""
    from . import dia
    ctm = getattr(dia, "_elementos_periodo_ctm", dia.elementos_periodo)
    el, comp = ctm(r, a_h, b_h)                     # demora del CTM desde su registro acumulado
    net = r["net"]
    h0 = net.reg_t
    esp = espera_por_acceso(r)
    for e in el:
        serie = esp.get(e["id"]) if e["tipo"] == "enlace" else None
        extra = 0.0
        if serie:
            for i, v in enumerate(serie):
                t = h0[i] / 3600
                if a_h - 1e-9 <= t < b_h - 1e-9:
                    extra += v
        e["espera_semaforo_vehh"] = extra
        e["demora_vehh"] += extra
    return el, comp


def resumen(cfg, spec, runs):
    """Como dia.resumen, con la espera semafórica en cada periodo (demora y prueba de no traslado)."""
    from . import dia
    orig = dia.elementos_periodo
    dia._elementos_periodo_ctm = orig
    dia.elementos_periodo = elementos_periodo
    try:
        return dia.resumen(cfg, spec, runs)
    finally:
        dia.elementos_periodo = orig
