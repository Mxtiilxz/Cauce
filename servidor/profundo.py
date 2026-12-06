"""Rescate de cruces que red_osm deja como no soportados y mensajes claros para el usuario.

- simplificar(red): nudos de calzadas separadas que OSM parte en 5+ brazos (dos calzadas de la misma calle
  con rumbo parecido) se juntan por nombre y rumbo; si quedan 3 o 4 brazos, se simula como un cruce.
  Si OSM no marca semáforo pero cruzan dos vías principales, se supone semaforizado (SUPUESTO).
- motivo(red): una frase corta de por qué no se puede simular y qué faltaría.
- nudo_calibrado(lon, lat, radio): si el círculo toca Kennedy x Manquehue o Vespucio x Ruta 5, el nudo
  calibrado del gemelo (no se recalcula nada).
"""
from __future__ import annotations
import copy, math

ANG = 50          # grados: dos calzadas de la misma calle en el mismo brazo
CLASES_SEMAFORO = {"primary", "secondary", "tertiary", "trunk"}

# Centros reales (configs/trazados, PR 3)
CALIBRADOS = [
    {"nudo": "kennedy_manquehue", "nombre": "Av. Presidente Kennedy x Av. Manquehue Norte", "lon": -70.5714, "lat": -33.3978},
    {"nudo": "vespucio_norte_ruta5", "nombre": "Vespucio Norte x Ruta 5 Norte", "lon": -70.7002, "lat": -33.3662},
]


def _dist_m(lon1, lat1, lon2, lat2):
    kx = 111320 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot((lon2 - lon1) * kx, (lat2 - lat1) * 110540)


def nudo_calibrado(lon, lat, radio_m):
    cand = [(d, c) for c in CALIBRADOS if (d := _dist_m(lon, lat, c["lon"], c["lat"])) <= radio_m]
    return min(cand, key=lambda x: x[0])[1] if cand else None


def _rumbo(c0, p):
    kx = math.cos(math.radians(c0[1]))
    return math.degrees(math.atan2((p[0] - c0[0]) * kx, p[1] - c0[1])) % 360


def _dif(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def _razones(red):
    return " ".join(s for s in red.get("supuestos", []) if s.startswith("nudo no soportado"))


def simplificar(red):
    """Devuelve (red simulable, nota) o (None, None) si no aplica."""
    if red.get("tipo_nudo") != "no_soportado" or not red.get("nodos"):
        return None, None
    raz = _razones(red)
    if "rotonda" in raz or "autopista" in raz or not raz:
        return None, None
    r = copy.deepcopy(red)
    nodo = r["nodos"][0]
    c0 = nodo["coord"]
    grupos = []                                   # [{nombre, rumbo, enlaces}]
    for e in r["enlaces"]:
        lejos = e["coords"][0] if e["sentido"] == "entra" else e["coords"][-1]
        rb = _rumbo(c0, lejos)
        for g in grupos:
            if g["nombre"] == e.get("nombre") and _dif(g["rumbo"], rb) < ANG:
                g["enlaces"].append(e)
                break
        else:
            grupos.append({"nombre": e.get("nombre"), "rumbo": rb, "enlaces": [e]})
    if not 3 <= len(grupos) <= 4:
        return None, None
    enlaces, entra, sale = [], [], []
    for k, g in enumerate(sorted(grupos, key=lambda g: g["rumbo"]), 1):
        for sentido, lista in (("entra", entra), ("sale", sale)):
            cand = [e for e in g["enlaces"] if e["sentido"] == sentido]
            if not cand:
                continue
            e = dict(max(cand, key=lambda e: (e["pistas"], e["largo_m"])))
            e["brazo"] = f"E{k}"
            e["id"] = f"E{k}_{'in' if sentido == 'entra' else 'out'}"
            enlaces.append(e)
            lista.append(e["id"])
    if len(entra) < 2 or not sale:
        return None, None
    notas = [f"Nudo de calzadas separadas simplificado a {len(grupos)} brazos (se juntan las calzadas de cada calle)."]
    if "sin semáforo" in raz:
        clases = {e["clase"] for e in enlaces}
        if not clases <= CLASES_SEMAFORO:
            return None, None
        notas.append("OSM no marca semáforo en este cruce; se supone semaforizado por cruzar dos vías principales.")
    r["enlaces"] = enlaces
    nodo.update({"entra": entra, "sale": sale, "tipo": "semaforo"})
    r["tipo_nudo"] = "cruce_semaforizado"
    r["supuestos"] = [s for s in r["supuestos"] if not s.startswith("nudo no soportado") and "sin enlace de" not in s]
    r["supuestos"] += ["[SUPUESTO] " + n for n in notas]
    return r, " ".join(notas)


def motivo(red):
    """Frase corta y concreta de por qué el círculo no se simula."""
    sup = " ".join(red.get("supuestos", []))
    nombres = sorted({e.get("nombre") for e in red.get("enlaces", []) if e.get("nombre")})
    calles = " y ".join(nombres[:2]) if nombres else "las vías del círculo"
    if not red.get("enlaces"):
        return "No hay vías principales (avenidas o calles colectoras) dentro del círculo. Acerca el círculo a una avenida."
    if "sin cruce a nivel" in sup:
        if "autopista" in sup:
            return (f"En el círculo solo hay autopista o enlaces a desnivel ({calles}). Por ahora simulamos cruces "
                    "a nivel con semáforo; centra el círculo en un cruce de avenidas.")
        if len(nombres) <= 1:
            return f"Solo pasa {calles} por el círculo: no hay un cruce de dos calles. Mueve el círculo hasta una intersección."
        return (f"{calles} no se cruzan a nivel dentro del círculo (pasan por arriba o por abajo, o el cruce queda fuera). "
                "Centra el círculo en la intersección.")
    if "rotonda" in sup:
        return f"El cruce de {calles} es una rotonda. Aún no simulamos rotondas; solo cruces con semáforo."
    if "autopista" in sup:
        return f"El cruce de {calles} es un enlace de autopista. Aún no simulamos enlaces; solo cruces a nivel con semáforo."
    if "brazos" in sup:
        return (f"El cruce de {calles} tiene demasiadas calzadas o calles que llegan (más de 4 brazos) y no se pudo "
                "simplificar. Prueba con un círculo más chico centrado en el cruce.")
    if "sin semáforo" in sup:
        return f"OSM no registra semáforo en el cruce de {calles} y no son dos vías principales. Por ahora simulamos cruces semaforizados."
    return f"No se pudo armar el cruce de {calles} con los datos de OpenStreetMap."


def motivo_autoconfig(err):
    t = str(err)
    if "2 fases" in t:
        return "No se distingue qué calle es la principal y cuál la secundaria para armar el semáforo de 2 fases."
    if "clase" in t:
        return "Una de las calles es de un tipo que aún no simulamos (por ejemplo, un ramal o una calle de servicio)."
    if "salidas" in t or "entrada" in t:
        return "Faltan entradas o salidas en el cruce según OpenStreetMap (calles de un solo sentido o mal conectadas)."
    return "Este cruce aún no se puede modelar automáticamente: " + t.split(": ", 1)[-1]


R_IMAN_M = 600     # distancia máxima a la que se busca un cruce simulable fuera del círculo
MAX_PRUEBAS = 25   # semáforos candidatos probados (cada red() cuesta ~5-20 ms)


def _simulable(red):
    if red.get("tipo_nudo") == "cruce_semaforizado":
        return red, None
    return simplificar(red)


def imantar(red_osm, lon, lat, radio_m):
    """Cruce simulable más cercano al centro (dentro de R_IMAN_M) cuando el círculo no tiene uno.

    Prueba los semáforos OSM cercanos, de menor a mayor distancia, re-centrando el círculo en cada uno con el
    mismo radio. Devuelve (red, nota) o (None, None). No precarga nada: usa las mismas teselas que red_osm.
    """
    _, senales, _, _ = red_osm.cargar(lon, lat, radio_m + R_IMAN_M)
    cand = sorted((d, s["c"]) for s in senales.values()
                  if (d := _dist_m(lon, lat, s["c"][0], s["c"][1])) <= radio_m + R_IMAN_M)
    vistos = []
    for d, c in cand:
        if len(vistos) >= MAX_PRUEBAS:
            break
        if any(_dist_m(c[0], c[1], v[0], v[1]) < 60 for v in vistos):
            continue
        vistos.append(c)
        r = red_osm.red(c[0], c[1], radio_m)
        simple, nota = _simulable(r)
        if simple is None:
            continue
        nodo = simple["nodos"][0]["coord"]
        nombres = sorted({e.get("nombre") for e in simple["enlaces"] if e.get("nombre")})
        calles = " y ".join(nombres[:2]) if nombres else "el cruce más cercano"
        dm = round(_dist_m(lon, lat, nodo[0], nodo[1]) / 10) * 10
        if dm > radio_m + R_IMAN_M:
            continue
        aviso = f"No había un cruce simulable en el círculo; se simuló {calles}, a {dm:.0f} m del centro marcado."
        return simple, " ".join(x for x in (aviso, nota) if x)
    return None, None
