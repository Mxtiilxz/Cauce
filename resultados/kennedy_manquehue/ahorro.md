# Ahorro absoluto: Kennedy x Manquehue Norte (punta AM, Kennedy al poniente)

Generado por `python -m gemelo.ahorro` a partir de `comparacion.csv` y `dia/periodos.csv` (correr antes `python -m gemelo.todo`). Misma demanda que el actual.

| Escenario | Cifra base | veh-h/día ahorradas (punta AM + resto del día) | Δ punta AM | veh-h/año | MM CLP/año (ocupación 1,2–1,6) | CAPEX UF | Recupera en (meses) | t CO2/año (rango) |
|---|---|---|---|---|---|---|---|---|
| Propuesta (misma demanda) | determinista | 20,1 (20,0 + 0,1) | −5 % | 4.923 | 21,5 (18,5–24,6) | 582–642 | 13–14 | 14 (7–21) |
| Propuesta (misma demanda) | mediana Monte Carlo | 41,3 (41,2 + 0,1) | −9 % | 10.128 | 44,3 (38,0–50,7) | 582–642 | 6–7 | 29 (14–43) |
| Propuesta + entrada escolar escalonada (complemento) | determinista | 44,4 (44,0 + 0,4) | −10 % | 10.872 | 47,6 (40,8–54,4) | 582–642 | 6–6 | 31 (15–46) |
| Propuesta + entrada escolar escalonada (complemento) | mediana Monte Carlo | 61,3 (60,9 + 0,4) | −14 % | 15.007 | 65,7 (56,3–75,1) | 582–642 | 4–5 | 42 (21–63) |

Supuestos:
- 245 días hábiles/año [SUPUESTO] (`parametros.periodos_anuales`); fines de semana sin ahorro.
- Valor social del tiempo 3.126 CLP/h por pasajero (MDSF, Precios Sociales Vigentes 2025, tabla 2.1: https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf) × 1,4 pasajeros/auto [SUPUESTO] (rango 1,2–1,6).
- CAPEX: bahía escolar 562 UF (M6) + max-pressure en 2 controladores, 20–80 UF (reprogramación 10–40 UF c/u, La Tercera 2021; el control adaptativo con detectores no tiene costo publicado, n/d). OPEX n/d. UF 38.647,94 (28-02-2025). Recuperación = CAPEX / beneficio social anual con ocupación 1,4.
- CO2 [SUPUESTO]: cada veh-h de demora = 1 h de motor en ralentí, 0,6–1,8 L/h (central 1,2) según motor de 1 a 3 L (Argonne, "To Idle or Not To Idle", fig. 2: https://afdc.energy.gov/files/pdfs/argonne_idling_handout.pdf, gal/año supuesto con 365 días); gasolina 2,35 kg CO2/L (EPA, 8.887 g/gal: https://www.epa.gov/greenvehicles/greenhouse-gas-emissions-typical-passenger-vehicle). Ignora arranque-detención.
- Resto del día: día completo 24 h determinista (`gemelo/dia.py`); en la punta PM la propuesta es neutra.
- Micro SUMO (−35 % en la punta AM, 1 semilla) no entra a esta tabla: su escala de demora no es comparable con el CTM.
