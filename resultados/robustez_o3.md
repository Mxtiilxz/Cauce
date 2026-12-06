# Robustez sobre el mejor ajuste de Oscar (B2, Benjamín)

Fecha: dom 6 dic 2026, madrugada. Rama `benjamin/robustez-o3`, sobre `benjamin/b7-coherencia`: usa el motor con la salida a 2 pistas corregida.
Cifras del CTM con demandas supuestas. No se modificó `configs/`: los valores se aplican en memoria.

Reproducir (≈ 15 min):
```bash
python -m gemelo.robustez configs/kennedy_manquehue.yaml --grilla o3 --out resultados/robustez_o3/kennedy_manquehue
```

## Qué se barrió
**Incertidumbre, 36 puntos alrededor del mejor ajuste O3** (`resultados/qc_oscar/calibracion.md`):

| Parámetro | Valores | Mejor ajuste |
|---|---|---|
| Caída de capacidad | 0 / 0,08 / 0,15 | 0,08 |
| `O_K` | 4.400 / 4.800 | 4.400–4.800 |
| Fracción Kennedy→Manquehue | 0,10 / 0,15 | 0,10 |
| Forma horaria | corrida 2 franjas (punta 07:45–08:30) | corrida |
| `O_ESC` | 165 / 484 / 1.058 (rango O4, MINEDUC) | 484 |

**Control, 216 combinaciones:**
- `peso_aledana` 1 / 2,5 / 4.
- Peso propio de Manquehue norte: 0 / 4 / 8.
- Verde mínimo: 15 / 25 / 35 s.
- Metering: sí / no.
- Bahía escolar: sí / no.
- Entrada escalonada: 0 / 30 %.
- Sin ensanche de la salida: queda para la punta PM, según la indicación de Oscar.

La clasificación es la misma de `resultados/robustez.md`:
- **Funciona:** no traslada y baja la demora al menos 5 %.
- **Neutra:** no traslada, pero no llega a −5 %.
- **Traslada:** no pasa la prueba de no traslado.

## Resultado
![mapa](robustez_o3/kennedy_manquehue/mapa_robustez.png)

| Configuración | Funciona | Sin traslado | Δ mediana | Peor caso | En el mejor ajuste* |
|---|---|---|---|---|---|
| Solo semáforos + metering (YAML) | 11 % | 19 % | −1 % | +57 % | +6 %, traslada a MQN_up |
| Propuesta del YAML (peso 2,5, ensanche, metering, verde 15 s) | 22 % | 31 % | −41 % | +7 % | 0 %, traslada (borde) |
| **Propuesta AM (peso 2,5, verde mínimo 35 s, bahía, sin metering ni ensanche)** | **78 %** | **100 %** | **−42 %** | **0 %** | **−5 %, no traslada** |
| Propuesta AM + entrada escalonada 30 % (complemento) | 83 % | 100 % | −54 % | −2 % | −10 %, no traslada |

\* Mejor ajuste: caída 0,08, Kennedy 4.800, salida 0,10, forma corrida, escolar 484. El actual tiene ahí 432 veh-h.

## Conclusiones
1. **Con verde mínimo de 35 s, la propuesta AM nunca traslada el taco ni empeora la demora.** Esto se cumple en los 36 puntos.
   - Con 2 fases y ciclo de 100 s, cada fase queda entre 39 % y 61 % del verde. Max-pressure ajusta, pero no deja a nadie sin verde.
   - Con 15 s, todas las variantes trasladan o empeoran en el mejor ajuste: entre +1 % y +51 %.
   - Con 25 s queda en un rango de −4 % a +7 %.
2. **En el mejor ajuste de Oscar la ganancia es chica:** −5 % con la misma demanda, y −10 % con la entrada escalonada.
   - Crece cuando la punta escolar es mayor (−14 % a −23 % con 1.058 veh/h y salida 0,10).
   - Crece mucho más cuando la salida a Manquehue lleva más tráfico (−39 % a −85 % con salida 0,15).
   - Con la punta escolar baja (165) y salida 0,10 no hay fila que aliviar: Δ = 0.
3. **La prioridad a Manquehue ya la da `peso_aledana`.** Un peso propio de Manquehue norte (4 u 8) no mejora con verde 35 s y, con verdes menores, empuja la fila a Kennedy o a Manquehue sur. Recomendación: `peso_aledana` 2,5, sin `peso_enlace`.
4. **El metering empeora la punta AM.** Después de B7 el metering sí restringe, porque su umbral ahora usa la densidad por pista. Con verde 35 s, en el mejor ajuste la demora pasa de −4,6 % sin metering a −1,5 % con él. En toda la grilla, el metering sube la Δ en +1,3 puntos (mediana) y no la mejora en 3 de cada 4 casos: retiene en Manquehue una fila que la entrada a Kennedy no necesita frenar en la punta AM. Queda para la punta PM.
5. **La bahía escolar no cambia nada en el CTM.** Da la misma demora con y sin bahía en los 7.776 casos: la zona escolar en `MQS_out` no es el cuello del macro. En SUMO sí aporta: las detenciones bajan la demora en `AC_colegio` de 113 a 53 veh-h (`resultados/b7_coherencia.md`). Se mantiene por el micro y por la seguridad de los peatones.
6. **La propuesta del YAML (con ensanche y metering) no se sostiene en el mejor ajuste:** 0 % de ganancia y traslada a Manquehue norte en el borde.

## Para C2
Configuración AM recomendada:
- max-pressure en T1 y T2 con `peso_aledana` 2,5 y verde mínimo de 35 s.
- Bahía escolar.
- Entrada escalonada como complemento.
- Metering y ensanche de la salida, fuera de la punta AM (PM).

Mensaje: no traslada el taco en ningún escenario probado. La mejora va de 0 % a −85 % según cuánta fila tenga Manquehue; en el mejor ajuste es −5 %, o −10 % con la entrada escalonada.
