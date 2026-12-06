#!/usr/bin/env bash
# Pipeline completo SUMO para un caso: actual y propuesta con la misma demanda, rutas y semilla.
# Uso: ./correr_todo.sh kennedy_manquehue [ruta.osm]
set -euo pipefail
cd "$(dirname "$0")"
CASO=${1:-kennedy_manquehue}
CFG=../configs/$CASO.yaml
if [ $# -ge 2 ]; then python construir_red.py --config "$CFG" --osm "$2"; else python construir_red.py --config "$CFG"; fi
for ESC in actual propuesta; do
  # la propuesta usa su propia red si cambia la geometria (ensanche); con --osm se usa la red real
  if [ $# -lt 2 ] && [ "$ESC" != actual ]; then python construir_red.py --config "$CFG" --escenario "$ESC"; fi
  python demanda.py --config "$CFG" --escenario "$ESC"
  python correr.py --config "$CFG" --escenario "$ESC" --ventana 07:30-08:00
done
python comparar.py --config "$CFG" --escenarios actual,propuesta
