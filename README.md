# Cauce (antes CeroTaco)

Que el taco no se desborde. Gemelo digital que prueba medidas para bajar la congestión en un nudo vial y verifica que la fila no se mueva a calles vecinas. Hackathon Infrafuturo, track Digital Twins.

Caso principal: Av. Presidente Kennedy x Av. Manquehue Norte. Referencia: Vespucio Norte x Ruta 5.

Demo en línea: https://certaco.vercel.app/ (visor + Explorar cualquier cruce de Santiago; espejo estático en https://mxtiilxz.github.io/CeroTaco/). Enlace directo a un cruce de ejemplo de Explorar: https://certaco.vercel.app/?nudo=explorar&caso=apoquindo.

## Correr
```bash
pip install -r requirements.txt
python -m gemelo.todo                      # simula, genera reportes y datos del visor
cd visor && npm install && npm run dev     # visor 2D/3D
```
Reportes en `resultados/<nudo>/reporte.html`.

## Resultado Kennedy x Manquehue (misma demanda, mejor ajuste a velocidades observadas; sin conteos de flujo)
| Escenario | Demora total (veh-h) | ¿Traslada taco? |
|---|---|---|
| Actual | 432 | - |
| Solo semáforos adaptativos | 459 | Sí, a Manquehue norte |
| Propuesta CeroTaco AM | 412 (−5 %) | No |
| Propuesta + entrada escolar escalonada | 388 (−10 %) | No |
| Propuesta AM en SUMO (micro, misma demanda y semilla) | 2.376 vs 3.638 (−35 %) | No |

La propuesta elimina la fila de Manquehue sur (150 m → 0) y no traslada el taco en ninguna réplica Monte Carlo ni en ningún punto de la grilla de robustez. La cifra a presentar es la del mejor ajuste: −5 % (−10 % con entrada escalonada) en el CTM y −35 % en SUMO. En la grilla de robustez la ganancia va de 0 % a −85 % según cuánta fila tenga Manquehue (`resultados/robustez_o3.md`); el −36 % y el −87 % de versiones anteriores usaban supuestos que los datos observados no respaldan. Ver `docs/RECOMENDACION_COMUN.md`.

## Más
- `CLAUDE.md`: contexto, arquitectura y reglas de trabajo (también para otras IAs vía `AGENTS.md`).
- `TAREAS.md`: pendientes y responsables.
- `docs/QUALITY_CHECK.md`, `docs/COORDINACION.md`, `docs/VALIDACION_METRICAS.md`.
- `SUPUESTOS.md`, `docs/MODELO.md`, `sumo/README.md`, `visor/README.md`.

Equipo: Oscar Pichuman, Benjamín Buzeta, Matías López.
