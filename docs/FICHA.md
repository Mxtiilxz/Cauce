# CeroTaco: cero taco trasladado · ficha final (C3)

Hackathon Infrafuturo 2026 · track Digital Twins para la movilidad urbana · equipo Matii, Benjamín Buzeta, Oscar Pichuman · 6 dic 2026.
Cifras calibradas con velocidades medidas (recomendación común C2, `docs/RECOMENDACION_COMUN.md`). `[SUPUESTO]` = sin fuente; n/d = dato que falta.

## Problema (dato real, no simulación)
Av. Presidente Kennedy × Av. Manquehue Norte (Las Condes), día hábil. Velocidades GPS típicas de Mapbox, promedio lun–vie de la semana escolar 5–9 oct 2026, en franjas de 15 min (`evidence/`):
- **Manquehue al sur del puente cae al 32 % de su velocidad libre a las 08:30.** El cruce norte→sur tarda 2,2 veces lo normal. En la tarde se repite: 39 % a las 17:00.
- **Kennedy, junto al nudo, va al 52 % de su velocidad libre a las 08:30.**
- **La salida Kennedy→Manquehue no tiene fila en la mañana: entre 07:00 y 09:00 va al 64–78 % de su velocidad libre.** La "solución obvia", que es ensanchar la salida, ataca un cuello que la mañana no tiene.
- La punta coincide con la entrada de 4.701 alumnos de 5 colegios a menos de 900 m del nudo (matrícula MINEDUC 2025).

## Propuesta para la punta AM (misma demanda, sin trasladar el taco)
1. **Semáforos max-pressure acotados en los dos cruces de Manquehue.**
   - Reparten el verde según el largo de las filas.
   - La fila de Manquehue pesa 2,5 veces.
   - Cada fase tiene al menos 35 s de verde, para no vaciar una calle llenando otra.
2. **Bahía de detención escolar en Manquehue sur** (07:15–08:15): la bajada de alumnos deja de ocupar una pista.
3. Complemento sin obra: **entrada escolar escalonada**, con el 30 % de la punta escolar 30 min antes o después.

Punta PM: se probó la propuesta con semáforo de acceso a Kennedy y con la salida a 2 pistas (misma demanda, 16–20 h). **No viable con la demanda actual:** la 2ª pista no cambia la demora (379 veh-h; la salida no se satura) y el semáforo de acceso la sube 3,8 % (+14 veh-h, +2 s por auto) y traslada fila a Manquehue sur (`resultados/kennedy_manquehue/punta_pm/resumen.md`). Límite: el giro Kennedy→Manquehue sur medido llega a 2,0 veces su tiempo normal a las 18:00 y el modelo no lo reproduce (demanda PM `[SUPUESTO]`); con conteos PM se vuelve a probar.

## Cómo se probó: el gemelo digital
- **Macro:** modelo de transmisión de celdas (CTM) propio del nudo y de sus calles vecinas.
  - Mide demora, filas, viajes completados y pendientes.
  - Aplica una **prueba de no traslado**: una medida falla si alguna calle vecina gana más de 5 % (o 5 veh-h) de demora, o más de 50 m de fila.
- **Calibración:** el CTM se ajustó a las velocidades medidas, tramo por tramo y franja por franja. Eso corrigió una fila en la salida de Kennedy que el modelo inventaba (calibración O3).
- **Validación:**
  - Monte Carlo de 10 réplicas.
  - Robustez en 36 combinaciones de demanda y capacidad.
  - Micro en SUMO.
  - Simulación de **día completo de 24 h**.
- **Visor web:** muestra el mapa, la comparación con lo medido ("Dato real") y la propuesta. Se reproduce con `python -m gemelo.todo`.

## Resultados (Kennedy × Manquehue, punta AM 06:30–09:30)
| Escenario | Demora total (veh-h) | Δ vs actual | Demora en Manquehue (calles vecinas) | ¿Traslada el taco? |
|---|---|---|---|---|
| Actual | 432 (Monte Carlo p10–p90: 309–918) | – | 29 | – |
| Solo semáforos adaptativos + metering | 459 | **+6 %** | 64 | **Sí, a Manquehue norte** |
| **Propuesta AM** | **412** | **−5 %** | **0** | **No** |
| Propuesta AM + entrada escalonada | 388 | −10 % | 0 | No |
| Propuesta AM, micro SUMO (1 semilla) | 2.376 vs 3.638 | **−35 %** | Manquehue norte: 34 vs 54 | No |

- **No traslada el taco en ningún caso:**
  - En las 10 réplicas Monte Carlo.
  - En las 36 combinaciones de incertidumbre (mediana −42 %; peor caso 0 %).
  - En el micro.
  - En ningún periodo del día completo.
- **Rango de ganancia:** −5 % en el macro calibrado y −35 % en el micro. Crece con la punta escolar y con el tráfico que sale a Manquehue. Mismos viajes completados que el actual (20.581 en punta).
- **Día completo:** en la punta PM la propuesta es neutra (379 veh-h, igual que hoy). "Solo semáforos" vuelve a trasladar el taco, ahora a Manquehue sur y norte (`resultados/kennedy_manquehue/dia/resumen.md`).

## Costos, beneficio, permisos y concesión
| Medida | CAPEX | Actor y permiso |
|---|---|---|
| Max-pressure en 2 cruces | 20–80 UF (10–40 UF por controlador reprogramado; La Tercera) | UOCT / SEREMITT RM, Dirección de Tránsito de Las Condes |
| Bahía escolar 60 × 2,5 m | 562 UF (precios SERVIU 2025, M6) | Dirección de Tránsito y DOM de Las Condes, convenio con los colegios |
| Entrada escalonada | 0 | Colegios, SEREMI de Educación |
| *(PM, no viable hoy)* Salida a 2 pistas | 1.173 UF (rango 47–1.484, M6) | Costanera Norte / MOP-DGC si está en la faja concesionada; si no, SERVIU / DOM |

**Beneficio social:**
- Supuestos del cálculo:
  - Valor social del tiempo de viaje urbano: 3.126 CLP/h por pasajero (MDSF, Precios Sociales 2025).
  - 1,4 personas por auto `[SUPUESTO]` (rango 1,2–1,6).
  - 245 días hábiles al año `[SUPUESTO]`.
- Resultado para la propuesta AM (`resultados/kennedy_manquehue/ahorro.md`, `python -m gemelo.ahorro`):
  - Macro: **20 veh-h/día** ahorradas (41 con la mediana Monte Carlo), 4.900 veh-h/año, **21,5 MM CLP/año** (18,5–24,6 según ocupación). Recupera la inversión (582–642 UF) en 13–14 meses.
  - Con entrada escalonada: 44 veh-h/día, 47,6 MM CLP/año, unos 6 meses.
  - CO2 `[SUPUESTO]` (demora = ralentí, 0,6–1,8 L/h, Argonne; 2,35 kg CO2/L, EPA): ≈ 14 t/año (7–21); 31 t/año con escalonamiento.
  - Micro: ≈ 35.000 UF/año, en semanas.
- Contra UF 10 millones de una obra de nudo como los túneles Lo Ruiz, **el gemelo prueba antes de construir.**

**Concesión (Costanera Norte, eje Kennedy):**
- La propuesta AM no toca la faja concesionada ni reduce los viajes completados, así que no le quita tránsito pagado.
- La tarifa por km de autos (Cat. 1) es de $107 fuera de punta, $206 en punta y $321 en saturación (Meganoticias, sep. 2026, con base en el MOP; verificar en el decreto tarifario). La tarifa de saturación ya es un incentivo de precio por congestión.
- Si la medida PM entra a la faja, se paga con un convenio compensado por plazo o por pago (DS 900, art. 19). Proponemos que el convenio premie el nivel de servicio medido (`[SUPUESTO]`: idea del equipo).

## Supuestos y límites
- **Demanda sin conteos de flujo:**
  - Kennedy 4.400–4.800 veh/h, inferido de las velocidades.
  - Apoderados 484 veh/h (rango 165–1.058), de la matrícula MINEDUC más factores `[SUPUESTO]`.
  - Giros `[SUPUESTO]`.
- **Geometría:** el modelo es un diamante esquemático; la vía real tiene calzadas laterales y la rotonda Irene Frei.
- **SUMO:** una sola semilla.
- **Día completo:** fuera de 06:30–09:30, perfil horario `[SUPUESTO]` (el horario de las puntas sí sale de las velocidades medidas).
- **n/d:** OPEX de las medidas, tarifa exacta por pórtico de Costanera Norte en el nudo y horario TBP/TS del tramo.

Detalle: `SUPUESTOS.md` · repositorio: https://github.com/Mxtiilxz/CeroTaco · visor: https://mxtiilxz.github.io/cerotaco/
