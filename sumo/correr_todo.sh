#!/usr/bin/env bash
# Pipeline completo SUMO para un caso. Uso: ./correr_todo.sh kennedy_manquehue [ruta.osm]
set -euo pipefail
cd "$(dirname "$0")"
CASO=${1:-kennedy_manquehue}
CFG=../configs/$CASO.yaml
if [ $# -ge 2 ]; then python construir_red.py --config "$CFG" --osm "$2"; else python construir_red.py --config "$CFG"; fi
python demanda.py --config "$CFG"
python correr.py --config "$CFG" --ventana 07:30-08:15
