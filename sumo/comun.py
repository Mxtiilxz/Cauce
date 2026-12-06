"""Utilidades comunes del modulo SUMO (rutas, lectura de config)."""
import os, sys, math
from pathlib import Path
import yaml

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent

if "SUMO_HOME" not in os.environ:
    try:
        import sumo  # paquete pip eclipse-sumo
        os.environ["SUMO_HOME"] = sumo.SUMO_HOME
    except Exception:
        pass


def cargar_config(ruta):
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def cargar_config_dia(ruta, escenario):
    """cfg de 24 h (hora_inicio 0) con la misma construcción que el CTM del día (gemelo/dia.py):
    la ventana AM del YAML tal cual y configs/dia/<nudo>.yaml fuera de ella."""
    sys.path.insert(0, str(RAIZ))
    from gemelo import dia
    spec = dia.cargar_spec(str(ruta))
    if spec is None:
        raise SystemExit(f"Sin configs/dia para {ruta}")
    return dia.cfg_escenario(dia.expandir(cargar_config(ruta), spec), spec, escenario)


def nombre_caso(ruta_cfg):
    return Path(ruta_cfg).stem


def dir_salida(ruta_cfg):
    d = AQUI / "salidas" / nombre_caso(ruta_cfg)
    d.mkdir(parents=True, exist_ok=True)
    return d


def local_a_geo(x_m, y_m, lat0, lon0):
    """Metros locales (este, norte) -> lon/lat (aprox. equirectangular, error <1 m en 5 km)."""
    lat = lat0 + y_m / 111_320.0
    lon = lon0 + x_m / (111_320.0 * math.cos(math.radians(lat0)))
    return lon, lat
