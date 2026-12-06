"""Ficha de costos, permisos, incentivos y riesgos para un círculo de "Explorar Santiago".

Las cifras salen solo de configs/catalogo_medidas.yaml y del resumen de la simulación. La IA
(Gemini, luego Groq) solo redacta el texto; si escribe un número que no está en los datos, o si no
hay clave o red, se usa una plantilla determinista. Contrato: api/CONTRATO.md (Ficha).

Uso: python -m gemelo.analista red.json [resumen.json]
"""
from __future__ import annotations
import json, os, re, sys, urllib.request

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGO = os.path.join(RAIZ, "configs", "catalogo_medidas.yaml")
TIMEOUT_S = 25


def cargar_catalogo(path=CATALOGO):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _contexto(red):
    ctx = red.get("contexto") or {}
    colegios = [c.get("dist_m") for c in ctx.get("colegios") or [] if c.get("dist_m") is not None]
    clases = {e.get("clase") for e in red.get("enlaces") or []}
    return {
        "tipo_nudo": red.get("tipo_nudo"),
        "colegio_m": min(colegios) if colegios else None,
        "autopista_concesionada": bool(ctx.get("autopista_concesionada")),
        "ramal_autopista": any(c and c.endswith("_link") and c.startswith(("motorway", "trunk")) for c in clases),
        "comuna": ", ".join(ctx.get("comunas") or []) or "la comuna",
    }


def cumple(cond, ctx):
    for k, v in (cond or {}).items():
        if k == "tipo_nudo" and ctx["tipo_nudo"] not in v:
            return False
        if k == "colegio_a_menos_de_m" and (ctx["colegio_m"] is None or ctx["colegio_m"] > v):
            return False
        if k in ("autopista_concesionada", "ramal_autopista") and ctx[k] != v:
            return False
    return True


def medidas_aplicables(red, catalogo=None):
    """Ids del catálogo cuya condición se cumple en esta red (los usa también gemelo/autoconfig.py)."""
    catalogo = catalogo or cargar_catalogo()
    ctx = _contexto(red)
    return [m for m, d in catalogo["medidas"].items() if cumple(d.get("condicion"), ctx)]


def _capex(d, n_controladores):
    c = d.get("capex_uf")
    if not c:
        return None, None, None
    n = n_controladores if c.get("por") == "controlador" else 1
    if "valor" in c:
        return c["valor"] * n, c.get("min", c["valor"]) * n, c.get("max", c["valor"]) * n
    return None, c["min"] * n, c["max"] * n


def ficha_base(red, resumen, medidas, catalogo=None):
    """Ficha determinista: cifras, permisos, incentivos y riesgos desde el catálogo."""
    catalogo = catalogo or cargar_catalogo()
    fuentes = catalogo.get("fuentes", {})
    ctx = _contexto(red)
    n_ctrl = max(1, sum(1 for n in red.get("nodos") or [] if n.get("tipo") == "semaforo"))
    filas, permisos, incentivos, riesgos = [], [], [], []
    tot = {"valor": 0, "min": 0, "max": 0, "con_dato": True}
    for m in medidas:
        d = catalogo["medidas"].get(m)
        if not d:
            continue
        v, lo, hi = _capex(d, n_ctrl)
        fuente = (d.get("capex_uf") or {}).get("fuente")
        filas.append({"id": m, "nombre": d["nombre"], "descripcion": d["descripcion"],
                      "capex_uf": v, "capex_uf_min": lo, "capex_uf_max": hi,
                      "fuente": fuentes.get(fuente, fuente)})
        if lo is None:
            tot["con_dato"] = False
        else:
            tot["min"] += lo
            tot["max"] += hi
        for p in d.get("permisos") or []:
            item = {"entidad": p["entidad"].replace("{comuna}", ctx["comuna"]), "tramite": p["tramite"],
                    "medida": d["nombre"], "fuente": fuentes.get(p.get("fuente"), p.get("fuente"))}
            if all(item["entidad"] != q["entidad"] or item["tramite"] != q["tramite"] for q in permisos):
                permisos.append(item)
        incentivos += [i for i in d.get("incentivos") or [] if i not in incentivos]
        riesgos += [r for r in d.get("riesgos") or [] if r not in riesgos]
    if ctx["autopista_concesionada"]:
        incentivos.append(catalogo["concesion"]["nota"])
    riesgos.append("Resultado exploratorio: geometría desde OSM y demanda por clase de vía, sin calibrar con conteos.")
    costos = {"capex_uf_min": tot["min"], "capex_uf_max": tot["max"],
              "nota": "Suma de las medidas con costo publicado" + ("" if tot["con_dato"] else "; hay medidas sin costo (n/d)")}
    return {"medidas": filas, "costos": costos, "permisos": permisos, "incentivos": incentivos,
            "riesgos": riesgos, "resumen": resumen or {}}


def _fmt(x):
    if x is None:
        return "n/d"
    x = round(float(x), 1)
    s = f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s[:-2] if s.endswith(",0") else s


def texto_plantilla(f, red):
    ctx = _contexto(red)
    act = (f["resumen"] or {}).get("actual") or {}
    prop = {k: v for k, v in (f["resumen"] or {}).items() if k != "actual" and isinstance(v, dict) and "demora_total_vehh" in v}
    partes = [f"Cruce en {ctx['comuna']}."]
    ev = (f["resumen"] or {}).get("evidencia") or {}
    if ev.get("estado") == "ok":
        partes.append(f"Demanda calibrada con velocidades típicas de Mapbox en {len(ev['accesos'])} accesos.")
    elif f["resumen"]:
        partes.append("Demanda supuesta por tipo de vía: no hubo velocidades observadas para calibrar.")
    if act.get("demora_total_vehh") is not None:
        partes.append(f"Demora actual en 24 h: {_fmt(act['demora_total_vehh'])} veh-h.")
    sube = False
    for n, r in prop.items():
        if r.get("demora_total_vehh") is not None:
            tras = "sin trasladar la fila" if r.get("no_traslada") else "pero traslada fila a una calle vecina"
            var = r.get("variacion_pct")
            dv = "" if var is None else f" ({'+' if var > 0 else ''}{_fmt(var)} % vs actual)"
            partes.append(f"{r.get('etiqueta') or n}: {_fmt(r['demora_total_vehh'])} veh-h{dv}, {tras}.")
            sube = sube or (var is not None and var >= 0)
    rec = (f["resumen"] or {}).get("recomendacion")
    if rec and rec in prop:
        r = prop[rec]
        partes.append(f"Recomendación: {r.get('etiqueta') or rec}, la de menor demora sin trasladar la fila.")
    elif prop and act:
        partes.append("Ninguna medida probada reduce la demora total sin trasladar la fila: se recomienda "
                      "mantener la programación actual y medir con conteos.")
    if sube:
        partes.append("Las alternativas que suben la demora redistribuyen la espera hacia la vía principal.")
    if f["medidas"]:
        partes.append("Medidas: " + "; ".join(m["nombre"] for m in f["medidas"]) + ".")
        c = f["costos"]
        partes.append(f"Inversión estimada: {_fmt(c['capex_uf_min'])} a {_fmt(c['capex_uf_max'])} UF ({c['nota'].lower()}).")
    if f["permisos"]:
        partes.append("Permisos: " + "; ".join(sorted({p["entidad"] for p in f["permisos"]})) + ".")
    return " ".join(partes)


# ---- IA (solo redacción) ----------------------------------------------------------------------

PROMPT = """Eres analista de tránsito en Santiago de Chile. Redacta en español, en 4 a 6 oraciones, una ficha
para una autoridad municipal sobre una propuesta para reducir la congestión de un cruce sin trasladar la fila
a calles vecinas. Usa SOLO los datos del JSON. No escribas ningún número que no aparezca en el JSON (ni
porcentajes calculados, ni plazos, ni montos). Si un dato es null, di que no está disponible. Menciona
costos, permisos e incentivos. Si variacion_pct de una propuesta es positivo o cero, di claramente
que no reduce la demora total. Empieza por la recomendación (campo resumen.recomendacion). Responde un JSON {"texto": "..."}.

DATOS:
"""


def _post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read())


def _gemini(datos):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    modelo = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
    r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
              {"contents": [{"parts": [{"text": PROMPT + datos}]}],
               "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
              {"x-goog-api-key": key})
    return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])["texto"]


def _groq(datos):
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None
    modelo = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    r = _post("https://api.groq.com/openai/v1/chat/completions",
              {"model": modelo, "temperature": 0.2, "response_format": {"type": "json_object"},
               "messages": [{"role": "user", "content": PROMPT + datos}]},
              {"Authorization": f"Bearer {key}"})
    return json.loads(r["choices"][0]["message"]["content"])["texto"]


_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def _numeros(s):
    out = set()
    for t in _NUM.findall(s):
        for cand in (t.replace(".", "").replace(",", "."), t.replace(",", "")):
            try:
                out.add(round(float(cand), 1))
            except ValueError:
                pass
    return out


def numeros_validos(texto, datos_json):
    """True si cada número del texto aparece en los datos (tolerando formato chileno 1.173 / 2,5)."""
    permitidos = _numeros(datos_json) | {round(float(x), 1) for x in re.findall(r"-?\d+(?:\.\d+)?", datos_json)}
    permitidos |= {round(x, 1) for x in list(permitidos)} | set(range(0, 25))  # horas y conteos chicos
    for t in _NUM.findall(texto):
        vals = {round(float(c), 1) for c in (t.replace(".", "").replace(",", "."), t.replace(",", "")) if re.fullmatch(r"\d+(\.\d+)?", c)}
        if vals and not vals & permitidos:
            return False
    return True


def analizar(red, resumen=None, medidas=None, catalogo=None):
    """Ficha completa (contrato 4, campo ficha)."""
    catalogo = catalogo or cargar_catalogo()
    medidas = medidas if medidas is not None else medidas_aplicables(red, catalogo)
    f = ficha_base(red, resumen, medidas, catalogo)
    datos = json.dumps({"contexto": red.get("contexto"), "tipo_nudo": red.get("tipo_nudo"), **f},
                       ensure_ascii=False, default=str)
    f["texto"], f["generado_por"] = texto_plantilla(f, red), "plantilla"
    for nombre, fn in (("gemini", _gemini), ("groq", _groq)):
        try:
            t = fn(datos)
        except Exception as e:  # red, cuota o formato: se prueba el siguiente
            f.setdefault("avisos", []).append(f"{nombre}: {type(e).__name__}")
            continue
        if t and numeros_validos(t, datos):
            f["texto"], f["generado_por"] = t.strip(), nombre
            break
        if t:
            f.setdefault("avisos", []).append(f"{nombre}: texto con cifras fuera de los datos, descartado")
    return f


def main():
    red = json.load(open(sys.argv[1], encoding="utf-8"))
    resumen = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else None
    print(json.dumps(analizar(red, resumen), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
