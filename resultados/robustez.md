# Robustez de la propuesta Kennedy x Manquehue (B2 + B6, Benjamín)

Fecha: dom 6 dic 2026, madrugada. Base: `main` en `f591095`, que ya incluye la calibración O3 de Oscar.
Rama: `benjamin/robustez`. No se modificó `configs/`; los valores alternativos se aplican en memoria.
Todas las cifras son del CTM con demandas supuestas, sin conteos de flujo.

Reproducir (≈ 25 min con 20 núcleos; `--rapido` para probar):
```bash
python -m gemelo.robustez configs/kennedy_manquehue.yaml --out resultados/robustez/kennedy_manquehue
```
Salidas en `resultados/robustez/kennedy_manquehue/`:
- `robustez.csv`: una fila por punto × control.
- `resumen_controles.csv`: fracción de la grilla en que funciona cada control.
- `funciona_por_parametro.csv`: funciona / no funciona por parámetro.
- `mapa_robustez.png`: el mapa de abajo.

## Qué se barrió
**Incertidumbre (lo que no controlamos), 162 puntos:**

| Parámetro | Valores | Por qué |
|---|---|---|
| `caida_cap` | 0 / 0,08 / 0,15 | Literatura 3–18 %; Anderson y Davis no encuentran caída (QC Benjamín) |
| `O_K` (Kennedy) | 4.400 / 4.800 / 5.200 | O3: las velocidades no respaldan bajar a 4.000 |
| fracción Kennedy→Manquehue (`N1.giros`) | 0,10 / 0,15 / 0,20 | O3: 0,10 es el mejor ajuste (la salida no tiene fila en lo observado); 0,20 es el YAML |
| forma horaria | YAML / corrida 2 franjas (O3) | La punta observada es 08:15–08:45 |
| `O_ESC` (punta escolar) | 300 / 600 / 1.000 | Hallazgo R1 |

**Control (lo que podemos ajustar en la propuesta), 80 combinaciones:**

| Control | Valores |
|---|---|
| `peso_aledana` | 1,5 / 2,0 / 2,5 / 3,0 / 3,5 |
| `peso_enlace` para Manquehue norte (`MQN_up`, `MQN_mid`) | igual a `peso_aledana` / 4 / 6 / 8. Es nuevo en `engine.py` y opcional |
| ensanche de la salida (`cap_mult` de `R_off`) | 1 (sin) / 2 (YAML) |
| verde mínimo de los semáforos adaptativos | 15 s (YAML) / 25 s |

**Clasificación** de cada punto, propuesta contra actual con la misma demanda:
- **Funciona:** pasa la prueba de no traslado y baja la demora total al menos 5 %.
- **Neutra:** pasa la prueba, pero no baja la demora.
- **Traslada:** no pasa la prueba.

## Resultado
![mapa](robustez/kennedy_manquehue/mapa_robustez.png)

Mapa con caída de capacidad 0,08 y forma corrida (O3). Cada celda indica la Δ de demora total contra el actual.

| Configuración | Funciona | Sin traslado | Δ mediana | Peor caso | Caso base YAML | Mejor ajuste O3 (salida 0,10) |
|---|---|---|---|---|---|---|
| Solo semáforos + metering | 4 % | 7 % | −1 % | – | −12 %, traslada | +6 %, traslada |
| **Propuesta del YAML** (peso 2,5, ensanche, verde mín 15 s) | **22 %** | **40 %** | −4 % | +3.800 % | **−36 %**, no traslada | **+11 %, traslada a MQN_up** |
| **Propuesta robusta** (peso 2,5, peso MQN 4, sin ensanche, verde mín 25 s) | **51 %** | **70 %** | −15 % | +91 % | −24 %, no traslada | −4 %, traslada (borde) |
| Variante calibrada (peso 2,0, peso MQN 4, sin ensanche, verde mín 25 s) | 47 % | 56 % | −15 % | +335 % | −31 %, no traslada | **−6 %, no traslada** |

"Base YAML" = caída 0,08, Kennedy 4.800, salida 0,20, forma del YAML, escolar 600. "Mejor ajuste O3" = lo mismo con salida 0,10 y forma corrida.

### Funciona / no funciona por parámetro (propuesta robusta; fracción de la grilla en que funciona)
| Parámetro | Valor: funciona (sin traslado) |
|---|---|
| Caída de capacidad | 0: 41 % (59 %) · 0,08: 59 % (74 %) · 0,15: 52 % (78 %) |
| Kennedy veh/h | 4.400: 61 % (98 %) · 4.800: 56 % (57 %) · 5.200: 35 % (56 %) |
| Fracción Kennedy→Manquehue | 0,10: 31 % (54 %) · 0,15: 50 % (72 %) · 0,20: 70 % (85 %) |
| Forma horaria | YAML: 56 % (72 %) · corrida: 46 % (69 %) |
| Punta escolar veh/h | 300: 15 % (48 %) · 600: 63 % (72 %) · 1.000: 74 % (91 %) |

Con el YAML actual: punta escolar 300 → 7 %; salida 0,10 → 0 %; Kennedy 4.800 → 15 %. Detalle en `funciona_por_parametro.csv`.

## Conclusiones
1. **Ningún control funciona en todo el rango.** La mejor configuración funciona en la mitad de la grilla y no traslada en el 70 %. La cifra se presenta como rango y con su condición.
2. **La propuesta necesita que la salida Kennedy→Manquehue se sature.** Con 0,20, la propuesta robusta funciona en el 70 % de la grilla. Con 0,10, que es lo observado según O3, funciona en el 31 %. En el mejor ajuste O3 la ganancia cae a alrededor de −5 %. La única configuración que no traslada ahí es la variante calibrada (peso 2,0), que logra −6 %.
3. **El taco se traslada a Manquehue norte (`MQN_up`).** Es la calle que más falla con el YAML: 85 de 97 fallas. Darle un peso propio de 4 en max-pressure sube la cobertura sin traslado de 37 % a 49 % en toda la grilla. Con pesos de 6 u 8 la protege más, pero la demora total sube porque la fila se va a Kennedy.
4. **Un verde mínimo de 25 s es la palanca más barata.** Sube la cobertura de 11 % a 34 % (funciona) promediando todos los controles. Con 15 s, max-pressure deja fases casi sin verde y se forman filas largas: de los 159 casos con más de +1.000 %, 158 son con 15 s.
5. **El metering no restringe en el CTM.** Da la misma demora con y sin él en todos los puntos probados, porque el cuello activo es la restricción aguas abajo `D_K` (sin caída de capacidad) o Manquehue. No aporta ni resta. Mantenerlo solo como respaldo operativo.
6. **El ensanche, tal como está modelado, no ayuda.** En el motor, `cap_mult` duplica el almacenamiento de `R_off` en todo su largo, pero no la descarga en el semáforo. Además reduce a la mitad la presión que max-pressure ve en la salida. Con el ensanche, la cobertura baja de 25 % a 20 %. En un experimento con max-pressure y descarga que sí cuentan el ensanche, la ganancia sube mucho, pero también sube el traslado. Es un resultado del modelo, no de la medida: queda como limitación en `SUPUESTOS.md` y su efecto real se prueba en SUMO (B3).
7. **La punta escolar baja (300 veh/h) sigue siendo el caso difícil** (R1): ahí la propuesta casi nunca funciona. Con poca demanda escolar, Manquehue no tiene fila que aliviar y la protección solo cuesta.

## Recomendación para C2 (no aplicada a `configs/`)
| Ruta YAML | Actual | Propuesto | Efecto |
|---|---|---|---|
| `nodos.T1/T2.semaforo.verde_min_s` | 15 | 25 | Elimina los peores casos; mayor ganancia en robustez |
| `escenarios.propuesta.peso_enlace` (nuevo) | – | `{MQN_up: 4, MQN_mid: 4}` | Protege Manquehue norte, donde aparece el traslado con O3 |
| `escenarios.propuesta.cap_mult.R_off` | 2,0 | quitar del CTM o corregir el motor; evaluar en SUMO | En el CTM resta robustez por cómo está modelado |
| `escenarios.propuesta.peso_aledana` | 2,5 | 2,5 (2,0 si se adopta el mejor ajuste O3) | 2,0 es el único que no traslada con salida 0,10 |
| `escenarios.propuesta.ramp_metering` | sí | mantener, sin atribuirle beneficio | No restringe en el CTM |

**Mensaje para el pitch:** CeroTaco no traslada el taco en el 70 % de los escenarios plausibles. Cuando la salida a Manquehue se satura, la demora baja entre 20 % y 40 %. Si la salida no se satura, como sugieren las velocidades observadas, la ganancia es chica (≈ −5 %). El gemelo muestra cuándo funciona, no una cifra única.
