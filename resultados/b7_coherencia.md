# B7: coherencia del modelo (Benjamín)

Fecha: dom 6 dic 2026, madrugada. Rama `benjamin/b7-coherencia`.

## 1. Salida Kennedy→Manquehue a 2 pistas en el CTM
**Problema:** en la propuesta, el visor mostraba `R_off` con 266 veh/km/pista, sobre el tope de 140. `cap_mult: {R_off: 2.0}` duplicaba el almacenamiento del enlace, pero la densidad se dividía por 1 pista. Además, el semáforo seguía descargando como 1 pista y max-pressure veía la mitad de la presión.

**Corrección** (`gemelo/engine.py`, `gemelo/export_web.py`): el ensanche cuenta como pistas efectivas = `pistas × cap_mult` en:
- la densidad,
- la descarga del semáforo (`_signal_cap`),
- la presión de max-pressure, que queda en n/(kj·L), igual que en SUMO,
- el umbral del metering.

**Resultado:** la densidad máxima de cualquier enlace queda entre 112 y 127 veh/km/pista en los cuatro escenarios, bajo el tope de 140.

Cifras regeneradas con `python -m gemelo.todo` (caso base del YAML; entre paréntesis, la mediana Monte Carlo):

| Escenario | veh-h antes | veh-h ahora | Demora Manquehue | ¿Traslada? |
|---|---|---|---|---|
| Actual | 522 | 522 (640) | 70 | – |
| Solo semáforos + metering | 461 | 316 (433) | 78 | Sí |
| Propuesta | 333 | 68 (117) | 0 | No |
| Propuesta + escalonamiento | 317 | 58 (112) | 0 | No |

**Lectura:**
- La propuesta baja la demora entre 59 % y 90 % en las 10 réplicas. Esta cifra es la del caso base del YAML, con el 20 % de Kennedy saliendo a Manquehue. Con el mejor ajuste de Oscar (salida 10 %), la salida no se satura y la ganancia es mucho menor: la cifra para el pitch sale de C2, no de esta tabla.
- "Solo semáforos" también mejora, pero sigue trasladando el taco a Manquehue.
- La berma de Vespucio usa la misma regla: el escenario integral baja de 60 a 2 veh-h.

## 2. SUMO vs CTM en Manquehue sur a las 07:30
**Problema:** a las 07:30, SUMO mostraba fila en Manquehue sur y el CTM la daba fluida.

**Causa:** había dos diferencias de demanda, no de semáforos.
- En SUMO, los apoderados se detenían en `MQS_up`, aguas arriba del nudo, y se sumaban como viajes extra. En el CTM, la zona escolar está en `MQS_out`, al sur del enlace, y sus viajes salen del origen O_ESC.
- O_ESC usaba en SUMO la forma horaria general en vez de la suya.

**Corrección** (`sumo/sumo_area.yaml`, `sumo/demanda.py`):
- La detención escolar pasa a `MQS_out`, a 300 m, de 07:15 a 08:15.
- Los viajes de cada acceso se descuentan de su origen (`descuenta`).
- Cada origen usa su propia forma horaria.
- Demanda total: SUMO 20.130 veh; CTM 20.115.

**Resultado** (fila máxima en Manquehue sur, m; `queue_b7_*.xml` y `series_*.csv`):

| Hora | CTM actual | SUMO actual | CTM propuesta | SUMO propuesta |
|---|---|---|---|---|
| 07:00 | 0 | 62 | 0 | 34 |
| 07:30 | 75–150 | 140–410 | 0 | 110–130 |
| 08:00 | 300 | 600 | 0 | 600 |
| 08:30 | 0 | 180–340 | 0 | 104–140 |

- **Actual:** CTM y SUMO coinciden en la forma. La fila de Manquehue sur parte a las 07:30, llega al máximo a las 08:00 y baja después de las 08:30. SUMO la hace más larga y la vacía más tarde.
- **Propuesta:** sigue una diferencia. SUMO da a las 08:00 una fila llena en `MQS_up`; el CTM, ninguna. Eso indica que en el micro el cruce descarga menos que el `sat` del CTM, por los cambios de pista, los peatones y el giro a Kennedy. Queda como limitación.

Aun así, SUMO muestra lo mismo que el CTM en lo grueso (`sumo/salidas/kennedy_manquehue/comparacion_sumo_b7.md`):
- La propuesta baja la demora total un 20 % (4.339 → 3.478 veh-h).
- La espera para entrar desde Manquehue sur (O_MQS) baja de 1.873 a 804 veh-h.

Igual que antes, sigue trasladando el taco a Manquehue norte (`MQN_up` 50 → 226 veh-h) con peso 2,5. Eso se corrige en C2 dándole prioridad propia a Manquehue (`peso_enlace`).

`comparacion_sumo.md` y su `.json` quedan como estaban (corridas B3). Las corridas B7 están en `comparacion_sumo_b7.*` y `kpi_b7_*.json`.

## Limitaciones
- Una semilla en SUMO.
- El ensanche del CTM es una 2ª pista en los 300 m de `R_off`; en SUMO son los últimos 100 m.
- Los supuestos nuevos están en `SUPUESTOS.md`, marcados como [SUPUESTO].
