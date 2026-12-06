"""Figura O3: razón v/v_libre por enlace y franja, observado vs CTM base vs mejor ajuste.

Lee la salida de `calibrar_ctm.py` (barrido principal).
Uso (desde la raíz del repo):
  python evidence/scripts/figura_calibracion.py resultados/qc_oscar/calibracion
"""
import os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

FORMA_BASE = "[0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 0.95, 0.85, 0.7, 0.6, 0.5]"
FORMA_TARDE = "[0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 1.0, 0.95, 0.85, 0.7]"
ESC_BASE = "[0.1, 0.3, 0.7, 1.0, 1.0, 0.8, 0.3, 0.1, 0.05, 0.05, 0.05, 0.05]"
ESC_TARDE = "[0.05, 0.05, 0.1, 0.3, 0.7, 1.0, 1.0, 0.8, 0.3, 0.1, 0.05, 0.05]"
CASOS = {
    "CTM base (YAML actual)": dict(ok=4800, roff='{"K_mid": 0.8, "R_off": 0.2}', forma=FORMA_BASE, esc=ESC_BASE, dk=5200),
    "CTM mejor ajuste": dict(ok=4800, roff='{"K_mid": 0.9, "R_off": 0.1}', forma=FORMA_TARDE, esc=ESC_TARDE, dk=5200),
}
ENLACES = [("K_up", "Kennedy expresa, oriente de Manquehue"), ("K_dn", "Kennedy expresa, poniente de Manquehue"),
           ("R_off", "Salida Kennedy → Manquehue"), ("MQS_up", "Manquehue al sur, acceso norte"),
           ("MQS_mid", "Manquehue al sur, puente"), ("MQN_up", "Manquehue al norte, acceso sur")]


def main(carpeta):
    v = pd.read_csv(os.path.join(carpeta, "velocidades_ctm.csv.gz"))
    fig, axs = plt.subplots(2, 3, figsize=(13, 6.5), sharey=True)
    for ax, (lid, nombre) in zip(axs.flat, ENLACES):
        obs = None
        for etiqueta, c in CASOS.items():
            s = v[(v["origenes.O_K.punta_vehh"] == c["ok"]) & (v["nodos.N1.giros.K_up"] == c["roff"]) &
                  (v["demanda.forma"] == c["forma"]) & (v["origenes.O_ESC.forma"] == c["esc"]) &
                  (v["nodos.D_K.cap_vehh"] == c["dk"]) & (v["enlace"] == lid)].sort_values("franja")
            ax.plot(s["hora"], s["razon_ctm"], marker="o", ms=3,
                    ls="--" if "base" in etiqueta else "-", label=etiqueta)
            obs = s
        ax.plot(obs["hora"], obs["razon_obs"], color="black", lw=2.2, label="Observado (Mapbox, lun–vie)")
        ax.set_title(f"{lid}: {nombre}", fontsize=9)
        ax.set_ylim(0, 1.1)
        ax.tick_params(axis="x", labelrotation=60, labelsize=7)
        ax.grid(alpha=0.3)
    for ax in axs[:, 0]:
        ax.set_ylabel("velocidad / velocidad libre")
    axs[0, 0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Kennedy × Manquehue, punta AM: velocidad relativa observada vs CTM (semana 5–11 oct 2026)", fontsize=11)
    fig.tight_layout()
    out = os.path.join(carpeta, "calibracion_velocidades.png")
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
