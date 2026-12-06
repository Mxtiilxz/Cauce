# Supuestos, fuentes y limitaciones

## Datos con fuente
- Matrícula 2025 de los colegios a < 2 km de Kennedy x Manquehue (MINEDUC, Directorio Oficial EE 2025, datos abiertos): 4.701 alumnos en los 5 colegios a < 900 m al sur del nudo o en él (San Pedro Nolasco, Alemán, Árabe, Leonardo Da Vinci, SEK) y 1.086 en el Colegio Alemán anexo Vitacura, al norte. Detalle en `evidence/data/colegios_case2.csv`.
- Apumanque (Manquehue Sur 31, Las Condes) abre lun–sáb 10:00–20:30 (apumanque.cl/horarios-mall): no genera viajes de clientes en la punta AM 06:30–09:30.
- Capa "Flujo Vehicular en el AMS" (fuente SECTRA, publicada por Observatorio de Ciudades UC, ref. 30-04-2026): Kennedy 5.553 veh/h en la calzada al poniente y 3.332 al oriente; Manquehue 1.111–3.332 por calzada. Los valores son múltiplos de 1.111 (clases) y el método no está documentado: sólo como orden de magnitud.
- Tarifas 2025 Cat. 1 día laboral, Vespucio Norte Express: P8 Ruta 5 Norte–Condell TBFP $631,46 / TBP $1.262,92 / TS $1.818,49; P11 Pedro Fontova–Ruta 5 Norte TBFP $291,44 / TBP $582,89 / TS $839,30. Fuente: Díptico VNE junio 2025, MOP Concesiones (https://concesiones.mop.gob.cl/uploads/sites/4/2025/08/Diptico_VNE_2025_06.pdf).
- Contexto Vespucio Norte: 24,4 millones de transacciones en junio 2025, 87,7 % livianos (mismo díptico).
- Contexto Kennedy: filas de 600–1.200 m en salidas del eje Kennedy y congestión en ramales hacia Alonso de Córdova y Vespucio (CPI, balance túnel Kennedy).

## Supuestos (reemplazar con datos reales)
- [SUPUESTO] Geometría esquemática: pistas, largos de tramos y ramales, tipo de enlace (Kennedy x Manquehue modelado como diamante con dos cruces semaforizados). Verificar con planos o imagen satelital.
- [SUPUESTO] Demandas de punta (veh/h) y forma horaria 06:30–09:30: no hay conteos públicos por ramal. Desde C2 la forma general es la corrida 2 franjas del mejor ajuste O3 (punta 07:45–08:30), y Kennedy se mantiene en 4.800 veh/h (rango 4.400–4.800). Cargar conteos de UOCT, concesionarias o aforos propios en `perfil_vehh`.
- [SUPUESTO] Proporciones de giro en diverges y cruces. Desde C2, la salida Kennedy→Manquehue es 0,10 (mejor ajuste O3, rango 0,10–0,15; antes 0,20).
- [SUPUESTO] Capacidad 2.000 veh/h/pista en autopista, 1.800 veh/h/pista de verde en semáforos, densidad de congestión 140 veh/km/pista, onda de congestión 20 km/h, caída de capacidad 8 %.
- [SUPUESTO] Horario TBP en punta AM (07:00–09:00) para P8 y P11: no verificado en el díptico (sólo aparece el horario de otros pórticos).
- [SUPUESTO] Incentivo: 6 % de la demanda de punta se traslada a los hombros con 30 % de descuento en hombro y 10 % de recargo en punta. La elasticidad real debe estimarse.
- [SUPUESTO] Berma en punta: equivale a +25 % de capacidad en el tramo del cuello.
- [SUPUESTO] Punta escolar Kennedy x Manquehue: 484 veh/h de apoderados bajando por Manquehue (C2, desde O4; antes 600), concentrados 07:45–08:15 (forma O3); detención en doble fila que quita 1 de 3 pistas en Manquehue al sur del enlace en ese horario. No se ubicaron colegios específicos: medir en terreno.
- [SUPUESTO] Ensanche de salida Kennedy→Manquehue: duplica la capacidad de descarga del ramal en el semáforo. Desde C2 es una medida de la punta PM: no está en la propuesta AM.
- [SUPUESTO] Peso 2,5 de las calles vecinas en el max-pressure, con verde mínimo de 35 s por fase en la propuesta (C2). Con 2 fases y ciclo de 100 s, cada fase queda entre 39 % y 61 % del verde. Con 15 o 25 s la propuesta traslada o empeora en el mejor ajuste O3 (`resultados/robustez_o3.md`). Ciclo, verde mínimo y pesos no tienen fuente UOCT.
- [SUPUESTO] Restricción aguas abajo en Kennedy: 5.200 veh/h hacia el nudo Vespucio / túnel.
- [SUPUESTO] Variabilidad diaria: ruido normal de 8 % por intervalo y origen.
- [SUPUESTO] 245 días laborales al año para anualizar ahorros.
- [SUPUESTO] Demanda escolar O_ESC (O4): autos/h = matrícula × fracción en auto 0,60 (0,40–0,75) × fracción que llega desde el norte por Manquehue 0,30 (0,20–0,40) ÷ alumnos por auto 1,4 (1,6–1,2) × fracción en la hora punta 0,80 (0,70–0,90) = 484 (165–1.058) veh/h. Los cuatro factores no tienen fuente: medir en la puerta de los colegios o pedir el dato a los colegios.
- [SUPUESTO] Selección de colegios atendidos por Manquehue al sur: los 5 a < 900 m al sur del nudo o en él (`ATENDIDOS_SUR` en `evidence/scripts/demanda_colegios.py`).
- [SUPUESTO] Calibración O3 (Kennedy x Manquehue): cada enlace del CTM se compara con un grupo de tramos OSM observados en el mismo sentido (`MAPEO` en `evidence/scripts/calibrar_ctm.py`). Como la vía real tiene expresa + laterales y el CTM es un diamante, `R_off` y `R_on` se aproximan con el recorrido por la calzada lateral. Se compara la razón velocidad / velocidad libre de cada fuente, porque la velocidad libre de Mapbox (≈95 km/h en la expresa) no es la del CTM (80 km/h).

## Pendiente de completar (sin fuente, quedan como n/d)
- Valor social del tiempo (Precios Sociales SNI/MDSF vigentes): no pude descargar el documento oficial desde este entorno. Con ese valor el reporte calcula el beneficio social anual en CLP.
- CAPEX y OPEX de cada medida, y plazos. Con estimación (M6): CAPEX de la salida a 2 pistas (1.173 UF; rango 47–1.484) y de la bahía escolar (562 UF). Siguen n/d: los OPEX, los plazos y el CAPEX de metering y semáforos.
- [SUPUESTO] Costos M6 (`docs/investigacion/benjamin/costos_m6.md`): precios unitarios del SERVIU Valparaíso 2025 (Res. Ex. 3803), usados como proxy de Santiago porque no hay un listado abierto del SERVIU Metropolitano. Cantidades sin diseño: 2ª pista de 3,5 m × 100 m más transición (400 m2), y bahía de 60 × 2,5 m más transiciones (190 m2). No incluyen servicios, expropiación ni ingeniería.
- Tarifas de Costanera Norte en el eje Kennedy.

## Limitaciones del modelo
- Calibración O3: las velocidades observadas son el perfil típico de Mapbox por día de semana (promedio lun–vie, semana 5–11 oct 2026), no un día medido. Son velocidades, no flujos: descartan regímenes (dónde hay o no hay taco) pero no fijan la demanda cuando la vía está bajo su capacidad.
- Macroscópico: no representa cambios de pista ni conducta individual; el ciclo semafórico se representa por su capacidad media.
- Las proporciones de giro son fijas: no hay reasignación de rutas. Por eso la prueba de desplazamiento mide la fila que la medida empuja a calles vecinas modeladas, no rutas alternativas lejanas.
- "Pendientes al cierre" (09:30) sube con el incentivo porque parte de la demanda se movió al hombro 09:00–09:30; leerlo junto a la demora.
- La mediana Monte Carlo es mayor que el caso determinista porque la congestión crece más que proporcionalmente con la demanda.
- [SUPUESTO] Ensanche de la salida en el CTM (`cap_mult` de `R_off`, corregido en B7): se trata como pistas efectivas = `pistas × cap_mult` en todo el largo del enlace. Cuenta en la densidad (veh/km/pista), en la descarga del semáforo y en la presión de max-pressure, que queda en n/(kj·L) como en SUMO. Antes duplicaba el almacenamiento, pero no la descarga, y el visor mostraba 266 veh/km/pista en `R_off`, sobre el tope de 140. En el CTM sigue siendo una 2ª pista en todo el largo (300 m); en SUMO es una 2ª pista en los últimos 100 m. Aplica igual a la berma de Vespucio.
- Ramp metering en el CTM: hasta B7 no restringía, porque su umbral usaba la densidad por enlace y no por pista. Desde B7 sí restringe y en la punta AM empeora la demora (mediana +1,3 puntos en la grilla O3). Por eso sale de la propuesta AM (C2) y queda para la punta PM.
- [SUPUESTO] SUMO, detención escolar (B7): los apoderados de O_ESC se detienen en `MQS_out` a 300 m (al sur del enlace, como la zona escolar del CTM) entre 07:15 y 08:15. Esos viajes se descuentan del origen O_ESC, y los de los otros accesos se descuentan de O_MQN, para que la demanda total de SUMO (20.130 veh) sea la del CTM (20.115). Cada origen usa su propia forma horaria. Antes los apoderados se detenían en `MQS_up`, aguas arriba, y se sumaban a la demanda.
- [SUPUESTO] SUMO propuesta (B3): ensanche de la salida = 2 pistas en los últimos 100 m; bahía escolar = detención fuera de la pista (`parking=true`) con la misma duración (40 s); semáforos con amarillo 3 s y todo rojo para completar `perdido_s`; una sola semilla (42). Metering no implementado en SUMO.

## Geometría del visor y SUMO (trazados OSM)
- Polilíneas tomadas de OSM (Overpass, `evidence/raw/osm/`, descarga de Oscar). Cada enlace se dibuja sobre su calzada real y se recorta al `largo_m` del YAML: el dibujo calza con la calle, el modelo no cambia.
- Kennedy: N1/N2 (salida y entrada) ubicados a 200 m del puente de Manquehue sobre la expresa (SUPUESTO). R_off se dibuja por la lateral poniente; R_on por la lateral oriente en sentido contrario (el CTM la modela al sur, la entrada real a Kennedy poniente está al norte). Cruces T1/T2 = lateral poniente y lateral oriente con Manquehue.
- Vespucio: transversal del CTM dibujada sobre Av. Eduardo Frei Montalva (SUPUESTO). La caletera oriente está cortada bajo la Ruta 5 en OSM: ese tramo va en recta. Ramales por camino más corto en OSM; R_CAL y R_R5S dibujan más largo que el modelo.
