"""Paso 1 (correr en un equipo con internet abierto): descarga OSM del enlace.

Uso: python descargar_osm.py --bbox S,W,N,E --salida osm/vespucio_ruta5.osm
Por defecto toma el bbox de sumo_area.yaml segun --caso.
Solo baja vias motorizadas (motorway/trunk/primary/secondary/tertiary y sus _link).
"""
import argparse, urllib.parse, urllib.request
from pathlib import Path
import yaml

AQUI = Path(__file__).resolve().parent
SERVIDORES = ["https://overpass-api.de/api/interpreter",
              "https://overpass.kumi.systems/api/interpreter"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caso", default="vespucio_norte_ruta5")
    ap.add_argument("--bbox", help="S,W,N,E (sobrescribe sumo_area.yaml)")
    ap.add_argument("--salida")
    a = ap.parse_args()
    area = yaml.safe_load(open(AQUI / "sumo_area.yaml", encoding="utf-8"))[a.caso]
    bbox = a.bbox or ",".join(str(v) for v in area["bbox"])
    q = (f'[out:xml][timeout:120];(way["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"]({bbox}););'
         '(._;>;);out body;')
    salida = Path(a.salida or AQUI / "osm" / f"{a.caso}.osm")
    salida.parent.mkdir(parents=True, exist_ok=True)
    for s in SERVIDORES:
        try:
            data = urllib.parse.urlencode({"data": q}).encode()
            with urllib.request.urlopen(s, data=data, timeout=180) as r:
                salida.write_bytes(r.read())
            print("OK", salida, salida.stat().st_size, "bytes desde", s)
            return
        except Exception as e:
            print("fallo", s, e)
    raise SystemExit("No se pudo descargar OSM. Alternativa: exportar el bbox en openstreetmap.org (Exportar) y guardarlo en " + str(salida))

if __name__ == "__main__":
    main()
