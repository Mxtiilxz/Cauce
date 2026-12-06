"""Semaforos SUMO desde el YAML (tarea B5) y max-pressure por TraCI (propuesta, B3).

- programa_yaml(): escribe un tlLogic por cruce con las fases y splits del YAML
  (ciclo_s, perdido_s, fases[].entradas, fases[].split). Cada fase: verde, amarillo 3 s
  y todo rojo (perdido_s / n_fases - 3). Reemplaza el reparto por defecto de netconvert.
- Peatones: un cruce peatonal tiene verde en las fases donde ninguna de las calles que
  cruza es entrada; los giros que llegan a ese cruce pasan a 'g' (ceden el paso).
- MaxPressure: cada ciclo recalcula los verdes con la misma regla del CTM
  (gemelo/engine.py): presion = sum(peso * n / (kj * L)) entradas - sum(n / (kj * L)) salidas,
  verde = verde_min + resto proporcional a la presion. peso = peso_aledana en calles vecinas
  (o peso_enlace[enlace] si el escenario lo define, igual que el CTM).
"""
import xml.etree.ElementTree as ET

AMARILLO_S = 3


def _base(edge):
    """Id del enlace del YAML: netconvert renombra los tramos de un split como '<id>.<pos>'."""
    return edge if edge.startswith(":") else edge.split(".")[0]


def _leer_red(net):
    """Conexiones semaforizadas {tl: {linkIndex: (desde, hacia, es_peaton)}} y cruces {crossing: edges}."""
    links, cruces = {}, {}
    for _, el in ET.iterparse(net):
        if el.tag == "edge" and el.get("function") == "crossing":
            cruces[el.get("id")] = [_base(x) for x in el.get("crossingEdges", "").split()]
        elif el.tag == "connection" and el.get("tl"):
            peat = el.get("from").startswith(":")
            links.setdefault(el.get("tl"), {})[int(el.get("linkIndex"))] = (
                _base(el.get("from")), _base(el.get("to")), peat)
    return links, cruces


def _estado(fase, conex, cruces, amarillo=False):
    ent = set(fase["entradas"])
    verde_cruce = {c for c, eds in cruces.items() if not (set(eds) & ent)}
    s = []
    for i in range(max(conex) + 1):
        desde, hacia, peat = conex.get(i, ("", "", False))
        if peat:   # walkingarea -> crossing
            ok = hacia in verde_cruce
            s.append(("r" if amarillo else "G") if ok else "r")
        elif desde in ent:
            if amarillo:
                s.append("y")
            else:
                cede = any(hacia in cruces[c] for c in verde_cruce)
                s.append("g" if cede else "G")
        else:
            s.append("r")
    return "".join(s)


def fases_sumo(sem, conex, cruces, verdes):
    """Lista [(duracion, estado)] para un cruce dados los verdes (s) de cada fase YAML."""
    n = len(sem["fases"])
    todo_rojo = max(0.0, sem.get("perdido_s", 10) / n - AMARILLO_S)
    out = []
    for f, g in zip(sem["fases"], verdes):
        out.append((round(g, 1), _estado(f, conex, cruces)))
        out.append((AMARILLO_S, _estado(f, conex, cruces, amarillo=True)))
        if todo_rojo > 0:
            out.append((round(todo_rojo, 1), "r" * len(out[-1][1])))
    return out


def verdes_yaml(sem):
    usable = sem["ciclo_s"] - sem.get("perdido_s", 10)
    return [f["split"] * usable for f in sem["fases"]]


def programa_yaml(cfg, net, destino, program_id="yaml"):
    """Escribe additional con tlLogic de splits fijos del YAML. Devuelve {tl: n_fases_sumo}."""
    links, cruces = _leer_red(net)
    root = ET.Element("additional")
    for nid, d in cfg["nodos"].items():
        if "semaforo" not in d or nid not in links:
            continue
        cr = {c: e for c, e in cruces.items() if c.startswith(f":{nid}_")}
        tl = ET.SubElement(root, "tlLogic", id=nid, type="static", programID=program_id, offset="0")
        for dur, st in fases_sumo(d["semaforo"], links[nid], cr, verdes_yaml(d["semaforo"])):
            ET.SubElement(tl, "phase", duration=str(dur), state=st)
    ET.indent(root)
    ET.ElementTree(root).write(destino, encoding="utf-8", xml_declaration=True)
    return links, cruces


class MaxPressure:
    """Reprograma cada ciclo los cruces adaptativos con max-pressure (regla del CTM)."""

    def __init__(self, traci, cfg, esc, net):
        self.traci = traci
        self.cfg = cfg
        self.peso = esc.get("peso_aledana", 1.0)
        self.peso_enlace = esc.get("peso_enlace") or {}
        self.verde_min = esc.get("verde_min_s")   # override del escenario, igual que el CTM
        self.kj = cfg["parametros"]["dens_jam_vehkm_pista"] / 1000.0
        self.links, cruces = _leer_red(net)
        self.cruces = {nid: {c: e for c, e in cruces.items() if c.startswith(f":{nid}_")}
                       for nid in esc.get("semaforos_adaptativos", [])}
        self.nodos = {nid: cfg["nodos"][nid]["semaforo"] for nid in esc.get("semaforos_adaptativos", [])
                      if nid in self.links}
        self.t_next = {nid: 0.0 for nid in self.nodos}
        self.tramos = {}
        for e in traci.edge.getIDList():
            if not e.startswith(":"):
                self.tramos.setdefault(_base(e), []).append(e)
        self.historial = []

    def _n_rel(self, edge):
        """n / (kj * L) sumando los tramos del enlace: equivale a occupancy*lanes del CTM."""
        largo = self.cfg["enlaces"][edge]["largo_m"]
        n = sum(self.traci.edge.getLastStepVehicleNumber(e) for e in self.tramos.get(edge, [edge]))
        return n / (self.kj * largo)

    def paso(self, t):
        for nid, sem in self.nodos.items():
            if t < self.t_next[nid]:
                continue
            self.t_next[nid] = t + sem["ciclo_s"]
            pres = []
            for f in sem["fases"]:
                p = 0.0
                for e in f["entradas"]:
                    w = self.peso_enlace.get(e, self.peso if self.cfg["enlaces"][e].get("aledana") else 1.0)
                    p += w * self._n_rel(e)
                for e in f.get("salidas", []):
                    p -= self._n_rel(e)
                pres.append(max(p, 0.0) + 1e-3)
            usable = sem["ciclo_s"] - sem.get("perdido_s", 10)
            gmin = self.verde_min or sem.get("verde_min_s", 12)
            extra = usable - gmin * len(pres)
            verdes = [gmin + extra * p / sum(pres) for p in pres]
            fases = fases_sumo(sem, self.links[nid], self.cruces[nid], verdes)
            T = self.traci.trafficlight
            logic = T.Logic("maxp", 0, 0, [T.Phase(d, s) for d, s in fases])
            T.setProgramLogic(nid, logic)
            T.setProgram(nid, "maxp")
            T.setPhase(nid, 0)
            self.historial.append({"t_s": t, "nodo": nid, **{f"verde_f{i}": round(v, 1) for i, v in enumerate(verdes)}})
