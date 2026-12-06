"""Corre todo con un comando: reportes CTM de ambos nudos + JSON del visor (punta AM y día completo 24 h).

Uso (desde la raiz del repo):  python -m gemelo.todo [--mc 10]
"""
import argparse, os, sys
from .scenario import load_config
from .report import run_all, build_report
from . import export_web

CONFIGS = ["configs/kennedy_manquehue.yaml",      # caso principal
           "configs/vespucio_norte_ruta5.yaml"]   # referencia / metrica


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=10)
    ap.add_argument("--web", default="visor/public/data")
    a = ap.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # raiz del repo
    for c in CONFIGS:
        cfg = load_config(c)
        out = os.path.join("resultados", os.path.splitext(os.path.basename(c))[0])
        det, mc = run_all(cfg, n_mc=a.mc)
        comp = build_report(cfg, det, mc, out)
        print(f"\n== {cfg['nombre']} ==")
        print(comp[["etiqueta", "completados_punta", "pendientes_punta", "demora_total_vehh",
                    "demora_aledanas_vehh", "no_desplaza_taco"]].round(1).to_string(index=False))
        print(f"Reporte: {out}/reporte.html")
    sys.argv = ["export_web", *CONFIGS, "--out", a.web]
    export_web.main()
    # Kennedy: punta PM con metering y ensanche, y ahorro absoluto (lee comparacion.csv y dia/periodos.csv)
    from . import punta_pm, ahorro
    punta_pm.correr(CONFIGS[0], verbose=False)
    sys.argv = ["ahorro", CONFIGS[0]]
    ahorro.main()
    # copia a dist/ si el visor ya esta construido
    dist = os.path.join("visor", "dist", "data")
    if os.path.isdir(dist):
        import shutil
        keys = [os.path.splitext(os.path.basename(c))[0] for c in CONFIGS]
        fcd = [f for f in os.listdir(a.web) if (f.startswith("fcd_") and f.endswith(".min.json")) or f.startswith("evidencia_")]
        dia = [k + "_dia.json" for k in keys if os.path.exists(os.path.join(a.web, k + "_dia.json"))]
        for f in ["index.json"] + [k + ".json" for k in keys] + fcd + dia:
            shutil.copy(os.path.join(a.web, f), dist)
        if os.path.isdir(os.path.join(a.web, "fcd_dia")):
            shutil.copytree(os.path.join(a.web, "fcd_dia"), os.path.join(dist, "fcd_dia"), dirs_exist_ok=True)
        print(f"JSON copiados tambien a {dist}")


if __name__ == "__main__":
    main()
