"""Motor de simulacion: Cell Transmission Model (Daganzo 1994/95) con
- caida de capacidad en cola (capacity drop),
- modelo de nodo general (merge/diverge con FIFO y prioridades),
- semaforos (fijos o max-pressure) y ramp metering (ALINEA con queue override),
- origenes con cola vertical (fila aguas arriba fuera del modelo).
"""
from __future__ import annotations
import math
import numpy as np

KMH = 1 / 3.6


class Link:
    def __init__(self, lid, cfg, dt, defaults):
        self.id = lid
        self.name = cfg.get("nombre", lid)
        self.group = cfg.get("grupo", "principal")
        self.aledana = bool(cfg.get("aledana", False))
        self.length = float(cfg["largo_m"])
        self.lanes = float(cfg["pistas"])
        self.vf = float(cfg.get("vel_kmh", 80)) * KMH
        qlane = float(cfg.get("cap_pista_vehh", defaults["cap_pista_vehh"]))
        self.w = float(cfg.get("onda_kmh", defaults["onda_kmh"])) * KMH
        kj = float(cfg.get("dens_jam_vehkm_pista", defaults["dens_jam_vehkm_pista"])) / 1000
        self.drop = float(cfg.get("caida_cap", defaults["caida_cap"]))
        self.gantry = cfg.get("portico")
        ncell = max(1, int(self.length // (self.vf * dt)))
        self.nc = ncell
        self.Lc = self.length / ncell
        self.Q = self.lanes * qlane / 3600 * dt          # veh por paso por celda
        self.N = self.lanes * kj * self.Lc               # veh max por celda
        self.kc = self.lanes * qlane / 3600 / self.vf    # veh/m densidad critica
        self.n = np.zeros(ncell)
        self.dt = dt
        self.cap_mult = 1.0   # para medidas de capacidad (p.ej. pista adicional)
        # acumuladores
        self.vht = 0.0
        self.fft = 0.0
        self.out_total = 0.0
        self.in_total = 0.0

    def sending(self):
        n = self.n
        Q = self.Q * self.cap_mult
        dens = n / self.Lc
        qeff = np.where(dens > self.kc * self.cap_mult, Q * (1 - self.drop), Q)
        return np.minimum(n * self.vf * self.dt / self.Lc, qeff)

    def receiving(self):
        Q = self.Q * self.cap_mult
        return np.maximum(0.0, np.minimum(Q, self.w * self.dt / self.Lc * (self.N * self.cap_mult - self.n)))

    def queue_m(self):
        """Largo de cola contigua desde el extremo aguas abajo (m)."""
        dens = self.n / self.Lc
        cong = dens > self.kc * self.cap_mult * 1.05
        k = 0
        for c in cong[::-1]:
            if not c:
                break
            k += 1
        return k * self.Lc

    def occupancy(self):
        return float(self.n.sum() / (self.N * self.cap_mult * self.nc))

    def density_vehkm_lane(self, cells=slice(None)):
        # por pista EFECTIVA (pistas x cap_mult): con un ensanche (cap_mult 2) la densidad
        # se reparte en las pistas nuevas y no supera dens_jam (B7)
        return float(self.n[cells].mean() / self.Lc * 1000 / (self.lanes * self.cap_mult))


class Network:
    def __init__(self, cfg, scenario, dt=5.0, rng=None):
        self.cfg = cfg
        self.dt = dt
        d = cfg.get("parametros", {})
        defaults = {
            "cap_pista_vehh": d.get("cap_pista_vehh", 2000),
            "onda_kmh": d.get("onda_kmh", 20),
            "dens_jam_vehkm_pista": d.get("dens_jam_vehkm_pista", 140),
            "caida_cap": d.get("caida_cap", 0.08),
        }
        self.links = {lid: Link(lid, lc, dt, defaults) for lid, lc in cfg["enlaces"].items()}
        self.nodes = cfg["nodos"]
        self.scenario = scenario
        self.rng = rng or np.random.default_rng(0)
        # capacidad extra (medida de infraestructura)
        for lid, mult in scenario.get("cap_mult", {}).items():
            self.links[lid].cap_mult = mult
        for L in self.links.values():
            L.cap_base = L.cap_mult
        # restricciones temporales de capacidad (p.ej. detencion en doble fila frente a colegios)
        anular = set(scenario.get("anular_restricciones", []))
        self.temporal = [r for r in cfg.get("restricciones_temporales", []) if r["id"] not in anular]
        # origenes
        self.sources = {}
        for oid, oc in cfg["origenes"].items():
            self.sources[oid] = {
                "link": oc["enlace"], "buffer": 0.0, "wait": 0.0,
                "aledana": bool(oc.get("aledana", True)), "nombre": oc.get("nombre", oid),
                "grupo": oc.get("grupo", "origen"),
                "profile": np.array(scenario["demanda"][oid], dtype=float),
                "generated": 0.0, "max_buffer": 0.0,
            }
        self.bin_s = cfg["demanda"]["intervalo_min"] * 60
        self.sinks = {}
        for nid, nd in self.nodes.items():
            if nd["tipo"] == "destino":
                for lid in nd["entra"]:
                    self.sinks[lid] = {"node": nid, "count": 0.0}
        self.completed = 0.0
        # control
        self.signals = {}
        for nid, nd in self.nodes.items():
            if "semaforo" in nd:
                s = nd["semaforo"]
                fases = s["fases"]
                self.signals[nid] = {
                    "ciclo": s["ciclo_s"], "perdido": s.get("perdido_s", 10),
                    "fases": fases,
                    # verde minimo: el escenario puede fijarlo para sus semaforos adaptativos (C2)
                    "verde_min": (scenario.get("verde_min_s") if nid in scenario.get("semaforos_adaptativos", []) else None) or s.get("verde_min_s", 12),
                    "split": np.array([f["split"] for f in fases], dtype=float),
                    "sat": s.get("sat_pista_vehh", 1800),
                    "t_next": 0.0,
                    "adaptativo": nid in scenario.get("semaforos_adaptativos", []),
                    "peso_aledana": scenario.get("peso_aledana", 1.0),
                    # peso por enlace (opcional): reemplaza a peso_aledana en ese enlace
                    "peso_enlace": scenario.get("peso_enlace", {}) or {},
                }
        self.meters = {}
        for lid, mc in scenario.get("ramp_metering", {}).items():
            self.meters[lid] = {
                "aguas_abajo": mc["aguas_abajo"], "rate": mc.get("r_max", 1800),
                "r_min": mc.get("r_min", 300), "r_max": mc.get("r_max", 1800),
                "K": mc.get("K", 70), "dens_obj": mc.get("dens_obj", 25),
                "override": mc.get("override_ocup", 0.8), "t_next": 0.0,
                "periodo": mc.get("periodo_s", 30),
                "celdas": mc.get("celdas_medicion", "primeras"),
                "cuello": mc.get("detector_cola"),
            }
        self.t = 0.0

    # ---------------- control -----------------
    def _update_signals(self):
        for nid, s in self.signals.items():
            if self.t < s["t_next"]:
                continue
            s["t_next"] = self.t + s["ciclo"]
            if not s["adaptativo"]:
                continue
            # max-pressure: presion = ocupacion de entradas - ocupacion de salidas de cada fase
            pres = []
            for f in s["fases"]:
                p = 0.0
                for lid in f["entradas"]:
                    L = self.links[lid]
                    # proteccion de calles vecinas: la presion de entradas aledanas pesa mas
                    w = s["peso_enlace"].get(lid, s["peso_aledana"] if L.aledana else 1.0)
                    p += L.occupancy() * L.lanes * L.cap_mult * w   # pistas efectivas (B7)
                for lid in f.get("salidas", []):
                    L = self.links[lid]
                    p -= L.occupancy() * L.lanes * L.cap_mult
                pres.append(max(p, 0.0) + 1e-3)
            pres = np.array(pres)
            usable = s["ciclo"] - s["perdido"]
            gmin = s["verde_min"]
            extra = usable - gmin * len(pres)
            g = gmin + extra * pres / pres.sum()
            s["split"] = g / usable

    def _signal_cap(self, nid, lid):
        s = self.signals[nid]
        usable = s["ciclo"] - s["perdido"]
        for f, sp in zip(s["fases"], s["split"]):
            if lid in f["entradas"]:
                L = self.links[lid]
                gratio = sp * usable / s["ciclo"]
                # descarga por pistas efectivas: el ensanche agrega pistas en la linea de detencion (B7)
                return L.lanes * L.cap_mult * s["sat"] / 3600 * self.dt * gratio
        return None

    def _update_meters(self):
        for lid, m in self.meters.items():
            if self.t < m["t_next"]:
                continue
            m["t_next"] = self.t + m["periodo"]
            down = self.links[m["aguas_abajo"]]
            sl = slice(0, min(3, down.nc)) if m["celdas"] == "primeras" else slice(max(0, down.nc - 3), down.nc)
            dens = down.density_vehkm_lane(sl)
            r = m["rate"] + m["K"] * (m["dens_obj"] - dens)
            if m["cuello"]:
                # deteccion de cola aguas arriba del cuello de botella (ultimas celdas):
                # si el merge ya esta en cola, ALINEA ve densidad baja aguas abajo
                # (caida de capacidad) y liberaria; aqui se fuerza restriccion.
                U = self.links[m["cuello"]]
                du = U.density_vehkm_lane(slice(max(0, U.nc - 2), U.nc))
                kc = U.kc * 1000 / U.lanes   # du ya es por pista efectiva
                if du > kc * 1.05:
                    r = r - m["K"] * (du - kc)
            r = min(max(r, m["r_min"]), m["r_max"])
            R = self.links[lid]
            if R.queue_m() >= m["override"] * R.length:
                r = m["r_max"]   # queue override: no dejar que la fila salga del ramal
            m["rate"] = r

    # ---------------- paso -----------------
    def demand_rate(self, src):
        b = int(self.t // self.bin_s)
        prof = src["profile"]
        return prof[b] / 3600 if b < len(prof) else 0.0

    def step(self):
        dt = self.dt
        if self.temporal:
            tm = self.t / 60
            for L in self.links.values():
                L.cap_mult = L.cap_base
            for r in self.temporal:
                if r["desde_min"] <= tm < r["hasta_min"]:
                    self.links[r["enlace"]].cap_mult *= r["cap_mult"]
        self._update_signals()
        self._update_meters()
        S = {lid: L.sending() for lid, L in self.links.items()}
        R = {lid: L.receiving() for lid, L in self.links.items()}
        inflow = {lid: np.zeros(L.nc) for lid, L in self.links.items()}
        outflow = {lid: np.zeros(L.nc) for lid, L in self.links.items()}
        # flujo interno de cada enlace
        for lid, L in self.links.items():
            if L.nc > 1:
                f = np.minimum(S[lid][:-1], R[lid][1:])
                outflow[lid][:-1] = f
                inflow[lid][1:] = f
        # origenes
        for oid, src in self.sources.items():
            arr = self.demand_rate(src) * dt
            src["generated"] += arr
            src["buffer"] += arr
            lid = src["link"]
            q = min(src["buffer"], R[lid][0])
            src["buffer"] -= q
            src["wait"] += src["buffer"] * dt
            src["max_buffer"] = max(src["max_buffer"], src["buffer"])
            inflow[lid][0] += q
            R[lid][0] -= q
        # nodos
        for nid, nd in self.nodes.items():
            if nd["tipo"] == "destino":
                for lid in nd["entra"]:
                    q = S[lid][-1]
                    cap = nd.get("cap_vehh")
                    if cap:
                        q = min(q, cap / 3600 * dt)
                    outflow[lid][-1] += q
                    self.sinks[lid]["count"] += q
                    self.completed += q
                continue
            self._node_flow(nid, nd, S, R, inflow, outflow)
        # actualizar
        for lid, L in self.links.items():
            fft = (outflow[lid] * L.Lc / L.vf).sum()
            L.n = L.n + inflow[lid] - outflow[lid]
            L.n[L.n < 0] = 0.0
            L.vht += L.n.sum() * dt
            L.fft += fft
            L.out_total += outflow[lid][-1]
            L.in_total += inflow[lid][0]
        self.t += dt

    def _node_flow(self, nid, nd, S, R, inflow, outflow):
        ins = nd["entra"]
        outs = nd["sale"]
        giros = nd.get("giros", {})
        dem = {}
        prio = {}
        for i in ins:
            s = S[i][-1]
            if nid in self.signals:
                c = self._signal_cap(nid, i)
                if c is not None:
                    s = min(s, c)
            if i in self.meters:
                s = min(s, self.meters[i]["rate"] / 3600 * self.dt)
            beta = giros.get(i, {outs[0]: 1.0} if len(outs) == 1 else None)
            if beta is None:
                raise ValueError(f"Nodo {nid}: faltan giros para {i}")
            dem[i] = {j: s * b for j, b in beta.items()}
            prio[i] = nd.get("prioridad", {}).get(i, self.links[i].lanes)
        ratio = {i: 1.0 for i in ins}
        rat_ij = {i: {} for i in ins}
        # caida de capacidad en la descarga de una cola en merge: si alguna entrada
        # esta congestionada en su ultima celda, la salida descarga a (1-drop)*Q
        congested = any(self.links[i].n[-1] / self.links[i].Lc > self.links[i].kc * self.links[i].cap_mult * 1.05 for i in ins)
        for j in outs:
            Rj = R[j][0]
            if congested and len(ins) > 1:
                Lj = self.links[j]
                Rj = min(Rj, Lj.Q * Lj.cap_mult * (1 - Lj.drop))
            req = {i: dem[i].get(j, 0.0) for i in ins if dem[i].get(j, 0.0) > 1e-12}
            tot = sum(req.values())
            if tot <= Rj or tot <= 0:
                continue
            # reparto por prioridad con relleno (water filling)
            alloc = {}
            remaining = Rj
            active = dict(req)
            while active:
                ptot = sum(prio[i] for i in active)
                share = {i: remaining * prio[i] / ptot for i in active}
                done = {i for i in active if active[i] <= share[i]}
                if not done:
                    for i in active:
                        alloc[i] = share[i]
                    break
                for i in done:
                    alloc[i] = active[i]
                    remaining -= active[i]
                    del active[i]
            for i, a in alloc.items():
                ratio[i] = min(ratio[i], a / req[i])
                rat_ij[i][j] = a / req[i]
        fifo = nd.get("fifo", 1.0)
        for i in ins:
            tot_i = 0.0
            for j, d in dem[i].items():
                # FIFO parcial: en vias multipista, la fila de un ramal de salida no
                # bloquea por completo a quienes siguen derecho (fifo=1 bloqueo total).
                rij = rat_ij[i].get(j, 1.0)
                q = d * (fifo * ratio[i] + (1 - fifo) * rij)
                inflow[j][0] += q
                tot_i += q
            outflow[i][-1] += tot_i

    # ---------------- estado -----------------
    def in_network(self):
        return sum(L.n.sum() for L in self.links.values())

    def in_buffers(self):
        return sum(s["buffer"] for s in self.sources.values())
