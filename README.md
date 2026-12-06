# CeroTaco

Cero taco trasladado. Gemelo digital que prueba medidas para bajar la congestión en un nudo vial y verifica que la fila no se mueva a calles vecinas. Hackathon Infrafuturo, track Digital Twins.

Caso principal: Av. Presidente Kennedy x Av. Manquehue Norte. Referencia: Vespucio Norte x Ruta 5.

Demo en línea: https://mxtiilxz.github.io/cerotaco/ (se publica sola en cada push a `main` que toque `visor/`).

## Correr
```bash
pip install -r requirements.txt
python -m gemelo.todo                      # simula, genera reportes y datos del visor
cd visor && npm install && npm run dev     # visor 2D/3D
```
Reportes en `resultados/<nudo>/reporte.html`.

## Resultado Kennedy x Manquehue (misma demanda, supuestos no calibrados)
| Escenario | Demora total (veh-h) | ¿Traslada taco? |
|---|---|---|
| Actual | 522 | - |
| Solo semáforos adaptativos | 316 | Sí, a Manquehue |
| Propuesta CeroTaco | 68 (-87 %) | No |

Caso base del YAML (salida Kennedy→Manquehue 20 %). Con el mejor ajuste de Oscar (salida 10 %) la ganancia es mucho menor: ver `resultados/robustez.md` y la recomendación común (C2).

## Más
- `CLAUDE.md`: contexto, arquitectura y reglas de trabajo (también para otras IAs vía `AGENTS.md`).
- `TAREAS.md`: pendientes y responsables.
- `docs/QUALITY_CHECK.md`, `docs/COORDINACION.md`, `docs/VALIDACION_METRICAS.md`.
- `SUPUESTOS.md`, `docs/MODELO.md`, `sumo/README.md`, `visor/README.md`.

Equipo: Matii, Benjamín Buzeta, Oscar Pichuman.
