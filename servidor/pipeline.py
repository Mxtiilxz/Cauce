"""Flujo de "Explorar Santiago": círculo -> red OSM -> config CTM -> 24 h -> no traslado -> ficha.

Encadena módulos de Oscar (gemelo/red_osm.py) y Benjamín (gemelo/autoconfig.py) con el gemelo
existente (dia.py, export_web.py, report.py) y gemelo/analista.py. Si un módulo aún no existe,
responde en modo demostración con la red de ejemplo y el JSON de Kennedy (estado "demo").
Contrato: api/CONTRATO.md.
"""
from __future__ import annotations
import copy, hashlib, json, os, tempfile, time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BBOX = {"lon": (-70.85, -70.45), "lat": (-33.65, -33.30)}   # Gran Santiago
RADIO = (150, 800)
CACHE = os.environ.get("CEROTACO_CACHE", os.path.join(tempfile.gettempdir(), "cerotaco_cache"))
SUPUESTOS_BASE = [
    "Geometría desde OpenStreetMap; pistas y velocidades por clase de vía cuando OSM no las trae.",
    "Demanda por clase de vía y perfil 24 h genérico (sin conteos).",
    "Resultado exploratorio, sin calibrar: no comparable con Kennedy x Manquehue calibrado.",
]


class EntradaInvalida(ValueError):
    pass


def validar(lon, lat, radio_m):
    if not (BBOX["lon"][0] <= lon <= BBOX["lon"][1] and BBOX["lat"][0] <= lat <= BBOX["lat"][1]):
        raise EntradaInvalida("El centro está fuera de Gran Santiago.")
    if not (RADIO[0] <= radio_m <= RADIO[1]):
        raise EntradaInvalida(f"El radio debe estar entre {RADIO[0]} y {RADIO[1]} m.")


def clave(lon, lat, radio_m):
    # ~50 m: 0,0005° de lat ≈ 55 m
    k = f"{round(lon / 0.0005) * 0.0005:.4f},{round(lat / 0.0005) * 0.0005:.4f},{int(radio_m)}"
    return hashlib.sha1(k.encode()).hexdigest()[:10]


def _leer_cache(k):
    p = os.path.join(CACHE, f"{k}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)


def _guardar_cache(k, data):
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(os.path.join(CACHE, f"{k}.json"), "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    except OSError:
        pass   # disco de solo lectura: se sigue sin caché


def _resumen(df, base):
    """Resumen del día por escenario (periodo 'dia' = suma de periodos)."""
    out = {}
    for n, g in df.groupby("escenario", sort=False):
        r = {"etiqueta": g.etiqueta.iloc[0], "demora_total_vehh": round(float(g.demora_total_vehh.sum()), 1),
             "demora_aledanas_vehh": round(float(g.demora_aledanas_vehh.sum()), 1),
             "completados": int(g.completados.sum())}
        if n != base:
            r["no_traslada"] = bool(g.no_traslada.fillna(True).all())
            r["calles_con_traslado"] = sorted({c for s in g.calles_con_traslado for c in str(s).split() if c})
        out["actual" if n == base else n] = r
    a = (out.get("actual") or {}).get("demora_total_vehh")
    for n, r in out.items():
        if n != "actual" and a:
            r["variacion_pct"] = round(100 * (r["demora_total_vehh"] - a) / a, 1)
    # recomendación: menor demora total entre las que bajan la demora y no trasladan taco
    cand = [(r["demora_total_vehh"], n) for n, r in out.items()
            if n != "actual" and r.get("no_traslada") and (r.get("variacion_pct") or 0) < 0]
    out["recomendacion"] = min(cand)[1] if cand else None
    return out


def _precalculado(k):
    """Círculos de scripts/precalcular_explorar.py: respuesta inmediata en la demo."""
    p = os.path.join(RAIZ, "visor", "public", "data", "explorar", f"{k}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return None


def _catalogo_autoconfig(cat):
    """configs/catalogo_medidas.yaml -> forma que lee gemelo/autoconfig.py (dict plano por medida;
    condición de colegio como colegios: true, porque autoconfig ya filtra colegios por distancia)."""
    out = {}
    for mid, d in cat["medidas"].items():
        cond = dict(d.get("condicion") or {})
        if cond.pop("colegio_a_menos_de_m", None) is not None:
            cond["colegios"] = True
        out[mid] = {**d, "condicion": cond}
    return out


def _permisos_texto(cfg):
    """El visor muestra permisos como lista de textos (export_web.medidas_geo)."""
    for d in (cfg.get("medidas") or {}).values():
        d["permisos"] = [p if isinstance(p, str) else f"{p.get('entidad')}: {p.get('tramite')}" for p in d.get("permisos") or []]


# Variantes del semáforo adaptativo que se prueban en cada círculo (la C2 de Kennedy es la última).
# Se elige la de menor demora total del día que no traslada taco; si ninguna cumple, la de menor demora.
VARIANTES = [
    {"peso_aledana": 1.0, "verde_min_s": 15},
    {"peso_aledana": 1.5, "verde_min_s": 25},
    {"peso_aledana": 2.5, "verde_min_s": 35},
]


VARIANTES_PROFUNDO = VARIANTES + [
    {"peso_aledana": 1.0, "verde_min_s": 25},
    {"peso_aledana": 2.0, "verde_min_s": 20},
    {"peso_aledana": 3.5, "verde_min_s": 35},
]


def _ajustar_propuesta(cfg, spec, variantes=None):
    """Prueba VARIANTES en 24 h con la misma demanda y fija la mejor en las propuestas del cfg."""
    from gemelo import dia, espera_semaforo as es
    from gemelo.report import displacement_test

    prop = cfg["escenarios"].get("propuesta")
    if prop is None:
        return None
    prueba = copy.deepcopy(cfg)
    prueba["escenarios"] = {"actual": cfg["escenarios"]["actual"]}
    variantes = variantes or VARIANTES
    for i, v in enumerate(variantes):
        prueba["escenarios"][f"v{i}"] = {**prop, **v, "etiqueta": f"Variante {i}"}
    c24 = dia.expandir(prueba, spec)
    runs = {n: es.correr_dia(c24, spec, n) for n in c24["escenarios"]}
    runs = es.agregar(c24, runs)
    df = es.resumen(c24, spec, runs)
    tot = df.groupby("escenario").demora_total_vehh.sum()
    probadas = []
    for i, v in enumerate(variantes):
        n = f"v{i}"
        ok = all(p["cumple"] for p in displacement_test(c24, runs["actual"], runs[n]))
        probadas.append({**v, "demora_total_vehh": round(float(tot[n]), 1), "no_traslada": ok})
    sin_traslado = [x for x in probadas if x["no_traslada"]]
    mejor = min(sin_traslado or probadas, key=lambda x: x["demora_total_vehh"])
    elegida = {k: mejor[k] for k in ("peso_aledana", "verde_min_s")}
    for n, sc in cfg["escenarios"].items():
        if n != "actual" and "semaforo_adaptativo" in sc.get("medidas", []):
            sc.update(elegida)
    return {"elegida": elegida, "probadas": probadas,
            "actual_vehh": round(float(tot["actual"]), 1)}


CICLOS_S = [60, 75, 90]   # candidatos de reprogramación (el actual de autoconfig es 100 s)
CICLOS_S_PROFUNDO = [50, 55, 60, 65, 70, 75, 80, 90, 110, 120]


def _con_ciclo(cfg, ciclo_s):
    c = copy.deepcopy(cfg)
    for nd in c["nodos"].values():
        if "semaforo" in nd:
            nd["semaforo"]["ciclo_s"] = ciclo_s
    c["escenarios"] = {"reprogramacion": {"etiqueta": f"Reprogramación semafórica (ciclo {ciclo_s} s)",
                                          "medidas": ["reprogramacion_semaforica"]}}
    return c


def _reprogramar(cfg, spec, c24_base, run_actual, ciclos=None):
    """Plan fijo con otro ciclo (repartos de autoconfig): prueba CICLOS_S en 24 h, misma demanda.
    Devuelve (ciclo, c24 del ciclo, corrida, demora) del de menor demora que no traslada taco, o None."""
    from gemelo import dia, espera_semaforo as es
    from gemelo.report import displacement_test

    mejor = None
    for C in ciclos or CICLOS_S:
        c24 = dia.expandir(_con_ciclo(cfg, C), spec)
        r = es.agregar(c24, {"reprogramacion": es.correr_dia(c24, spec, "reprogramacion")})["reprogramacion"]
        if not all(p["cumple"] for p in displacement_test(c24_base, run_actual, r)):
            continue
        d = r["summary"]["demora_total_vehh"]
        if mejor is None or d < mejor[3]:
            mejor = (C, c24, r, d)
    return mejor


def _ejes(red):
    """autoconfig pide brazos principales y secundarios. Si OSM marca todos iguales (dos avenidas de la
    misma jerarquía), la calle con más pistas de entrada queda como principal; empate: la primera."""
    ent = [e for e in red.get("enlaces", []) if e["sentido"] == "entra"]
    if len({bool(e.get("principal")) for e in ent}) != 1:
        return None
    pistas = {}
    for e in ent:
        n = e.get("nombre") or e["brazo"]
        pistas[n] = pistas.get(n, 0) + e["pistas"]
    if len(pistas) < 2:
        return None
    eje = max(pistas, key=lambda n: (pistas[n], -list(pistas).index(n)))
    for e in red["enlaces"]:
        e["principal"] = (e.get("nombre") or e["brazo"]) == eje
    return f"Ambas vías tienen la misma jerarquía en OSM; se toma {eje} como eje principal del semáforo (más pistas de entrada o primera listada)."


JERARQUIA = {"motorway": "autopista", "trunk": "troncal", "primary": "avenida principal", "secondary": "avenida secundaria"}

# Criterios con que Explorar elige qué calles simula cuando el círculo abarca muchas (docs/MODELO_GENERAL.md)
CRITERIOS_SELECCION = [
    "Solo vías del extracto OSM: autopistas, avenidas principales y secundarias (calles locales no entran).",
    "Nudo: el cruce a nivel entre dos calles distintas más cercano al centro (dentro del 80 % del radio); "
    "se prefiere el que tiene semáforo en OSM a menos de 35 m.",
    "Calzadas separadas: intersecciones a menos de 45 m son un mismo nudo; tramos con rumbo a menos de 40° son un mismo brazo.",
    "En cada brazo y sentido se toma el tramo de mayor jerarquía (no ramal), luego más pistas, luego más largo.",
    "Eje principal del semáforo: la vía de mayor jerarquía OSM; si empatan, la de más pistas de entrada.",
    "Las demás calles del cruce son aledañas: la prueba de no traslado vigila que su demora y fila no suban.",
    "Las velocidades medidas (Mapbox) no cambian qué calles se eligen: fijan la demanda de cada acceso.",
    "Un colegio a menos de 300 m no agrega calles: activa la punta escolar y la bahía en la secundaria.",
]


def seleccion_calles(red, evid=None):
    """Qué calles del círculo se simulan, con qué rol y por qué; y cuáles quedan fuera."""
    flujo = {}
    for a in (evid or {}).get("accesos", []) if (evid or {}).get("estado") == "ok" else []:
        flujo[a.get("enlace")] = a.get("despues_vehh")
    calles = {}
    for e in red.get("enlaces", []):
        n = e.get("nombre") or e["brazo"]
        c = calles.setdefault(n, {"calle": n, "clase": e["clase"], "principal": False, "pistas_entrada": 0,
                                  "brazos": set(), "flujo_vehh": None})
        c["principal"] |= bool(e.get("principal"))
        c["brazos"].add(e["brazo"])
        if e["sentido"] == "entra":
            c["pistas_entrada"] += e["pistas"]
            if flujo.get(e["id"]) is not None:
                c["flujo_vehh"] = (c["flujo_vehh"] or 0) + flujo[e["id"]]
    filas = []
    for c in sorted(calles.values(), key=lambda c: (not c["principal"], c["calle"])):
        jer = JERARQUIA.get(c["clase"].split("_")[0], c["clase"])
        por = [f"{jer} en OSM", f"llega al cruce por {len(c['brazos'])} brazo(s)", f"{c['pistas_entrada']} pistas de entrada"]
        if c["flujo_vehh"] is not None:
            por.append(f"{round(c['flujo_vehh'])} veh/h medidos en punta")
        filas.append({"calle": c["calle"], "rol": "Eje principal" if c["principal"] else "Aledaña (vigilada: no traslado)",
                      "por_que": ", ".join(por)})
    usadas = set(calles)
    fuera = [{"calle": c["nombre"], "por_que": ("ramal de enlace" if c["clase"].endswith("_link")
                                               else "está en el círculo pero no llega al cruce simulado")}
             for c in red.get("calles_circulo", []) if c["nombre"] not in usadas and c["nombre"] != "n/d"]
    ctx = red.get("contexto") or {}
    cols = [c for c in ctx.get("colegios") or [] if (c.get("dist_m") or 1e9) < 300]
    entorno = (f"{len(cols)} colegio(s) a menos de 300 m: se activa la punta escolar." if cols else None)
    return {"calles": filas, "fuera": fuera, "entorno": entorno, "criterios": CRITERIOS_SELECCION}


def _evidencia(red, cfg):
    """Velocidades típicas Mapbox por acceso y calibración de la demanda (gemelo/evidencia_cruce.py)."""
    from gemelo import evidencia_cruce as ev
    if not ev._token():
        return {"estado": "sin_token", "accesos": []}
    try:
        obs = ev.observar(red)
    except Exception as e:     # red, cuota o respuesta rara: se sigue con demanda por clase de vía
        return {"estado": "error", "detalle": str(e)[:200], "accesos": []}
    if not obs:
        return {"estado": "sin_dato", "accesos": []}
    return {"estado": "ok", "fuente": "Mapbox driving-traffic, patrón típico martes 03:00 y 08:00",
            "accesos": ev.calibrar(cfg, obs)}


def datos_del_estudio(red, evid, resumen):
    """Qué dato vino de qué fuente y qué datos faltan (para la ficha)."""
    ok = (evid or {}).get("estado") == "ok"
    n_acc = len((evid or {}).get("accesos", []))
    usados = [
        {"dato": "Geometría, pistas y velocidades máximas", "fuente": "OpenStreetMap (extracto Gran Santiago)"},
        {"dato": "Colegios cercanos", "fuente": "OpenStreetMap"},
        {"dato": "Demanda de punta por acceso",
         "fuente": (f"Calibrada con velocidades típicas Mapbox en {n_acc} accesos (Webster)" if ok
                    else "Supuesta por clase de vía y pistas (sin dato observado)")},
        {"dato": "Perfil horario del día", "fuente": "Forma de Kennedy x Manquehue (supuesto)"},
        {"dato": "Costos y permisos", "fuente": "Catálogo de medidas con fuente por cifra"},
    ]
    faltan = [
        {"dato": "Programación del semáforo (ciclo, fases, repartos)", "pedir_a": "UOCT (Ley de Transparencia o convenio)",
         "por_que": "Se supuso ciclo de 100 s; el ahorro de la reprogramación depende de este dato."},
        {"dato": "Conteos por movimiento en punta", "pedir_a": "Dirección de Tránsito de la comuna / SECTRA, o conteo con video",
         "por_que": "Fija la demanda y los giros (hoy 70/15/15 supuesto)."},
        {"dato": "Paraderos y frecuencias de buses", "pedir_a": "DTPM (GTFS público)",
         "por_que": "Los buses detenidos quitan capacidad a la pista derecha."},
        {"dato": "Horario y matrícula de colegios", "pedir_a": "MINEDUC (datos abiertos) y el colegio",
         "por_que": "Ajusta la punta escolar y la bahía."},
    ]
    if not ok:
        motivo = {"sin_token": "falta configurar MAPBOX_TOKEN en el servidor",
                  "error": "Mapbox no respondió", "sin_dato": "Mapbox no entregó tramos válidos"}.get((evid or {}).get("estado"), "")
        faltan.insert(0, {"dato": "Velocidades observadas por acceso", "pedir_a": "Mapbox o TomTom (API)",
                          "por_que": f"Sin ellas la demanda no se calibra ({motivo})."})
    return {"usados": usados, "faltan": faltan}


def _simular(red, key, profundo=False):
    from gemelo import autoconfig, dia, export_web, espera_semaforo as es
    from gemelo.analista import cargar_catalogo
    from gemelo.report import displacement_test

    red = copy.deepcopy(red)
    nota_eje = _ejes(red)
    gen = autoconfig.generar(red, _catalogo_autoconfig(cargar_catalogo()))
    if nota_eje:
        gen.setdefault("supuestos", []).append(nota_eje)
    cfg, spec = gen["cfg"], gen["spec_dia"]
    evid = _evidencia(red, cfg)
    _permisos_texto(cfg)
    variantes = VARIANTES_PROFUNDO if profundo else VARIANTES
    ciclos = CICLOS_S_PROFUNDO if profundo else CICLOS_S
    ajuste = _ajustar_propuesta(cfg, spec, variantes)
    c24 = dia.expandir(cfg, spec)
    # demora = CTM + espera en semáforo bajo saturación (sin ella un cruce bajo capacidad da 0; E2)
    runs = es.agregar(c24, {n: es.correr_dia(c24, spec, n) for n in c24["escenarios"]})
    rep = _reprogramar(cfg, spec, c24, runs["actual"], ciclos)
    if rep and rep[3] < runs["actual"]["summary"]["demora_total_vehh"]:
        c24["escenarios"]["reprogramacion"] = rep[1]["escenarios"]["reprogramacion"]
        runs["reprogramacion"] = rep[2]
    df = es.resumen(c24, spec, runs)
    base = next(iter(runs))
    desp = {n: ([] if n == base else displacement_test(c24, runs[base], r)) for n, r in runs.items()}
    for n, r in runs.items():
        r["summary"]["no_desplaza_taco"] = None if n == base else all(p["cumple"] for p in desp[n])
    periodos = [{"id": k, "desde_h": a, "hasta_h": b} for k, (a, b) in spec.get("periodos", {}).items()]
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = os.path.join(tmp, "configs", f"explorar_{key}.yaml")
        os.makedirs(os.path.dirname(cfg_path))
        geo_path = os.path.join(tmp, "configs", "geo_nudos.yaml")
        open(geo_path, "w").close()
        _, _, fn = export_web.export(cfg_path, tmp, geo_path=geo_path, cfg=c24, runs=runs, sufijo="_dia",
                                     desplazamiento=desp,
                                     extra={"periodos": periodos, "exploratorio": True,
                                            "resumen_periodos": df.where(df.notna(), None).to_dict("records")})
        with open(fn, encoding="utf-8") as fh:
            visor = json.load(fh)
    medidas = sorted({m for sc in c24["escenarios"].values() for m in sc.get("medidas", [])})
    resumen = _resumen(df, base)
    sup = list(gen.get("supuestos", []))
    if "reprogramacion" in runs:
        sup.append(f"Reprogramación: mismo plan de 2 fases con ciclo de {rep[0]} s (probados {ciclos} s); "
                   "repartos proporcionales a flujo/saturación como el actual.")
    if ajuste:
        resumen["ajuste"] = ajuste
        e = ajuste["elegida"]
        sup.append(f"Semáforo adaptativo ajustado entre {len(variantes)} variantes con la misma demanda: "
                   f"peso a calles aledañas {e['peso_aledana']}, verde mínimo {e['verde_min_s']} s.")
    resumen["evidencia"] = evid
    resumen["seleccion"] = seleccion_calles(red, evid)
    return visor, resumen, medidas, sup


def _demo(lon, lat, radio_m):
    """Respuesta de demostración mientras faltan red_osm/autoconfig: red de ejemplo + Kennedy precalculado."""
    with open(os.path.join(RAIZ, "tests", "datos", "red_ejemplo.json"), encoding="utf-8") as fh:
        red = json.load(fh)
    visor = None
    p = os.path.join(RAIZ, "visor", "public", "data", "kennedy_manquehue_dia.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            visor = json.load(fh)
    return red, visor


def _no_soportado(k, red, supuestos, detalle, t0, analista):
    ficha = analista.analizar(red, None, medidas=[])
    return {"id": k, "estado": "no_soportado", "exploratorio": True, "red": red, "visor": None, "resumen": {},
            "ficha": ficha, "supuestos": supuestos, "detalle": detalle, "duracion_s": round(time.time() - t0, 2)}


def analizar(lon, lat, radio_m, usar_cache=True, profundo=False):
    """profundo: más variantes y ciclos (~2-3 min) y, si el círculo no tiene cruce, busca el más cercano."""
    from servidor import profundo as pf
    t0 = time.time()
    validar(lon, lat, radio_m)
    k = clave(lon, lat, radio_m) + ("p" if profundo else "")
    if usar_cache and (c := _leer_cache(k) or _precalculado(k)):
        return {**c, "cache": True}
    from gemelo import analista

    cal = pf.nudo_calibrado(lon, lat, radio_m)
    if cal:     # datos propios: el nudo calibrado del gemelo, sin recalcular
        return {"id": k, "estado": "calibrado", "nudo": cal["nudo"], "exploratorio": False, "red": None,
                "visor": None, "resumen": {}, "ficha": None, "supuestos": [],
                "detalle": f"Este círculo incluye {cal['nombre']}, que ya está modelado y calibrado en CeroTaco. "
                           "Se abre ese nudo con sus escenarios.",
                "duracion_s": round(time.time() - t0, 2)}

    supuestos = list(SUPUESTOS_BASE)
    try:
        from gemelo import red_osm
    except ImportError:
        red_osm = None
    if red_osm is None:
        red, visor = _demo(lon, lat, radio_m)
        ficha = analista.analizar(red, None)
        out = {"id": k, "estado": "demo", "exploratorio": True, "red": red, "visor": visor, "resumen": {},
               "ficha": ficha, "supuestos": supuestos + ["Modo demostración: falta gemelo/red_osm.py (E1)."],
               "duracion_s": round(time.time() - t0, 2)}
        return out

    red = red_osm.red(lon, lat, radio_m)
    avisos = []
    if red.get("tipo_nudo") != "cruce_semaforizado":
        simple, nota = pf.simplificar(red)
        if simple is None and profundo and not red.get("nodos") and radio_m < RADIO[1]:
            # sin cruce en el círculo: buscar el más cercano en un radio mayor
            r2 = red_osm.red(lon, lat, min(RADIO[1], radio_m + 300))
            if r2.get("tipo_nudo") == "cruce_semaforizado":
                simple, nota = r2, "No había cruce dentro del círculo; se simuló el más cercano."
            else:
                simple, nota = pf.simplificar(r2)
        if simple is not None:
            red = simple
            avisos.append(nota)
    supuestos += red.get("supuestos", [])
    if red.get("tipo_nudo") != "cruce_semaforizado":
        out = _no_soportado(k, red, supuestos, pf.motivo(red), t0, analista)
        _guardar_cache(k, out)
        return out
    try:
        from gemelo import autoconfig  # noqa: F401
        falta_auto = False
    except ImportError:
        falta_auto = True
    if not falta_auto:
        try:
            visor, resumen, medidas, sup = _simular(red, k, profundo)
        except ValueError as e:   # autoconfig no sabe armar este cruce (fases, brazos, clases)
            if "autoconfig" not in str(e):
                raise
            out = _no_soportado(k, red, supuestos, pf.motivo_autoconfig(e), t0, analista)
            _guardar_cache(k, out)
            return out
    else:
        _, visor = _demo(lon, lat, radio_m)
        resumen, medidas, sup = {}, None, ["Modo demostración: falta gemelo/autoconfig.py (E2)."]
    supuestos += sup
    ficha = analista.analizar(red, resumen, medidas=medidas)
    if resumen:
        ficha["datos"] = datos_del_estudio(red, resumen.get("evidencia"), resumen)
    out = {"id": k, "estado": "ok" if resumen else "demo", "exploratorio": True, "red": red, "visor": visor,
           "resumen": resumen, "ficha": ficha, "supuestos": supuestos, "avisos": avisos, "profundo": profundo,
           "duracion_s": round(time.time() - t0, 2)}
    if out["estado"] == "ok":
        _guardar_cache(k, out)
    return out
