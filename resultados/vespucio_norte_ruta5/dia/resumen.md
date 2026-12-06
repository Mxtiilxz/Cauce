# Día completo (24 h): Vespucio Norte x Ruta 5 Norte (punta AM, sentido oriente)

Generado por `python -m gemelo.dia` (o `python -m gemelo.todo`). Corrida determinista, misma demanda en todos los escenarios.
La ventana 06:30–09:30 es la del YAML principal; el resto del día usa `configs/dia/vespucio_norte_ruta5.yaml` (factores [SUPUESTO]).

| Periodo | Escenario | Demora total (veh-h) | Δ vs actual | Demora calles vecinas | ¿Traslada el taco? |
|---|---|---|---|---|---|
| madrugada 0–6.5 h | Actual | 0 | – | 0 | – |
| madrugada 0–6.5 h | Solo incentivo tarifario | 0 | – | 0 | No |
| madrugada 0–6.5 h | Metering + semaforo adaptativo | 0 | – | 0 | No |
| madrugada 0–6.5 h | Metering + semaforo + incentivo | 0 | – | 0 | No |
| madrugada 0–6.5 h | Integral (+ berma en punta) | 0 | – | 0 | No |
| punta_am 6.5–9.5 h | Actual | 989 | – | 0 | – |
| punta_am 6.5–9.5 h | Solo incentivo tarifario | 492 | -50 % | 0 | No |
| punta_am 6.5–9.5 h | Metering + semaforo adaptativo | 1068 | +8 % | 3 | No |
| punta_am 6.5–9.5 h | Metering + semaforo + incentivo | 526 | -47 % | 2 | No |
| punta_am 6.5–9.5 h | Integral (+ berma en punta) | 2 | -100 % | 2 | No |
| mediodia 9.5–16 h | Actual | 0 | – | 0 | – |
| mediodia 9.5–16 h | Solo incentivo tarifario | 0 | – | 0 | No |
| mediodia 9.5–16 h | Metering + semaforo adaptativo | 6 | – | 6 | Sí (CAL_up) |
| mediodia 9.5–16 h | Metering + semaforo + incentivo | 1069 | – | 6 | Sí (CAL_up) |
| mediodia 9.5–16 h | Integral (+ berma en punta) | 1069 | – | 6 | Sí (CAL_up) |
| punta_pm 16–20 h | Actual | 2226 | – | 0 | – |
| punta_pm 16–20 h | Solo incentivo tarifario | 2226 | +0 % | 0 | No |
| punta_pm 16–20 h | Metering + semaforo adaptativo | 3031 | +36 % | 4 | No |
| punta_pm 16–20 h | Metering + semaforo + incentivo | 3825 | +72 % | 4 | No |
| punta_pm 16–20 h | Integral (+ berma en punta) | 651 | -71 % | 4 | No |
| noche 20–24 h | Actual | 0 | – | 0 | – |
| noche 20–24 h | Solo incentivo tarifario | 0 | – | 0 | No |
| noche 20–24 h | Metering + semaforo adaptativo | 2 | – | 0 | No |
| noche 20–24 h | Metering + semaforo + incentivo | 18 | – | 0 | No |
| noche 20–24 h | Integral (+ berma en punta) | 0 | – | 0 | No |

Notas: incentivo tarifario y escalonamiento sólo están definidos para la punta AM; no hay Monte Carlo del día completo; SUMO (micro) sigue sólo en la ventana AM.
