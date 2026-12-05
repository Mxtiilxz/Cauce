"""Uso: python -m gemelo configs/vespucio_norte_ruta5.yaml [--mc 10] [--out resultados/x]"""
import argparse, os
from .scenario import load_config
from .report import run_all, build_report


def main():
    ap = argparse.ArgumentParser(description="Gemelo digital de nudos viales")
    ap.add_argument("config")
    ap.add_argument("--mc", type=int, default=10, help="replicas Monte Carlo por escenario (0 = solo determinista)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dt", type=float, default=5.0)
    a = ap.parse_args()
    cfg = load_config(a.config)
    out = a.out or os.path.join("resultados", os.path.splitext(os.path.basename(a.config))[0])
    det, mc = run_all(cfg, n_mc=a.mc, dt=a.dt)
    comp = build_report(cfg, det, mc, out)
    cols = ["etiqueta", "completados_punta", "pendientes_punta", "demora_total_vehh", "demora_aledanas_vehh", "no_desplaza_taco"]
    print(comp[cols].round(1).to_string(index=False))
    print(f"\nReporte: {out}/reporte.html")


if __name__ == "__main__":
    main()
