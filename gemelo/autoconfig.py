"""Autoconfig (contrato 2 de api/CONTRATO.md): red OSM de un cruce -> cfg CTM + spec del día + supuestos.

    from gemelo.autoconfig import generar
    out = generar(red, catalogo)      # {"cfg": ..., "spec_dia": ..., "supuestos": [...]}
    scenario.run(out["cfg"], "actual"); dia.expandir(out["cfg"], out["spec_dia"])

Plantilla `cruce_semaforizado`: un nodo T1 con semáforo de 2 fases (vía principal vs secundaria), un origen
por cada enlace que entra y un destino por cada enlace que sale. Los parámetros que no vienen de OSM ni del
catálogo salen de los nudos calibrados (configs/kennedy_manquehue.yaml, configs/dia/kennedy_manquehue.yaml)
y se declaran en `supuestos`. No modifica engine, scenario, dia ni export_web: solo arma el diccionario.

Uso suelto (imprime el resumen de las corridas):
    python -m gemelo.autoconfig tests/datos/red_ejemplo.json [--catalogo configs/catalogo_medidas.yaml]
"""
from __future__ import annotations
import copy, json, math, os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_CFG = os.path.join(RAIZ, "configs", "kennedy_manquehue.yaml")
REF_DIA = os.path.join(RAIZ, "configs", "dia", "kennedy_manquehue.yaml")
CATALOGO = os.path.join(RAIZ, "configs", "catalogo_medidas.yaml")
CATALOGO_EJEMPLO = os.path.join(RAIZ, "tests", "datos", "catalogo_ejemplo.yaml")   # mientras no esté E3

# [SUPUESTO] Demanda de punta AM por pista según clase de vía, tomada de los nudos calibrados:
#   motorway: Kennedy 4.800 / 3 = 1.600; Vespucio 5.200 / 3 = 1.733 (se usa 1.600).
#   primary:  Manquehue (primary en OSM) 1.800 / 3 = 600 hacia el sur y 1.500 / 3 = 500 hacia el norte.
#   secondary: caletera de Vespucio 900 / 2 = 450; transversal 700 / 2 = 350 (se usa 450).
#   trunk: sin nudo calibrado; valor intermedio entre motorway y primary.
#   *_link: ramal Kennedy -> Manquehue 4.800 x 0,10 = 480 en 1 pista (se usa 500 en motorway/trunk y
#   300 en primary/secondary, sin referencia).
VEH_PISTA = {"motorway": 1600, "trunk": 1100, "primary": 600, "secondary": 450,
             "motorway_link": 500, "trunk_link": 500, "primary_link": 300, "secondary_link": 300}
TOPE_CAP = 0.90           # la demanda de un brazo no pasa del 90 % de su capacidad (pistas x cap_pista_vehh)
GIROS = {"recto": 0.70, "izquierda": 0.15, "derecha": 0.15}     # [SUPUESTO] sin vuelta en U
COLEGIO_MAX_M = 300
SEMAFORO = {"ciclo_s": 100, "perdido_s": 10, "verde_min_s": 15}
PROPUESTA_C2 = {"verde_min_s": 35, "peso_aledana": 2.5}         # C2: docs/RECOMENDACION_COMUN.md
ESCALA_XY_M = 250.0       # enlace_xy (solo para el mapa esquemático del reporte): 1 unidad = 250 m


def _leer_yaml(p):
    with open(p, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def cargar_catalogo(path=None):
    return _leer_yaml(path or (CATALOGO if os.path.exists(CATALOGO) else CATALOGO_EJEMPLO))


def _local(c0, p):
    """[lon, lat] -> metros (este, norte) desde c0."""
    return ((p[0] - c0[0]) * 111_320 * math.cos(math.radians(c0[1])), (p[1] - c0[1]) * 111_320)


def _rumbo(c0, a, b):
    (x0, y0), (x1, y1) = _local(c0, a), _local(c0, b)
    return math.degrees(math.atan2(y1 - y0, x1 - x0))


def _giro(c0, e_in, e_out):
    """Tipo de movimiento de e_in a e_out según el ángulo (antihorario = izquierda)."""
    if e_in["brazo"] == e_out["brazo"]:
        return None
    a = (_rumbo(c0, e_out["coords"][0], e_out["coords"][1]) - _rumbo(c0, e_in["coords"][-2], e_in["coords"][-1]) + 180) % 360 - 180
    if abs(a) <= 45:
        return "recto"
    if abs(a) >= 150:
        return None                                    # media vuelta: no se modela
    return "izquierda" if a > 0 else "derecha"


def _giros(c0, e_in, salidas):
    tipos = {}
    for s in salidas:
        t = _giro(c0, e_in, s)
        if t:
            tipos.setdefault(t, []).append(s["id"])
    tot = sum(GIROS[t] for t in tipos)
    return {sid: round(GIROS[t] / tot / len(ids), 4) for t, ids in tipos.items() for sid in ids}


def _cumple(cond, red, ctx):
    for k, v in (cond or {}).items():
        val = red.get("tipo_nudo") if k == "tipo_nudo" else ctx.get(k)
        if isinstance(v, bool):
            ok = bool(val) == v
        elif isinstance(v, list):
            ok = val in v
        else:
            ok = val == v
        if not ok:
            return False
    return True


def _medida(catalogo, mid):
    """Entrada del catálogo sin las claves de control (lo que va a cfg["medidas"])."""
    return {k: v for k, v in catalogo[mid].items() if k not in ("condicion", "escenario")}


def generar(red, catalogo=None):
    if red.get("tipo_nudo") != "cruce_semaforizado":
        raise ValueError(f"autoconfig: tipo_nudo {red.get('tipo_nudo')!r} no soportado (solo cruce_semaforizado)")
    catalogo = catalogo if catalogo is not None else cargar_catalogo()
    ref = _leer_yaml(REF_CFG)
    ref_dia = _leer_yaml(REF_DIA)
    c0 = red["centro"]
    nodo = red.get("nodo_central", "T1")
    sup = list(red.get("supuestos", []))
    entradas = [e for e in red["enlaces"] if e["sentido"] == "entra"]
    salidas = [e for e in red["enlaces"] if e["sentido"] == "sale"]
    if len(entradas) < 2 or not salidas:
        raise ValueError("autoconfig: el cruce necesita al menos 2 enlaces de entrada y 1 de salida")
    cap_pista = ref["parametros"]["cap_pista_vehh"]

    # --- enlaces (contrato 1 tal cual)
    enlaces = {}
    for e in red["enlaces"]:
        enlaces[e["id"]] = {"nombre": e.get("nombre") or e["id"], "largo_m": float(e["largo_m"]), "pistas": int(e["pistas"]),
                            "vel_kmh": float(e["vel_kmh"]),
                            "grupo": "autopista" if e["clase"].split("_")[0] in ("motorway", "trunk") else "local",
                            "aledana": not e.get("principal", False)}

    # --- demanda por clase y pistas, con tope de capacidad
    origenes, punta = {}, {}
    for e in entradas:
        clase = e["clase"]
        if clase not in VEH_PISTA:
            raise ValueError(f"autoconfig: clase {clase!r} no admitida en {e['id']}")
        q = VEH_PISTA[clase] * e["pistas"]
        tope = TOPE_CAP * cap_pista * e["pistas"]
        if q > tope:
            sup.append(f"{e['id']}: demanda limitada al 90 % de la capacidad ({tope:.0f} veh/h)")
            q = tope
        oid = f"O_{e['id']}"
        punta[e["id"]] = q
        origenes[oid] = {"enlace": e["id"], "punta_vehh": round(q), "nombre": e.get("nombre") or e["id"],
                         "aledana": not e.get("principal", False), "grupo": enlaces[e["id"]]["grupo"]}
    sup.append("Demanda de punta AM por pista según clase de vía (veh/h/pista: " +
               ", ".join(f"{k} {v}" for k, v in VEH_PISTA.items() if "_link" not in k) +
               "), de los nudos calibrados Kennedy y Vespucio; sin conteos")
    sup.append("Forma horaria de la punta AM: la de Kennedy (mejor ajuste O3)")

    # --- giros y semáforo de 2 fases (principal vs secundaria)
    giros = {e["id"]: _giros(c0, e, salidas) for e in entradas}
    for e in entradas:
        if not giros[e["id"]]:
            raise ValueError(f"autoconfig: {e['id']} no tiene salidas sin vuelta en U")
    sup.append("Giros 70 % recto, 15 % izquierda, 15 % derecha, sin vuelta en U (se reparten si falta un movimiento)")
    princ = [e for e in entradas if e.get("principal")]
    secun = [e for e in entradas if not e.get("principal")]
    if not princ or not secun:
        raise ValueError("autoconfig: el semáforo de 2 fases necesita brazos principales y secundarios")
    y = [max(punta[e["id"]] / (e["pistas"] * 1800) for e in g) for g in (princ, secun)]
    usable = SEMAFORO["ciclo_s"] - SEMAFORO["perdido_s"]
    smin = SEMAFORO["verde_min_s"] / usable
    sp = [min(1 - smin, max(smin, v / sum(y))) for v in y]
    sp = [round(sp[0], 3), round(1 - round(sp[0], 3), 3)]
    sal_ids = [s["id"] for s in salidas]
    nodos = {nodo: {"tipo": "nodo", "entra": [e["id"] for e in entradas], "sale": sal_ids, "giros": giros,
                    "semaforo": {**SEMAFORO, "fases": [
                        {"entradas": [e["id"] for e in princ], "salidas": sal_ids, "split": sp[0]},
                        {"entradas": [e["id"] for e in secun], "salidas": sal_ids, "split": sp[1]}]}}}
    for s in salidas:
        nodos[f"D_{s['id']}"] = {"tipo": "destino", "entra": [s["id"]]}
    sup.append("Semáforo de 2 fases (principal / secundaria), ciclo 100 s, perdido 10 s, verde mínimo 15 s, "
               f"splits proporcionales a la razón flujo/saturación de cada fase ({sp[0]:.2f} / {sp[1]:.2f})")

    # --- colegio a menos de 300 m: apoderados y zona escolar, como en Kennedy
    ctx = dict(red.get("contexto") or {})
    colegios = [c for c in ctx.get("colegios") or [] if c.get("dist_m", 1e9) < COLEGIO_MAX_M]
    ctx["colegios"] = colegios
    restricciones = []
    esc_spec = None
    if colegios:
        col = min(colegios, key=lambda c: c.get("dist_m", 1e9))
        cand = [s for s in salidas if not s.get("principal")] or salidas
        p = _local(c0, col["coord"])
        sal_esc = min(cand, key=lambda s: min(math.dist(p, _local(c0, q)) for q in s["coords"]))
        # los apoderados entran por la secundaria que va recto al colegio (como O_ESC por MQS_up en Kennedy)
        ent_esc = max(secun, key=lambda e: (giros[e["id"]].get(sal_esc["id"], 0), punta[e["id"]]))
        r_esc = ref["origenes"]["O_ESC"]["punta_vehh"] / ref["origenes"]["O_MQS"]["punta_vehh"]
        origenes["O_ESC"] = {"enlace": ent_esc["id"], "punta_vehh": round(r_esc * punta[ent_esc["id"]]),
                             "nombre": f"Apoderados punta escolar ({col.get('nombre', 'colegio')})", "grupo": "local",
                             "forma": list(ref["origenes"]["O_ESC"]["forma"])}
        r0 = next(r for r in ref["restricciones_temporales"] if r["id"] == "zona_escolar")
        restricciones.append({**r0, "enlace": sal_esc["id"]})
        esc_spec = next((r for r in ref_dia.get("restricciones_extra", []) if r["id"] == "zona_escolar"), None)
        esc_spec = {**esc_spec, "enlace": sal_esc["id"]} if esc_spec else None
        sup.append(f"Colegio a {col.get('dist_m', 0):.0f} m ({col.get('nombre', 'n/d')}): apoderados = "
                   f"{r_esc:.2f} x demanda de {ent_esc['id']} (razón O_ESC/O_MQS de Kennedy), forma escolar de Kennedy; "
                   f"zona escolar en {sal_esc['id']} 07:15–08:15 (y 15:30–17:00 en el día) con cap_mult {r0['cap_mult']}")

    # --- escenarios desde el catálogo
    medidas, escenarios = {}, {"actual": {"etiqueta": "Actual", "medidas": []}}

    if "medidas" in catalogo:   # formato de configs/catalogo_medidas.yaml (E3): condiciones como en analista
        from gemelo import analista
        actx = analista._contexto(red)
        catalogo = catalogo["medidas"]
        cumple = lambda cond: analista.cumple(cond, actx)
    else:                       # formato plano de tests/datos/catalogo_ejemplo.yaml
        cumple = lambda cond: _cumple(cond, red, ctx)

    def usar(mid):
        if mid not in catalogo or not cumple(catalogo[mid].get("condicion")):
            return None
        medidas[mid] = _medida(catalogo, mid)
        return dict(catalogo[mid].get("escenario") or {})

    sa = usar("semaforo_adaptativo")
    if sa is None:
        raise ValueError("autoconfig: el catálogo no trae semaforo_adaptativo aplicable; no hay propuesta")
    prop = {"etiqueta": "Propuesta (misma demanda)", "medidas": ["semaforo_adaptativo"],
            **PROPUESTA_C2, **sa, "semaforos_adaptativos": [nodo]}
    escenarios["propuesta"] = prop
    if colegios:
        be = usar("bahia_escolar")
        if be is not None:
            escenarios["propuesta_escolar"] = {**prop, **be, "etiqueta": "Propuesta + bahía escolar",
                                               "medidas": ["semaforo_adaptativo", "bahia_escolar"],
                                               "semaforos_adaptativos": [nodo],
                                               "anular_restricciones": sorted(set(be.get("anular_restricciones", [])) | {"zona_escolar"})}

    # --- geometría: trazados reales para el visor; enlace_xy esquemático para el reporte
    trazados = {e["id"]: e["coords"] for e in red["enlaces"]}
    xy = lambda p: [round(v / ESCALA_XY_M, 3) for v in _local(c0, p)]
    nombres = sorted({e.get("nombre") or e["id"] for e in princ})[:1] + sorted({e.get("nombre") or e["id"] for e in secun})[:1]
    cfg = {
        "nombre": "Exploratorio: " + " x ".join(nombres),
        "exploratorio": True,
        "parametros": copy.deepcopy(ref["parametros"]),
        "demanda": {"hora_inicio": 6.5, "intervalo_min": 15, "forma": list(ref["demanda"]["forma"]),
                    "fin_punta_min": 180, "vaciado_min": 60, "cv_ruido": 0.08},
        "porticos": {},
        "enlaces": enlaces,
        "origenes": origenes,
        "restricciones_temporales": restricciones,
        "prueba_desplazamiento": copy.deepcopy(ref["prueba_desplazamiento"]),
        "nodos": nodos,
        "origen_xy": {o: xy(trazados[oc["enlace"]][0]) for o, oc in origenes.items()},
        "enlace_xy": {lid: [xy(c[0]), xy(c[-1])] for lid, c in trazados.items()},
        "medidas": medidas,
        "escenarios": escenarios,
        "geo": {"centro": list(c0), "rot_deg": 0, "trazados": trazados},
    }

    # --- día completo: factores de Kennedy por tipo de origen, mismos periodos
    fh = ref_dia["factores_horarios"]
    spec = {"factores_horarios": {o: list(fh["O_ESC"] if o == "O_ESC" else fh["O_K"] if oc["aledana"] is False else fh["O_MQS"])
                                  for o, oc in origenes.items()},
            "restricciones_extra": [esc_spec] if esc_spec else [],
            "periodos": copy.deepcopy(ref_dia["periodos"])}
    sup.append("Día completo: factores horarios de Kennedy (O_K para la vía principal, O_MQS para la secundaria, "
               "O_ESC para apoderados), mismos periodos")
    sup.append("Demora del reporte = demora del CTM + espera en semáforo bajo saturación (término uniforme de "
               "Webster, gemelo/espera_semaforo.py); el CTM solo cuenta demora cuando un acceso se satura")
    return {"cfg": cfg, "spec_dia": spec, "supuestos": sup}


def main():
    import argparse
    from . import dia, espera_semaforo as es
    from .report import displacement_test
    ap = argparse.ArgumentParser()
    ap.add_argument("red")
    ap.add_argument("--catalogo", default=None)
    a = ap.parse_args()
    with open(a.red, encoding="utf-8") as fh:
        red = json.load(fh)
    out = generar(red, cargar_catalogo(a.catalogo))
    cfg = out["cfg"]
    # demora del CTM + espera en semáforo bajo saturación (Webster): sin ella un cruce bajo capacidad da 0
    runs = es.agregar(cfg, {n: es.correr(cfg, n) for n in cfg["escenarios"]})
    for n, r in runs.items():
        s = r["summary"]
        prueba = "" if n == "actual" else ("no traslada" if all(p["cumple"] for p in displacement_test(cfg, runs["actual"], r)) else "TRASLADA")
        print(f"{n:20s} demora {s['demora_total_con_espera_vehh']:7.1f} veh-h (CTM {s['demora_ctm_vehh']:6.1f} + "
              f"semáforo {s['espera_semaforo_vehh']:5.1f})  pendientes {s['pendientes_punta']:6.0f}  {prueba}")
    spec = out["spec_dia"]
    c24 = dia.expandir(cfg, spec)
    r24 = es.agregar(c24, {n: es.correr_dia(c24, spec, n) for n in c24["escenarios"]})
    print("día completo (veh-h con espera):", {n: round(r["summary"]["demora_total_con_espera_vehh"]) for n, r in r24.items()})
    print("\n".join("- " + x for x in out["supuestos"]))


if __name__ == "__main__":
    main()
