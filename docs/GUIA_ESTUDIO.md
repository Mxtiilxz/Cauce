# Guía de estudio CeroTaco

Para entender el proyecto en 2–3 horas y defenderlo ante el jurado. Leer en orden.

## 1. Arquitectura

No hay backend en vivo. Todo se calcula antes y el visor solo lee archivos JSON estáticos.

```
configs/*.yaml  (red, demanda, semáforos, escenarios, costos)
      |
      v
gemelo/  CTM en Python  --->  resultados/<nudo>/  (CSV, PNG, reporte.html, Monte Carlo)
      |                                  
      |  export_web.py                    
      v                                  
visor/public/data/<nudo>.json  <---  sumo/ (SUMO micro, misma demanda) -> fcd_*.min.json (trayectorias)
      ^                                  
      |  export_evidencia.py             
evidence/  (velocidades Mapbox/TomTom + OSM, Oscar) -> evidencia_<nudo>.json
      |
      v
visor/  React + deck.gl + MapLibre  --npm run build-->  visor/dist  --GitHub Actions-->  GitHub Pages
```

- Comando único: `python -m gemelo.todo` (~2 min) corre ambos nudos, reportes, Monte Carlo y exporta los JSON.
- SUMO se corre aparte (`sumo/correr_todo.sh`, ~25 min) y deja trayectorias reducidas para el botón "ver micro".
- Pages: `.github/workflows/pages.yml` compila el visor en cada push a `main` que toque `visor/` y lo publica en https://mxtiilxz.github.io/cerotaco/. No corre simulaciones.

Cómo funciona la app para el usuario: elige nudo y escenario, ve la densidad por celda en el mapa minuto a minuto (06:30–09:30), compara contra el actual (modo Δ), revisa el panel de no traslado por calle, activa la capa "dato real" (velocidades observadas) y hace zoom a 3D con "ver micro" para ver los autos de SUMO.

## 2. Qué leer y en qué orden

| # | Archivo | Qué sacar de ahí | Tiempo |
|---|---|---|---|
| 1 | `CLAUDE.md`, `README.md` | Producto, casos, cifras y reglas | 10 min |
| 2 | `configs/kennedy_manquehue.yaml` | Cómo se describe un nudo: `enlaces`, `nodos` (giros, semáforos), `origenes` (demanda), `escenarios`, `medidas` | 15 min |
| 3 | `gemelo/engine.py` | El motor: `Link` (celdas), `Network` (merges, diverges, semáforos, metering, max-pressure) | 25 min |
| 4 | `gemelo/scenario.py` | Carga el YAML, arma perfiles de demanda, aplica cada escenario con la misma demanda | 10 min |
| 5 | `gemelo/report.py` | Métricas, Monte Carlo, `displacement_test` (prueba de no traslado), costos, HTML | 15 min |
| 6 | `resultados/kennedy_manquehue/reporte.html` | El resultado tal como se presenta | 10 min |
| 7 | `evidence/HALLAZGOS.md` | Qué dicen los datos reales | 10 min |
| 8 | `resultados/qc_oscar/calibracion.md`, `resultados/qc_oscar.md` | Calibración y la debilidad principal | 15 min |
| 9 | `resultados/robustez.md`, `resultados/sumo_kennedy.md` | Dónde funciona y dónde no; qué dice el micro | 15 min |
| 10 | `gemelo/export_web.py`, `visor/src/App.jsx`, `NoTraslado.jsx`, `fcd.js` | Cómo llegan los datos al mapa | 15 min |
| 11 | `SUPUESTOS.md` | Lo que es supuesto y lo que tiene fuente | 10 min |

Secundarios: `gemelo/sensibilidad.py` (barrer un parámetro sin editar el YAML), `gemelo/robustez.py` (grilla incertidumbre × control), `gemelo/trazados_osm.py` (dibuja cada enlace sobre la calle real de OSM), `sumo/construir_red.py`, `demanda.py`, `correr.py`, `semaforos.py`.

## 3. Conceptos clave

- CTM (Cell Transmission Model, Daganzo 1994): la vía se divide en celdas; cada 5 s pasa de una celda a la siguiente el mínimo entre lo que la de atrás puede enviar y lo que la de adelante puede recibir. Con eso se forman y se propagan filas hacia atrás. Es macroscópico: flujo como fluido, no autos individuales.
- Diagrama fundamental: cada celda tiene velocidad libre, capacidad (2.000 veh/h/pista en autopista, 1.800 en semáforo), densidad de atasco (140 veh/km/pista) y onda de congestión (20 km/h). Son supuestos con rango en `docs/VALIDACION_METRICAS.md`.
- Caída de capacidad: cuando una cola descarga, sale menos flujo que la capacidad nominal (8 % supuesto; literatura 3–18 %). Por eso evitar que se forme la fila vale más que despejarla después.
- Ramp metering ALINEA: un semáforo en la entrada a la autopista regula cuántos autos entran según la ocupación aguas abajo. Con "queue override": si la fila en el ramal llega al 85 %, se libera para no empujarla a la calle.
- Max-pressure: semáforo adaptativo que da verde a la fase con mayor "presión" (fila aguas arriba menos fila aguas abajo). Nuestra variante pondera las calles vecinas (peso 2,5): una fila en Manquehue cuenta 2,5 veces, así el control no le traspasa el taco.
- Prueba de no traslado: cada calle marcada `aledana` y cada origen local se compara contra el actual con la misma demanda. Falla si su demora sube más de max(5 %, 5 veh-h) o su fila máxima crece más de 50 m. Es el corazón de "cero taco trasladado".
- Monte Carlo: 10 réplicas con ruido normal de 8 % por intervalo y origen (semillas fijas, reproducible). Muestra que el resultado no depende de un día particular. La mediana MC sale mayor que el determinista porque la congestión crece más que proporcionalmente.
- Calibración contra Mapbox/TomTom: Oscar bajó velocidades típicas por tramo cada 15 min (semana 5–11 oct 2026, correlación entre fuentes 0,89). Se compara la razón velocidad/velocidad libre del CTM vs la observada por enlace y franja. Son velocidades, no flujos: dicen dónde hay taco, no cuántos autos hay.
- FCD (Floating Car Data): posición de cada auto de SUMO en el tiempo. Se reduce (cada 8 s y en cambios de rumbo) a `fcd_*.min.json` < 10 MB para dibujarlo en el visor.
- SUMO: simulador microscópico abierto; cada auto con seguimiento vehicular y cambio de pista. Lo usamos para validar el CTM en Kennedy con la misma demanda y el mismo max-pressure (vía TraCI).

## 4. Decisiones y su porqué

| Decisión | Por qué | Alternativas descartadas |
|---|---|---|
| CTM propio como motor principal | Corre en segundos, permite Monte Carlo y barridos de cientos de casos, control total de metering y max-pressure, fácil de explicar | UXsim (sin metering realista), MATSim (excesivo para un nudo) |
| SUMO como micro de validación | Gratis (EPL-2.0), `pip install eclipse-sumo`, API Python (TraCI) para aplicar el mismo control | Vissim: versión estudiante limitada a 600 s, no alcanza una punta de 3 h. Aimsun: estudiante sin API, poco reproducible |
| Kennedy x Manquehue como caso principal | Mezcla autopista urbana, calles locales y punta escolar: el riesgo de trasladar el taco es real y visible | Vespucio x Ruta 5 queda como referencia (es donde se construyó el método) |
| Todo precalculado | La demo no puede fallar en vivo; el jurado ve lo mismo que reproduce cualquiera con un comando | Backend que simule en vivo (más riesgo, sin valor extra para la evaluación) |
| GitHub Pages | Gratis, estático, se publica solo en cada push, link de respaldo | Servidor propio o Docker en la nube (Dockerfile existe, no probado) |
| Geometría dibujada sobre OSM real | Credibilidad visual; el modelo no cambia (se recorta al `largo_m` del YAML) | Coordenadas a mano (`geo_nudos.yaml`, queda de respaldo) |
| Misma demanda en todos los escenarios | Lo exige el track; aísla el efecto de la medida | – |
| Escenario "solo semáforos" como contraejemplo | Muestra que optimizar el nudo sin mirar vecinas traslada el taco; la prueba lo detecta | – |

## 5. Estado de resultados y debilidades

Cifras vigentes (recomendación común C2, mejor ajuste O3 a velocidades observadas, sin conteos), Kennedy x Manquehue, demora total punta AM:

| Escenario | veh-h | Demora Manquehue | ¿Traslada? |
|---|---|---|---|
| Actual | 432 | 29 | – |
| Solo semáforos + metering | 459 (+6 %) | 64 | Sí |
| Propuesta AM | 412 (−5 %) | 0 | No |
| Propuesta + entrada escolar escalonada | 388 (−10 %) | 0 | No |
| Propuesta AM en SUMO (micro) | 2.376 vs 3.638 (−35 %) | – | No |

Propuesta AM (C2): max-pressure acotado en ambos cruces (peso 2,5 a Manquehue, verde mínimo 35 s) y bahía de detención escolar; entrada escalonada como complemento. Metering y salida a 2 pistas quedan fuera de la AM (`docs/RECOMENDACION_COMUN.md`).

Las debilidades de abajo son el historial que llevó a C2: el −36 % antiguo (actual 522, propuesta 333) usaba supuestos base que los datos no respaldan y ya no se presenta.

Debilidades que hay que conocer:
1. Calibración de Oscar (O3): el CTM pone fila en la salida Kennedy→Manquehue, pero los datos reales no la muestran (64–72 km/h en punta). Con la salida al 10 % (mejor ajuste), la propuesta queda +12 % de demora (mediana MC) y no pasa la prueba de no traslado en ninguna de las 10 réplicas (fila nueva en Manquehue norte). El −36 % depende de ese atasco que los datos no respaldan.
2. Robustez (Benjamín): la propuesta del YAML funciona en el 22 % de la grilla de incertidumbre; una "propuesta robusta" (peso Manquehue norte 4, sin ensanche, verde mínimo 25 s) sube a 51 %. Una variante calibrada da −6 % sin traslado en el mejor ajuste.
3. SUMO: la propuesta del YAML baja la demora 11 % pero traslada a Manquehue norte. Con peso propio 12–16 para Manquehue norte no traslada y baja 14–17 %. La ganancia viene de Manquehue sur y la punta escolar; Kennedy empeora. Una sola semilla.
4. B7 (pendiente): en la propuesta `R_off` llega a 266 veh/km/pista (tope 140) porque `cap_mult: 2` duplica capacidad sin sumar la pista en el cálculo de densidad; y a las 07:30 SUMO muestra fila en Manquehue sur donde el CTM va fluido.
5. Geometría: el CTM es un diamante con 2 semáforos; la vía real es expresa + laterales de 2–3 pistas y rotondas al norte. Faltan semáforos reales (UOCT).
6. Supuestos sin fuente: proporciones de giro, demandas de Manquehue, factores de la demanda escolar (matrícula sí tiene fuente: MINEDUC, 4.701 alumnos), capacidades. Faltan: valor social del tiempo, CAPEX/OPEX, tarifas Costanera Norte.
7. Sin reasignación de rutas: la prueba mide traslado a calles vecinas modeladas, no a rutas alternativas lejanas.
8. Lo que sí se sostiene en todas las variantes: "solo semáforos" traslada el taco (8 de 8 combinaciones de Oscar). Ese es el mensaje fuerte del método.

Pendiente C2 (recomendación común, 09:00): decide si se presenta la base o el mejor ajuste y con qué rango.

## 6. Preguntas probables del jurado

1. ¿Qué hace que esto sea un gemelo digital y no solo una simulación? Representa un nudo concreto sobre su geometría real, se contrasta con velocidades observadas (Mapbox/TomTom) y sirve para probar medidas antes de aplicarlas. Es fuera de línea, no en tiempo real.
2. ¿Cómo saben que no trasladan el taco? Prueba automática por calle vecina con la misma demanda: falla si la demora sube más de 5 % (o 5 veh-h) o la fila crece más de 50 m. El panel del visor la muestra.
3. ¿Por qué CTM y no Vissim o Aimsun? CTM permite miles de corridas para Monte Carlo y robustez en minutos. Validamos con SUMO (micro, abierto). Vissim estudiante corta a 600 s y Aimsun estudiante no tiene API.
4. ¿Están calibrados? Parcialmente. Comparamos velocidades del modelo con velocidades reales por tramo y franja. No tenemos conteos de flujo; los pedimos por Transparencia (UOCT). Por eso presentamos rangos.
5. ¿Por qué solo −5 %? Es la cifra con el mejor ajuste a las velocidades observadas: chica pero segura, y sin traslado en las 10 réplicas Monte Carlo ni en la grilla de robustez. Con más punta escolar o más tráfico hacia Manquehue sube hasta −85 % (`resultados/robustez_o3.md`); en SUMO es −35 %. El −36 % de versiones anteriores dependía de un atasco en la salida que los datos no muestran. El método detecta cuándo una medida deja de servir, que es justamente su valor.
6. ¿Qué pasa con la punta escolar? La estimamos con matrícula oficial MINEDUC (4.701 alumnos en 5 colegios): 484 autos/h (165–1.058). El veredicto no cambia dentro de ese rango. La bahía escolar ayuda en SUMO.
7. ¿Cuánto cuesta y quién lo autoriza? Semáforos y max-pressure: UOCT. Calzadas locales y bahía: Municipalidad de Las Condes. Kennedy expresa: concesión Costanera Norte y MOP. CAPEX/OPEX por medida aún n/d; ver doc de costos y permisos.
8. ¿Qué incentivo tiene la concesionaria? Menos fila que se devuelve a la expresa mejora el servicio de su vía (criterio propio, sin dato); en Vespucio probamos tarifa diferenciada en hombros (incentivo) con cálculo de ingreso de peaje.
9. ¿Es replicable a otro nudo? Sí: un YAML nuevo (enlaces, nodos, orígenes, escenarios) y `python -m gemelo.todo`. Ya corre en dos nudos distintos.
10. ¿Por qué no simula en vivo la demo? Para que sea reproducible y no falle; todo lo que se ve se regenera con un comando y está en el repo.
