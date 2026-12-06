# Cauce: que el taco no se desborde · ficha final (C3)

Hackathon Infrafuturo 2026 · Digital Twins para la movilidad urbana · Oscar Pichuman, Benjamín Buzeta, Matías López · 6 dic 2026 · **https://caucevial.vercel.app/**
Cifras de Kennedy calibradas con velocidades medidas (C2, `docs/RECOMENDACION_COMUN.md`). `[SUPUESTO]` = sin fuente; n/d = falta el dato.

## Problema (dato real: Mapbox, lun–vie 5–9 oct 2026, franjas de 15 min, `evidence/`)
Av. Presidente Kennedy × Av. Manquehue Norte (Las Condes):
- **Manquehue al sur del puente cae al 32 % de su velocidad libre a las 08:30**; el cruce norte→sur tarda 2,2 veces lo normal (39 % a las 17:00).
- Kennedy junto al nudo va al 52 % a las 08:30. **La salida Kennedy→Manquehue no tiene fila en la mañana (64–78 %)**: ensancharla ataca un cuello que la AM no tiene.
- La punta coincide con la entrada de **4.701 alumnos de 5 colegios a < 900 m** (MINEDUC 2025).

## Propuesta AM (misma demanda) y resultado
1. **Max-pressure acotado** en los 2 cruces de Manquehue: fila de Manquehue pesa 2,5; verde mínimo 35 s por fase.
2. **Bahía escolar** en Manquehue sur (07:15–08:15). 3. Complemento: **entrada escolar escalonada** (30 % de la punta, ±30 min).

| Punta AM 06:30–09:30 | Demora (veh-h) | Δ | Manquehue (vecinas) | ¿Traslada? |
|---|---|---|---|---|
| Actual | 432 (MC p10–p90 309–918) | – | 29 | – |
| Solo semáforos adaptativos + metering | 459 | +6 % | 64 | **Sí** |
| **Propuesta AM** | **412** | **−5 %** | **0** | **No** |
| Propuesta + escalonada | 388 | −10 % | 0 | No |
| Propuesta, micro SUMO (1 semilla) | 2.376 vs 3.638 | −35 % | 34 vs 54 | No |

No traslada en 10 réplicas Monte Carlo, en la grilla de robustez (36 combinaciones), en SUMO ni en ningún periodo del día de 24 h. Mismos viajes completados (20.581). Prueba de no traslado: falla si una calle vecina gana > 5 % (o 5 veh-h) de demora, o > 50 m de fila.
**Punta PM (16–20 h), probada y no viable hoy:** la salida a 2 pistas no cambia la demora (379 veh-h; la salida no se satura) y el semáforo de acceso a Kennedy la sube 3,8 % y traslada fila a Manquehue sur (`resultados/kennedy_manquehue/punta_pm/resumen.md`). Lo medido muestra el giro Kennedy→Manquehue sur a 2,0× a las 18:00, y el modelo no lo reproduce (demanda PM `[SUPUESTO]`).

## Costos, beneficio, permisos y concesión
| Medida | CAPEX | Permiso |
|---|---|---|
| Max-pressure, 2 cruces | ≥ 20–80 UF: reprogramar 10–40 UF/controlador ([La Tercera 2021](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/)); detectores n/d | UOCT/SEREMITT y Dir. de Tránsito Las Condes, 5–14 meses ([Guía MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf)) |
| Bahía escolar 60 × 2,5 m | 562 UF ([SERVIU 2025](https://serviuvalparaiso.minvu.gob.cl/wp-content/uploads/2025/04/RES.-EX.-N%C2%B0-3803-DE-FECHA-17-04-2025-LISTADO-OBRAS-NUEVAS.pdf), M6) | Tránsito y DOM Las Condes `[SUPUESTO]`, convenio colegios |
| Entrada escalonada | 0 `[SUPUESTO]` | Colegios, SEREMI de Educación |
| *(PM, no viable hoy)* Salida a 2 pistas | 1.173 UF (47–1.484, M6) | MOP-DGC si está en la faja ([DS 900 art. 19](https://iura.cl/dto-900-mop/19)); si no, SERVIU/DOM |

**Beneficio social** (VST 3.126 CLP/h-pasajero, [MDSF 2025](https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf); 1,4 pas/auto y 245 días `[SUPUESTO]`): **20 veh-h/día ahorradas, 21,5 MM CLP/año** (18,5–24,6 según ocupación), recupera 582–642 UF en 13–14 meses; con escalonada 44 veh-h/día y 47,6 MM CLP/año (~6 meses); ≈ 14 t CO2/año `[SUPUESTO]` (`resultados/kennedy_manquehue/ahorro.md`). Micro ≈ 35.000 UF/año. Una obra de nudo (Lo Ruiz) cuesta UF 10 millones: **el gemelo prueba antes de construir.**
**Concesión (Costanera Norte):** la propuesta AM no toca la faja ni reduce tránsito pagado. Tarifa Cat. 1 por km $107 / $206 / $321 (fuera de punta / punta / saturación; Meganoticias sep. 2026, verificar en decreto). Medidas en la faja: convenio compensado (DS 900 art. 19).

## Explorar: cualquier cruce
Se marca un círculo en cualquier punto de Gran Santiago y la web repite el proceso de Kennedy en ~1–2 min: red OSM → demanda (velocidades Mapbox + Webster, o por clase de vía) → actual vs reprogramación vs semáforo adaptativo (misma demanda, 24 h) → prueba de no traslado → ficha con costos, permisos y datos que faltan, cada cifra desde `configs/catalogo_medidas.yaml` con fuente. La IA solo redacta.
Probado hoy en producción (`resultados/qc_oscar/explorar.md`): Apoquindo × Manquehue, Providencia × Pedro de Valdivia e Irarrázaval × Pedro de Valdivia corren y no trasladan; recomiendan reprogramar (ciclo 60 s, ≈ −32 % de demora).
**Límites:** resultado exploratorio, no calibrado. Hoy Mapbox responde 401 en producción, así que la demanda es por clase de vía, y el −32 % sale casi igual en los 3 cruces porque refleja el ciclo supuesto (100 s), no el cruce. Para calibrar un cruce: conteos o programación UOCT.

## Supuestos y límites
Sin conteos: Kennedy 4.400–4.800 veh/h inferido de velocidades; apoderados 484 veh/h (165–1.058) desde matrícula y factores `[SUPUESTO]`; giros `[SUPUESTO]`. Geometría esquemática (diamante). SUMO: 1 semilla. Día 24 h: perfil fuera de la punta `[SUPUESTO]`. n/d: OPEX, tarifa por pórtico del nudo. Detalle: `SUPUESTOS.md` · https://github.com/Mxtiilxz/Cauce
