# Módulo SUMO (micro) del gemelo digital

Simulación microscópica del nudo con SUMO 1.29. Lee el mismo YAML del CTM (`../configs/<caso>.yaml`).
Caso principal: Kennedy x Manquehue Norte. Vespucio x Ruta 5 queda como referencia.

## Instalar
pip install eclipse-sumo pyyaml

## Correr
./correr_todo.sh kennedy_manquehue            # red esquemática desde el YAML
./correr_todo.sh kennedy_manquehue osm/kennedy_manquehue.osm   # red real OSM

Pasos sueltos: `descargar_osm.py` -> `construir_red.py` -> `demanda.py` -> `correr.py`.

## Red real desde OSM (pendiente)
El entorno de Claude no tiene acceso a openstreetmap.org/overpass. En un PC con internet:
1. Verificar `centro` y `bbox` en `sumo_area.yaml`.
2. `python descargar_osm.py --caso kennedy_manquehue`
3. `python construir_red.py --config ../configs/kennedy_manquehue.yaml --osm osm/kennedy_manquehue.osm`
   (filtra red motorizada, une nodos de entrecruzamiento, adivina ramales, semáforos, veredas y cruces).
4. Abrir `salidas/<caso>/edges_red.csv` (o `sumo-gui`) y llenar `mapeo_osm` (enlace CTM -> edge SUMO).
5. `demanda.py` y `correr.py`.

## Salidas (`salidas/<caso>/`)
- `visor/public/data/fcd_<caso>_actual.json`: copia en formato del visor (lista plana).
- `trips_actual.json`: TripsLayer deck.gl. `{t_inicio_s, t_fin_s, trips:[{id, tipo, origen, path:[[lon,lat]], timestamps:[s]}]}`. t=0 es 06:30. Ventana y paso con `--ventana` y `--paso-trips`.
- `fcd_actual.xml.gz`: posiciones geo por segundo, todos los vehículos y peatones, 06:30-10:30.
- `kpi_actual.json`: completados, pendientes al fin de punta (09:30), demora media, demora peatonal, fila máx por enlace.
- `edgedata_actual.xml` (cada 5 min, para comparar con CTM), `summary`, `tripinfo`, `queue`.

## Supuestos
- Red esquemática: topología, largos, pistas y velocidades del YAML. Si existe `../configs/trazados/<caso>.json` (OSM real, `python -m gemelo.trazados_osm`), cada edge sigue esa polilínea y los nodos quedan en el promedio de los extremos de sus enlaces; si no, georreferencia a mano de `geo_nudos.yaml`. Largo de cada edge = `largo_m` del YAML.
- 100% autos, Krauss sigma 0.5, tau 1 s. Teleporte tras 300 s bloqueado.
- Pista de aceleración de 250 m en entradas de ramal (red esquemática).
- Semáforos: ciclo del YAML, reparto por defecto de SUMO (no los splits del YAML).
- Kennedy: colegios (250 y 200 veh/h, 07:30-08:15, detención 40 s en pista derecha), edificios (300 veh/h, 8 s) y peatones (400 pers/h por cruce, 07:15-08:30): todo SUPUESTO en `sumo_area.yaml`, reemplazar con catastro y conteos.
- Restricción aguas abajo de Kennedy (`D_K cap_vehh`) no aplicada en SUMO; vendrá del CTM vía TraCI.
- Solo escenario actual. Medidas (metering, max-pressure, incentivo) se aplican en el acople TraCI.
