# SUMO Kennedy x Manquehue: actual vs propuesta (B3 + B4 + B5, Benjamín)

> **Actualización C2 (6 dic):** `comparacion_sumo.md` y las trayectorias del visor ahora son de la configuración C2. Es decir: mejor ajuste O3 y propuesta AM con max-pressure (peso 2,5, verde mínimo 35 s) y bahía, sin ensanche ni metering.
> Resultado: demora total 3.638 → 2.376 veh-h (−35 %), sin traslado; Manquehue norte también mejora (54 → 34 veh-h). Ver `docs/RECOMENDACION_COMUN.md`.
> Lo que sigue es la corrida B3 anterior, con la demanda del YAML antiguo.

Fecha: dom 6 dic 2026, madrugada. Rama `benjamin/sumo-propuesta` (sobre `benjamin/robustez`, PR 8).
Red esquemática con trazado OSM (PR 3). Demanda del YAML actual, sin la calibración O3: 21.812 vehículos, 1.000 peatones y semilla 42 en todos los escenarios.
Tabla completa: `sumo/salidas/kennedy_manquehue/comparacion_sumo.md` (y `.json`).

Reproducir: `cd sumo && ./correr_todo.sh kennedy_manquehue` (≈ 25 min). Para las variantes:
`python correr.py --config ../configs/kennedy_manquehue.yaml --escenario propuesta --variante propuesta_mqn16 --peso-aledana 2.5 --peso-mqn 16 --verde-min 25 --red red.net.xml`.

## Qué cambió en el micro
- **B5:** los semáforos usan las fases y los splits del YAML. Antes usaban el reparto por defecto de SUMO, que en T2 juntaba ambos accesos en una fase de 87 s. Por eso el "actual" de SUMO es distinto del anterior: demora media de 162 s antes y 250 s ahora.
- **B3:** propuesta con max-pressure por TraCI (misma regla y pesos del CTM), ensanche de 100 m en la salida y bahía escolar fuera de la pista. Mismas rutas y semilla que el actual.
- **B4:** trayectorias de la propuesta en el visor (`fcd_kennedy_manquehue_propuesta.min.json`, 7,9 MB). La ventana de "ver micro" queda en 07:30–08:00 para ambos escenarios, para no pasar de 10 MB.

## Resultado (veh-h; demora total = timeLoss en la red + espera para entrar)
| Escenario | Demora total | Δ vs actual | Pendientes 09:30 | MQN_up demora / fila | ¿Traslada taco? |
|---|---|---|---|---|---|
| Actual (splits YAML) | 5.313 | – | 2.740 | 66 / 600 m | – |
| Propuesta del YAML (peso 2,5, ensanche, verde mín 15 s) | 4.743 | −11 % | 1.910 | 336 / 600 m | **Sí, a Manquehue norte** |
| Propuesta robusta CTM (peso MQN 4, verde mín 25 s, sin ensanche) | 4.273 | −20 % | 1.816 | 157 / 377 m | Sí, a Manquehue norte |
| peso MQN 8 | 4.253 | −20 % | 1.829 | 81 / 304 m | Sí, en el borde (+15 veh-h, tolerancia 5) |
| **peso MQN 12** | 4.582 | **−14 %** | 2.077 | 55 / 305 m | **No** |
| **peso MQN 16** | 4.417 | **−17 %** | 2.190 | 42 / 304 m | **No** |

## Lectura
1. **SUMO confirma el riesgo que vieron el CTM calibrado y la O3.** La propuesta del YAML baja la demora total, pero traslada el taco a Manquehue norte: su demora sube de 66 a 336 veh-h. Max-pressure con peso 2,5 le quita verde a ese acceso.
2. **Hay una configuración que no traslada en SUMO.** Con un peso propio de 12–16 para Manquehue norte y verde mínimo de 25 s, la demora total baja entre 14 % y 17 % y ninguna calle vecina empeora más que la tolerancia. En el CTM bastaba un peso de 4; el micro pide más protección. Se presenta como rango (−14 a −20 %) y con esa condición.
3. **La ganancia viene de Manquehue sur y de la punta escolar, no de Kennedy.** La espera para entrar desde Manquehue norte→sur (`O_MQS`) baja de 2.145 a 1.150–1.330 veh-h y la de los apoderados (`O_ESC`), de 710 a 380–440. Kennedy (`K_up` + `O_K`) empeora en todas las variantes: +430 a +630 veh-h con peso MQN 4–16 y +920 con la propuesta del YAML, porque la expresa ya está llena (fila de 1.500 m) y la propuesta le da menos verde a la salida. Kennedy no es aledaña en la prueba; hay que decirlo en el pitch.
4. **La bahía escolar sí aporta en el micro.** Las detenciones de 40 s en la pista derecha (`AC_colegio`) bajan de 150 a 56–74 veh-h. En el CTM no tenía efecto.

## Limitaciones
- Una sola semilla: diferencias de pocos puntos entre variantes, por ejemplo entre peso 12 y 16, pueden ser ruido.
- Demanda del YAML sin el ajuste O3 (salida 0,20, forma original). Con la salida en 0,10 el CTM muestra ganancias mucho menores; esa combinación no se corrió en SUMO.
- Al terminar la simulación quedan entre 41 y 630 vehículos sin llegar. Su demora no entra en `timeLoss`, y el actual es el que más deja.
- Metering no implementado en SUMO. 12 teleportes por espera en la salida en la propuesta del YAML y 1 en el actual. Peatones: algunas colisiones peatón-peatón en los cruces, sin efecto en vehículos.
