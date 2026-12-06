# Modelo y uso detallado (CeroTaco)

Simulador macroscópico reproducible para responder: ¿cómo reducir la congestión sin mover el taco a otra calle?
Caso principal (nuestra solución): Av. Presidente Kennedy x Av. Manquehue Norte, con punta escolar.
Referencia / métrica de comparación: enlace Vespucio Norte x Ruta 5 Norte.

## Uso: un solo comando

```bash
pip install -r requirements.txt
python -m gemelo.todo            # corre ambos nudos, reportes, Monte Carlo y regenera los JSON del visor
```

Un nudo suelto: `python -m gemelo configs/kennedy_manquehue.yaml --mc 10`.

Cada corrida deja en `resultados/<nudo>/`:

- `reporte.html`: reporte autocontenido (tablas, gráficos, prueba de no desplazamiento, costos y permisos)
- `comparacion.csv`: métricas por escenario (viajes completados y pendientes, demora total y media, demora en calles aledañas, ahorro anual, Δ ingreso de peaje, CAPEX)
- `elementos_<escenario>.csv`: demora y fila máxima/media por tramo y por origen
- `series_<escenario>.csv`: series cada 60 s (fila por tramo, cola en origen, vehículos en red, completados)
- `prueba_desplazamiento_<escenario>.csv`: cumple / no cumple por calle aledaña
- `montecarlo.csv`: réplicas con variabilidad diaria de demanda (semillas fijas 1000+k, reproducible)

## Modelo

- Cell Transmission Model (Daganzo) con paso de 5 s, caída de capacidad al descargar una cola (8 %), merges con reparto por pistas y diverges con FIFO parcial.
- Orígenes con cola vertical: si la red no acepta vehículos, la fila queda "aguas arriba" y se cuenta como demora de esa calle.
- Control: semáforos fijos o adaptativos (max-pressure), ramp metering ALINEA coordinado con detector de cola en el cuello de botella y queue override (si la fila llega al 85 % del ramal se libera, para no empujarla a la calle).
- Incentivo tarifario: traslada una fracción de la demanda de punta a los hombros y recalcula ingresos de peaje con la tarifa TBFP/TBP del pórtico.
- Prueba de no desplazamiento: cada tramo marcado `aledana: true` y cada origen local se compara contra el escenario actual. Falla si la demora sube más de max(5 %, 5 veh-h) o la fila máxima crece más de 50 m (configurable en `prueba_desplazamiento`).

## Agregar un nudo nuevo

Copiar un YAML de `configs/` y editar:
1. `enlaces`: largo, pistas, velocidad, `aledana`, `portico`.
2. `nodos`: entradas, salidas, `giros` (proporciones), `semaforo` (ciclo, fases, splits), `fifo`.
3. `origenes`: `punta_vehh` (o `perfil_vehh` con conteos reales por intervalo de 15 min).
4. `escenarios`: medidas a activar (`ramp_metering`, `semaforos_adaptativos`, `incentivo`, `cap_mult`).
5. `medidas`: costos (UF) y permisos; `enlace_xy` para el mapa esquemático.

## Resultados actuales (supuestos, no calibrados)

Demora total en la punta AM, determinista (mediana Monte Carlo entre paréntesis):

| Vespucio Norte x Ruta 5 | veh-h | Desplaza taco |
|---|---|---|
| Actual | 989 (1.341) | – |
| Solo incentivo tarifario | 492 (582) | No |
| Metering + semáforo adaptativo | 1.068 (1.309) | No |
| Metering + semáforo + incentivo | 526 (678) | No |
| Integral (+ berma en punta) | 2 (2) | No |

| Kennedy x Manquehue (con punta escolar) | veh-h | Demora en Manquehue | Desplaza taco |
|---|---|---|---|
| Actual | 522 (640) | 70 | – |
| Solo semáforos adaptativos + metering | 316 (433) | 78 | Sí |
| Propuesta, misma demanda | 68 (117) | 0 | No |
| Propuesta + entrada escolar escalonada (complemento) | 58 (112) | 0 | No |

Propuesta Kennedy (misma demanda): semáforos max-pressure en ambos cruces del diamante con protección de calles vecinas (la fila en Manquehue pesa 2,5 veces), metering en la entrada a Kennedy, ensanche de la salida Kennedy→Manquehue a 2 pistas y bahía de detención escolar que libera la pista ocupada por apoderados (07:15–08:15). Baja la demora total 87 % en el caso base del YAML (entre 59 % y 90 % en las réplicas) y deja Manquehue sin fila adicional, también en las 10 réplicas Monte Carlo. Los semáforos adaptativos solos mejoran la expresa pero empujan la fila a Manquehue: la prueba lo detecta.

Lectura Vespucio (referencia): el metering solo no alcanza porque los ramales guardan pocos vehículos; el beneficio viene de bajar la demanda de punta (incentivo) y de sumar capacidad en el cuello (berma).

Ver `SUPUESTOS.md` antes de presentar cifras.

## Visor web

`visor/`: React + deck.gl + MapLibre sobre resultados precalculados. Exportar con `python -m gemelo.export_web configs/vespucio_norte_ruta5.yaml configs/kennedy_manquehue.yaml --out visor/public/data` y ver `visor/README.md`. Sitio estático listo en `visor/dist/`.
