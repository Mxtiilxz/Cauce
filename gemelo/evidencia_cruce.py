"""Evidencia observada para un cruce cualquiera de Explorar (mismo método que Kennedy, en automático).

Para cada acceso que entra al cruce pide a Mapbox (perfil driving-traffic, patrones típicos con depart_at)
el tiempo de viaje del tramo a las 03:00 (flujo libre) y en la punta AM de un martes. La diferencia es la
demora observada por vehículo en el acceso. Con el término uniforme de Webster (el mismo de
gemelo/espera_semaforo.py) se despeja el grado de saturación x del acceso y de ahí su demanda de punta:

    d = 0,5 C (1 - λ)^2 / (1 - x λ)   ->   x = (1 - 0,5 C (1 - λ)^2 / d) / λ,   q = x · s · pistas · λ

con C el ciclo, λ = g/C de su fase y s = 1.800 veh/h/pista. Si d supera la demora con x = 1, el acceso
está saturado (x = 1, la fila la modela el CTM). Es una calibración por acceso, no por movimiento.

Necesita MAPBOX_TOKEN (variable de entorno o .env). Sin token o si Mapbox falla, devuelve None y la
demanda queda por clase de vía (supuesto de autoconfig). Una consulta por franja (todos los accesos van en
la misma ruta con waypoints; los tramos entre accesos se descartan).
"""
from __future__ import annotations
import datetime as dt
import json, math, os, urllib.error, urllib.parse, urllib.request

OFF_M = 25.0                     # puntos dentro del tramo, lejos de la intersección (como Oscar)
FRANJAS = {"libre": "03:00", "punta": "08:00"}
SAT = 1800
X_MIN, X_MAX = 0.2, 1.0
TIMEOUT_S = 20


def _hav(a, b):
    R = 6371000.0
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dla, dlo = la2 - la1, math.radians(b[0] - a[0])
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _rumbo(a, b):
    y = math.sin(math.radians(b[0] - a[0])) * math.cos(math.radians(b[1]))
    x = (math.cos(math.radians(a[1])) * math.sin(math.radians(b[1])) -
         math.sin(math.radians(a[1])) * math.cos(math.radians(b[1])) * math.cos(math.radians(b[0] - a[0])))
    return math.degrees(math.atan2(y, x)) % 360


def _punto(coords, dist):
    acc = 0.0
    for a, b in zip(coords, coords[1:]):
        d = _hav(a, b)
        if acc + d >= dist and d > 0:
            t = (dist - acc) / d
            return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], _rumbo(a, b)
        acc += d
    a, b = coords[-2], coords[-1]
    return list(b), _rumbo(a, b)


def _largo(coords):
    return sum(_hav(a, b) for a, b in zip(coords, coords[1:]))


def _limpiar(t):
    """Quita espacios, saltos de línea y comillas pegadas al copiar el token en Vercel o en .env
    (con ellos Mapbox responde 401 aunque el token sea válido)."""
    t = (t or "").strip().strip('"').strip("'").strip()
    return t or None


def _token():
    t = _limpiar(os.environ.get("MAPBOX_TOKEN"))
    if t:
        return t
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            if l.startswith("MAPBOX_TOKEN="):
                return _limpiar(l.split("=", 1)[1])
    return None


def diagnostico(probar=False):
    """Estado del token sin revelarlo: formato y, con probar=True, una consulta mínima a Mapbox."""
    crudo = os.environ.get("MAPBOX_TOKEN")
    t = _token()
    if not t:
        return {"estado": "sin_token"}
    out = {"estado": "configurado", "prefijo": t[:3], "largo": len(t),
           "limpiado": bool(crudo) and crudo != t}
    if not t.startswith(("pk.", "sk.")):
        out["aviso"] = "no parece un token de Mapbox (debe empezar con pk. o sk.)"
    if probar:
        url = ("https://api.mapbox.com/directions/v5/mapbox/driving/-70.5680,-33.4090;-70.5660,-33.4080?"
               + urllib.parse.urlencode({"overview": "false", "access_token": t}))
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as r:
                out["http"] = r.status
        except urllib.error.HTTPError as e:
            out["http"] = e.code
        except Exception as e:
            out["http"] = None
            out["detalle"] = str(e)[:120]
        out["estado"] = "ok" if out.get("http") == 200 else "rechazado"
    return out


def _martes(hora):
    hoy = dt.date.today()
    d = hoy + dt.timedelta(days=(1 - hoy.weekday()) % 7 or 7)
    return f"{d.isoformat()}T{hora}"


def _waypoints(red):
    """Dos puntos por acceso de entrada: inicio y fin del tramo, a OFF_M de cada extremo."""
    wps, accesos = [], []
    for e in red["enlaces"]:
        if e["sentido"] != "entra" or len(e["coords"]) < 2:
            continue
        L = _largo(e["coords"])
        if L < 3 * OFF_M:
            continue
        a, b = _punto(e["coords"], OFF_M), _punto(e["coords"], L - OFF_M)
        wps += [a, b]
        accesos.append({"enlace": e["id"], "nombre": e.get("nombre"), "largo_m": round(L - 2 * OFF_M)})
    return wps, accesos


def _consulta(wps, depart, token):
    q = ";".join(f"{p[0]:.6f},{p[1]:.6f}" for p, _ in wps)
    b = ";".join(f"{round(h) % 360},30" for _, h in wps)
    url = (f"https://api.mapbox.com/directions/v5/mapbox/driving-traffic/{q}?"
           + urllib.parse.urlencode({"depart_at": depart, "bearings": b, "overview": "false", "access_token": token}))
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as r:
        d = json.load(r)
    if d.get("code") != "Ok":
        raise RuntimeError(d.get("message") or d.get("code"))
    return d["routes"][0]["legs"]


def observar(red, token=None):
    """{enlace: {nombre, largo_m, v_libre_kmh, v_punta_kmh, demora_s_veh}} o None (sin token o error)."""
    token = token or _token()
    if not token:
        return None
    wps, accesos = _waypoints(red)
    if not accesos or len(wps) > 25:
        return None
    t = {}
    for k, h in FRANJAS.items():
        legs = _consulta(wps, _martes(h), token)
        t[k] = [legs[2 * i] for i in range(len(accesos))]    # legs impares = tramos entre accesos
    out = {}
    for i, a in enumerate(accesos):
        l0, l1 = t["libre"][i], t["punta"][i]
        if l0["duration"] <= 0 or l1["duration"] <= 0 or abs(l0["distance"] - a["largo_m"]) > 0.5 * a["largo_m"]:
            continue                                            # Mapbox tomó otra calzada
        D = l0["distance"]
        out[a["enlace"]] = {"nombre": a["nombre"], "largo_m": round(D),
                            "v_libre_kmh": round(3.6 * D / l0["duration"], 1),
                            "v_punta_kmh": round(3.6 * D / l1["duration"], 1),
                            "demora_s_veh": round(max(0.0, l1["duration"] - l0["duration"]), 1)}
    return out or None


def _lambda(cfg, enlace):
    for nd in cfg["nodos"].values():
        s = nd.get("semaforo")
        if not s:
            continue
        for f in s["fases"]:
            if enlace in f["entradas"]:
                return s["ciclo_s"], f["split"] * (s["ciclo_s"] - s.get("perdido_s", 10)) / s["ciclo_s"]
    return None, None


def calibrar(cfg, obs):
    """Ajusta punta_vehh de cada origen con evidencia (in situ). Devuelve filas para la ficha."""
    filas = []
    for oid, o in cfg["origenes"].items():
        ob = obs.get(o["enlace"]) if oid != "O_ESC" else None
        if not ob:
            continue
        C, lam = _lambda(cfg, o["enlace"])
        if not C:
            continue
        d = ob["demora_s_veh"]
        d0, d1 = 0.5 * C * (1 - lam) ** 2, 0.5 * C * (1 - lam)
        if d >= d1:
            x, estado = X_MAX, "saturado"
        elif d <= d0:
            x, estado = X_MIN, "holgado"
        else:
            x, estado = min(X_MAX, max(X_MIN, (1 - d0 / d) / lam)), "calibrado"
        pistas = cfg["enlaces"][o["enlace"]]["pistas"]
        q = round(x * SAT * pistas * lam)
        filas.append({"origen": oid, "enlace": o["enlace"], "nombre": ob["nombre"], "antes_vehh": o["punta_vehh"],
                      "despues_vehh": q, "x": round(x, 2), "estado": estado, **ob})
        o["punta_vehh"] = q
    return filas
