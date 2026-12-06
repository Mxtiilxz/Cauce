"""Flujo de "Explorar Santiago": círculo -> red OSM -> config CTM -> 24 h -> no traslado -> ficha.

Encadena módulos de Oscar (gemelo/red_osm.py) y Benjamín (gemelo/autoconfig.py) con el gemelo
existente (dia.py, export_web.py, report.py) y gemelo/analista.py. Si un módulo aún no existe,
responde en modo demostración con la red de ejemplo y el JSON de Kennedy (estado "demo").
Contrato: api/CONTRATO.md.
"""
from __future__ import annotations
import hashlib, json, os, tempfile, time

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
    return out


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


def _simular(red, key):
    from gemelo import autoconfig, dia, export_web, espera_semaforo as es
    from gemelo.analista import cargar_catalogo
    from gemelo.report import displacement_test

    gen = autoconfig.generar(red, _catalogo_autoconfig(cargar_catalogo()))
    cfg, spec = gen["cfg"], gen["spec_dia"]
    _permisos_texto(cfg)
    c24 = dia.expandir(cfg, spec)
    # demora = CTM + espera en semáforo bajo saturación (sin ella un cruce bajo capacidad da 0; E2)
    runs = es.agregar(c24, {n: es.correr_dia(c24, spec, n) for n in c24["escenarios"]})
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
    medidas = sorted({m for sc in cfg["escenarios"].values() for m in sc.get("medidas", [])})
    return visor, _resumen(df, base), medidas, gen.get("supuestos", [])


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


def analizar(lon, lat, radio_m, usar_cache=True):
    t0 = time.time()
    validar(lon, lat, radio_m)
    k = clave(lon, lat, radio_m)
    if usar_cache and (c := _leer_cache(k)):
        return {**c, "cache": True}
    from gemelo import analista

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
    supuestos += red.get("supuestos", [])
    if red.get("tipo_nudo") != "cruce_semaforizado":
        ficha = analista.analizar(red, None, medidas=[])
        out = {"id": k, "estado": "no_soportado", "exploratorio": True, "red": red, "visor": None, "resumen": {},
               "ficha": ficha, "supuestos": supuestos,
               "detalle": "Por ahora se simulan cruces semaforizados a nivel; este círculo no tiene uno.",
               "duracion_s": round(time.time() - t0, 2)}
        _guardar_cache(k, out)
        return out
    try:
        from gemelo import autoconfig  # noqa: F401
        falta_auto = False
    except ImportError:
        falta_auto = True
    if not falta_auto:
        visor, resumen, medidas, sup = _simular(red, k)
    else:
        _, visor = _demo(lon, lat, radio_m)
        resumen, medidas, sup = {}, None, ["Modo demostración: falta gemelo/autoconfig.py (E2)."]
    supuestos += sup
    ficha = analista.analizar(red, resumen, medidas=medidas)
    out = {"id": k, "estado": "ok" if resumen else "demo", "exploratorio": True, "red": red, "visor": visor,
           "resumen": resumen, "ficha": ficha, "supuestos": supuestos, "duracion_s": round(time.time() - t0, 2)}
    if out["estado"] == "ok":
        _guardar_cache(k, out)
    return out
