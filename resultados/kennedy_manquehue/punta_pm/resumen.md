# Punta PM con semáforo de acceso y salida a 2 pistas: Kennedy x Manquehue Norte (punta AM, Kennedy al poniente)

Generado por `python -m gemelo.punta_pm`. Día completo de `gemelo/dia.py`, corrida determinista, misma demanda en todos los escenarios. Punta PM 16–20 h: demanda de la tarde [SUPUESTO] (`configs/dia/`), horario de la punta según velocidades medidas.

| Periodo | Escenario | Demora total (veh-h) | Δ vs actual | Δ vs propuesta AM | Demora por veh (s) | Demora calles vecinas | ¿Traslada el taco? | Veredicto |
|---|---|---|---|---|---|---|---|---|
| punta_am | Actual | 431 | – | – | 76 | 29 | – | – |
| punta_am | Propuesta (misma demanda) | 411 | -4,6 % | – | 72 | 0 | No | – |
| punta_am | Propuesta + semaforo de acceso a Kennedy | 424 | -1,5 % | +3,2 % | 74 | 18 | No | No viable |
| punta_am | Propuesta + salida a 2 pistas | 411 | -4,6 % | +0,0 % | 72 | 0 | No | No viable |
| punta_am | Propuesta + acceso + salida a 2 pistas | 424 | -1,5 % | +3,2 % | 74 | 18 | No | No viable |
| punta_pm | Actual | 379 | – | – | 46 | 0 | – | – |
| punta_pm | Propuesta (misma demanda) | 379 | +0,0 % | – | 46 | 0 | No | – |
| punta_pm | Propuesta + semaforo de acceso a Kennedy | 393 | +3,8 % | +3,8 % | 48 | 11 | Sí (MQS_mid) | No viable |
| punta_pm | Propuesta + salida a 2 pistas | 379 | +0,0 % | +0,0 % | 46 | 0 | No | No viable |
| punta_pm | Propuesta + acceso + salida a 2 pistas | 393 | +3,8 % | +3,8 % | 48 | 11 | Sí (MQS_mid) | No viable |

Lectura: con la salida Kennedy→Manquehue en 10 % (mejor ajuste O3) el ramal no se satura ni en la AM ni en la PM, así que la 2ª pista no cambia nada; el semáforo de acceso retiene autos en Manquehue para cuidar Kennedy y en la PM traslada fila a Manquehue sur. Ambas medidas quedan como No viable con la demanda actual; el ensanche sólo se justifica en el escenario 'salida saturada' (salida 20 %). Límite: el giro Kennedy→Manquehue sur medido llega a 2,0 veces su tiempo libre a las 18:00 y el CTM no lo reproduce, porque la demanda PM es [SUPUESTO]: con conteos PM el veredicto puede cambiar.

Veredicto: viable si baja la demora total respecto de la propuesta AM sin trasladar el taco.
Ensanche modelado como 2ª pista en los 300 m de `R_off` (`cap_mult` 2,0): es la variante de 3.166 UF de `docs/investigacion/benjamin/costos_m6.md`; la base de 1.173 UF (100 m) da a lo más el mismo efecto.
Metering: el del escenario 'Solo semáforos' del YAML (r_min 300, r_max 1.800 veh/h, override 85 %).
