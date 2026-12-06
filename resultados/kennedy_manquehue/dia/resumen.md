# Día completo (24 h): Kennedy x Manquehue Norte (punta AM, Kennedy al poniente)

Generado por `python -m gemelo.dia` (o `python -m gemelo.todo`). Corrida determinista, misma demanda en todos los escenarios.
La ventana 06:30–09:30 es la del YAML principal; el resto del día usa `configs/dia/kennedy_manquehue.yaml` (factores [SUPUESTO]).

| Periodo | Escenario | Demora total (veh-h) | Δ vs actual | Demora calles vecinas | ¿Traslada el taco? |
|---|---|---|---|---|---|
| madrugada 0–6.5 h | Actual | 0 | – | 0 | – |
| madrugada 0–6.5 h | Solo semaforos adaptativos + metering | 0 | – | 0 | No |
| madrugada 0–6.5 h | Propuesta (misma demanda) | 0 | – | 0 | No |
| madrugada 0–6.5 h | Propuesta + entrada escolar escalonada (complemento) | 0 | – | 0 | No |
| punta_am 6.5–9.5 h | Actual | 431 | – | 29 | – |
| punta_am 6.5–9.5 h | Solo semaforos adaptativos + metering | 458 | +6 % | 64 | Sí (MQN_up) |
| punta_am 6.5–9.5 h | Propuesta (misma demanda) | 411 | -5 % | 0 | No |
| punta_am 6.5–9.5 h | Propuesta + entrada escolar escalonada (complemento) | 388 | -10 % | 0 | No |
| mediodia 9.5–16 h | Actual | 1 | – | 0 | – |
| mediodia 9.5–16 h | Solo semaforos adaptativos + metering | 1 | – | 0 | No |
| mediodia 9.5–16 h | Propuesta (misma demanda) | 1 | – | 0 | No |
| mediodia 9.5–16 h | Propuesta + entrada escolar escalonada (complemento) | 1 | – | 0 | No |
| punta_pm 16–20 h | Actual | 379 | – | 0 | – |
| punta_pm 16–20 h | Solo semaforos adaptativos + metering | 400 | +5 % | 20 | Sí (MQS_mid MQN_up) |
| punta_pm 16–20 h | Propuesta (misma demanda) | 379 | +0 % | 0 | No |
| punta_pm 16–20 h | Propuesta + entrada escolar escalonada (complemento) | 379 | +0 % | 0 | No |
| noche 20–24 h | Actual | 0 | – | 0 | – |
| noche 20–24 h | Solo semaforos adaptativos + metering | 0 | – | 0 | No |
| noche 20–24 h | Propuesta (misma demanda) | 0 | – | 0 | No |
| noche 20–24 h | Propuesta + entrada escolar escalonada (complemento) | 0 | – | 0 | No |

Notas: incentivo tarifario y escalonamiento sólo están definidos para la punta AM; no hay Monte Carlo del día completo; SUMO (micro) sigue sólo en la ventana AM.
