"""Demanda escolar de punta AM en Kennedy x Manquehue a partir de la matrícula oficial MINEDUC.

Método (cada factor sin fuente es [SUPUESTO] y se reporta en rango):
  autos/h = matrícula de los colegios atendidos por Manquehue al sur
            × p_auto      (fracción de alumnos que llega en auto)
            × f_norte     (fracción que llega desde el norte por Manquehue, cruzando el nudo)
            ÷ ocupación   (alumnos por auto)
            × f_hora      (fracción de las llegadas que cae en la hora punta escolar)

Entrada: CSV del Directorio Oficial de Establecimientos 2025 (MINEDUC, datos abiertos):
  https://datosabiertos.mineduc.cl/directorio-de-establecimientos-educacionales/
  -> Directorio-Oficial-EE-2025.rar -> 20250926_Directorio_Oficial_EE_2025_20250430_WEB.csv
  (no se sube a git: 3,8 MB; se descarga y descomprime a mano).

Uso (desde la raíz del repo):
  python evidence/scripts/demanda_colegios.py <ruta_csv_directorio>
Salida: evidence/data/colegios_case2.csv (colegios activos a < 2 km del nudo) y tabla en pantalla.
"""
import math, os, sys

import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NUDO = (-33.3978, -70.5714)          # Kennedy x Manquehue Norte (puente), WGS84
RADIO_M = 2000
# Colegios cuyo acceso natural desde el norte es bajar por Manquehue y cruzar el nudo
# (al sur del puente o en el mismo nudo, a < 900 m). [SUPUESTO] de selección.
ATENDIDOS_SUR = {8919: "San Pedro Nolasco", 8979: "Alemán de Santiago (Las Condes)",
                 8911: "Árabe", 24721: "Leonardo Da Vinci", 8893: "SEK Chile"}
# Colegio pegado al nudo por el norte: sus apoderados desde el sur suben por Manquehue (O_MQN).
ATENDIDOS_NORTE = {24642: "Alemán de Santiago, anexo Vitacura"}

# Factores [SUPUESTO]: (bajo, central, alto)
P_AUTO = (0.40, 0.60, 0.75)
F_NORTE = (0.20, 0.30, 0.40)
OCUPACION = (1.6, 1.4, 1.2)
F_HORA = (0.70, 0.80, 0.90)


def cargar(ruta):
    d = pd.read_csv(ruta, sep=";", encoding="utf-8-sig", low_memory=False)
    for k in ("LATITUD", "LONGITUD"):
        d[k] = pd.to_numeric(d[k].astype(str).str.replace(",", ".").str.strip(), errors="coerce")
    d = d[(d.COD_REG_RBD == 13) & (d.ESTADO_ESTAB == 1) & (d.MAT_TOTAL > 0)].copy()
    lat0, lon0 = NUDO
    d["dx_m"] = (d.LONGITUD - lon0) * math.cos(math.radians(lat0)) * 111320
    d["dy_m"] = (d.LATITUD - lat0) * 110574
    d["dist_m"] = (d.dx_m ** 2 + d.dy_m ** 2) ** 0.5
    d = d[d.dist_m < RADIO_M].sort_values("dist_m")
    d["grupo_od"] = d.RBD.map(lambda r: "escolar_sur (O_ESC)" if r in ATENDIDOS_SUR
                              else "escolar_norte (parte de O_MQN)" if r in ATENDIDOS_NORTE else "fuera")
    return d[["RBD", "NOM_RBD", "NOM_COM_RBD", "COD_DEPE2", "PAGO_MENSUAL", "MAT_TOTAL",
              "LATITUD", "LONGITUD", "dist_m", "dx_m", "dy_m", "grupo_od"]].round(
        {"dist_m": 0, "dx_m": 0, "dy_m": 0})


def autos_h(matricula, i):
    return matricula * P_AUTO[i] * F_NORTE[i] / OCUPACION[i] * F_HORA[i]


def main(ruta):
    c = cargar(ruta)
    out = os.path.join(RAIZ, "evidence", "data", "colegios_case2.csv")
    c.to_csv(out, index=False)
    pd.set_option("display.width", 200)
    print(c[["RBD", "NOM_RBD", "MAT_TOTAL", "PAGO_MENSUAL", "dist_m", "grupo_od"]].to_string(index=False))
    for grupo in ("escolar_sur (O_ESC)", "escolar_norte (parte de O_MQN)"):
        m = int(c.loc[c.grupo_od == grupo, "MAT_TOTAL"].sum())
        b, ce, a = (autos_h(m, i) for i in range(3))
        print(f"\n{grupo}: matrícula {m} -> autos/h bajo {b:.0f} / central {ce:.0f} / alto {a:.0f}")
    print(f"\nCSV: {out}")


if __name__ == "__main__":
    main(sys.argv[1])
