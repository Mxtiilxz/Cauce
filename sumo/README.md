# Módulo SUMO (micro) del gemelo digital

Simulación microscópica del nudo con SUMO 1.29. Lee el mismo YAML del CTM (`../configs/<caso>.yaml`).
Caso principal: Kennedy x Manquehue Norte. Vespucio x Ruta 5 queda como referencia.

## Instalar
pip install eclipse-sumo pyyaml

## Correr
./correr_todo.sh kennedy_manquehue            # red esquemática desde el YAML
./correr_todo.sh kennedy_manquehue osm/kennedy_manquehue.osm   # red real OSM

Pasos sueltos: `descargar_osm.py` -> `construir_red.py [--escenario propuesta]` -> `demanda.py --escenario <esc>` -> `correr.py --escenario <esc>` -> `comparar.py`.
Día completo (micro permanente en el visor, todos los escenarios):
```bash
python demanda.py --config ../configs/kennedy_manquehue.yaml --escenario actual --dia
python correr.py  --config ../configs/kennedy_manquehue.yaml --escenario actual --dia   # ~6-10 min por escenario
```
Escribe teselas por hora `visor/public/data/fcd_dia/<caso>/<esc>/<HH>.min.json` (formato compacto, `gemelo/export_web.py: codificar_tesela`; un punto cada ≥16 s o en giros) y borra el FCD crudo. `python -m gemelo.todo` las registra en el JSON del nudo.

`correr_todo.sh` corre actual y propuesta y escribe `salidas/<caso>/comparacion_sumo.md` (KPIs, demora y fila por enlace y prueba de no traslado).

## Red real desde OSM (pendiente)
El entorno de Claude no tiene acceso a openstreetmap.org/overpass. En un PC con internet:
1. Verificar `centro` y `bbox` en `sumo_area.yaml`.
2. `python descargar_osm.py --caso kennedy_manquehue`
3. `python construir_red.py --config ../configs/kennedy_manquehue.yaml --osm osm/kennedy_manquehue.osm`
   (filtra red motorizada, une nodos de entrecruzamiento, adivina ramales, semáforos, veredas y cruces).
4. Abrir `salidas/<caso>/edges_red.csv` (o `sumo-gui`) y llenar `mapeo_osm` (enlace CTM -> edge SUMO).
5. `demanda.py` y `correr.py`.

## Salidas (`salidas/<caso>/`)
- `visor/public/data/fcd_<caso>_<esc>.json`: copia en formato del visor (lista plana); `python -m gemelo.todo` la reduce a `.min.json`.
- Trébol (Kennedy): si el caso tiene `movimientos_visor` en `sumo_area.yaml`, los autos que salen o entran a Kennedy se dibujan sobre los ramales y lazos reales OSM (`trebol.py`; solo cambia el dibujo). Para regenerar el JSON sin volver a simular: `python trebol.py --config ../configs/kennedy_manquehue.yaml --escenario <esc>`.
- `trips_actual.json`: TripsLayer deck.gl. `{t_inicio_s, t_fin_s, trips:[{id, tipo, origen, path:[[lon,lat]], timestamps:[s]}]}`. t=0 es 06:30. Ventana y paso con `--ventana` y `--paso-trips`.
- `fcd_actual.xml.gz`: posiciones geo por segundo, todos los vehículos y peatones, 06:30-10:30.
- `kpi_actual.json`: completados, pendientes al fin de punta (09:30), demora media, demora peatonal, fila máx por enlace.
- `edgedata_actual.xml` (cada 5 min, para comparar con CTM), `summary`, `tripinfo`, `queue`.

## Supuestos
- Red esquemática: topología, largos, pistas y velocidades del YAML. Si existe `../configs/trazados/<caso>.json` (OSM real, `python -m gemelo.trazados_osm`), cada edge sigue esa polilínea y los nodos quedan en el promedio de los extremos de sus enlaces; si no, georreferencia a mano de `geo_nudos.yaml`. Largo de cada edge = `largo_m` del YAML.
- 100% autos, Krauss sigma 0.5, tau 1 s. Teleporte tras 300 s bloqueado.
- Pista de aceleración de 250 m en entradas de ramal (red esquemática).
- Semáforos (`semaforos.py`): fases, ciclo y splits del YAML (amarillo 3 s + todo rojo = `perdido_s`). Un cruce peatonal tiene verde en las fases donde ninguna de sus calles es entrada; los giros hacia ese cruce ceden el paso.
- Kennedy: colegios (250 y 200 veh/h, 07:30-08:15, detención 40 s en pista derecha), edificios (300 veh/h, 8 s) y peatones (400 pers/h por cruce, 07:15-08:30): todo SUPUESTO en `sumo_area.yaml`, reemplazar con catastro y conteos.
- Restricción aguas abajo de Kennedy (`D_K cap_vehh`) no aplicada en SUMO; vendrá del CTM vía TraCI.
- Propuesta (B3): misma demanda, rutas y semilla que el actual (`demanda.py` no depende del escenario). Medidas en SUMO:
  - max-pressure en T1/T2 por TraCI cada ciclo, con la misma regla y `peso_aledana` del CTM (`semaforos.MaxPressure`);
  - ensanche de la salida a 2 pistas en los últimos 100 m (`red_propuesta.net.xml`, SUPUESTO de largo);
  - bahía escolar: la detención de 40 s en accesos de colegio se hace fuera de la pista (`parking=true`).
  - El ramp metering no se implementa en SUMO porque en el CTM no restringe (`resultados/robustez.md`).
- Conductores configurables en `demanda.py`: `--sigma`, `--tau`, `--detencion-escolar`.
- Variantes de control sin editar el YAML: `correr.py --variante <nombre> --peso-aledana X --peso-mqn Y --verde-min Z --red red.net.xml`.
- Una sola semilla (42): las diferencias de pocos puntos entre variantes pueden ser ruido.
