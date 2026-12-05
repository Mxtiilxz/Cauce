# Quality check (QC) con los estudios de cada integrante

Objetivo: que el agente de cada integrante audite lo ya implementado usando su propia investigación, proponga cambios con evidencia y que el equipo converja a UNA recomendación común antes de la entrega (dom 6 dic 13:00).

## Instrucción para el agente (copiar como prompt)

> Lee `CLAUDE.md`, `docs/VALIDACION_METRICAS.md`, `SUPUESTOS.md` y los estudios en `docs/investigacion/`. Mi estudio está en `docs/investigacion/<mi_nombre>/`. Ejecuta el QC de `docs/QUALITY_CHECK.md` sobre mi área (ver dueños en `TAREAS.md`), corre los comandos, y escribe `resultados/qc_<mi_nombre>.md` con la plantilla. No cambies `configs/` directamente: propone cambios en el reporte y, si el equipo los aprueba, en un PR aparte.

## Pasos

1. Subir el estudio propio a `docs/investigacion/<nombre>/` (markdown; fuentes con link).
2. Correr la línea base: `python -m gemelo.todo` (debe terminar sin error).
3. Revisar cada punto de la lista de abajo contra el estudio propio. Marcar Aprobado / Observado / Rechazado.
4. Para cada parámetro que el estudio contradiga: correr sensibilidad con el valor del estudio y con el rango de `VALIDACION_METRICAS.md`.
5. Escribir `resultados/qc_<nombre>.md` y abrir PR `<nombre>/qc`.
6. Convergencia: ver `docs/COORDINACION.md`.

## Lista de verificación

| # | Qué verificar | Criterio Aprobado | Observado si |
|---|---|---|---|
| M1 | Definición de demora, fila, completados y pendientes (`VALIDACION_METRICAS.md` §1) | Coincide con la que pide el track y con la literatura del estudio | El estudio usa otra definición o umbral |
| M2 | Prueba de no traslado (§2) | Umbrales defendibles ante UOCT; calles aledañas correctas | Falta una calle vecina relevante o el umbral es arbitrario |
| M3 | Misma demanda en actual y propuesta | `generados` idéntico en `comparacion.csv` para escenarios principales | Difiere |
| P1 | Capacidades, onda, densidad, caída de capacidad | Valor dentro del rango del estudio | Fuera de rango o resultado cambia de signo en el barrido |
| P2 | Demandas por acceso y punta escolar | Respaldadas por conteo, UOCT o estimación documentada | Sin respaldo y la conclusión cambia en el rango |
| P3 | Giros y ciclos semafóricos | Consistentes con terreno / imagen satelital | Inconsistentes |
| G1 | Geometría (pistas, largos, ramales) de Kennedy x Manquehue | Coincide con imagen satelital u OSM | Difiere en pistas o tipo de enlace |
| V1 | Viabilidad técnica de cada medida (max-pressure, metering, ensanche, bahía escolar) | Hay casos reales o tecnología disponible en Chile | No existe o no aplica al lugar |
| V2 | Permisos y actor responsable | Actor correcto (UOCT, municipio, MOP-DGC, concesionaria) | Actor o trámite errado |
| V3 | Costos y plazos | CAPEX/OPEX con fuente o rango justificado | `null` o sin fuente |
| V4 | Incentivo para la concesión | La propuesta no reduce tránsito pagado o propone compensación | Reduce ingresos sin compensación |
| R1 | Robustez | Propuesta mejora y no traslada en Monte Carlo y en todo el rango P1–P3 | Falla en parte del rango (ej. O_ESC=300, ver §4 de VALIDACION) |
| R2 | Reproducibilidad | `python -m gemelo.todo` y `npm run build` corren en un PC limpio | Falla |

## Comandos

```bash
python -m gemelo.todo                                                  # línea base completa
python -m gemelo configs/kennedy_manquehue.yaml --mc 20 --out resultados/qc_<nombre>/mc20   # más réplicas

# Sensibilidad (sin editar YAML): una o varias --param, producto cartesiano
python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml \
  --param parametros.caida_cap=0.0,0.08,0.15 \
  --param origenes.O_K.punta_vehh=4000,4800,5600 \
  --escenarios semaforos,propuesta --out resultados/qc_<nombre>/sens_cap_demanda

python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml \
  --param escenarios.propuesta.peso_aledana=1.5,2.0,2.5,3.0,4.0 \
  --param origenes.O_ESC.punta_vehh=300,600 --escenarios propuesta --out resultados/qc_<nombre>/sens_peso

python -m gemelo.sensibilidad configs/kennedy_manquehue.yaml --param origenes.O_ESC.punta_vehh=600 --mc 10 \
  --escenarios propuesta --out resultados/qc_<nombre>/mc_propuesta   # Monte Carlo con override

cd sumo && ./correr_todo.sh kennedy_manquehue     # micro (Benjamín); comparar kpi_actual.json con CTM actual
```
Rutas con índice de lista: `restricciones_temporales.0.cap_mult=0.5`. Valores se leen como YAML (`null`, `true`, números).

## Plantilla `resultados/qc_<nombre>.md`

```markdown
# QC <nombre> – <fecha hora>
Estudio base: docs/investigacion/<nombre>/<archivo>.md
Commit evaluado: <git rev-parse --short HEAD>

## Resultado por punto
| # | Estado (Aprobado/Observado/Rechazado) | Evidencia (archivo, fuente o CSV) | Comentario |
|---|---|---|---|
| M1 | | | |
...

## Cambios de parámetros propuestos
| Ruta YAML | Actual | Propuesto | Fuente | Efecto en demora propuesta | ¿Sigue sin traslado? |
|---|---|---|---|---|---|

## Viabilidad de medidas
| Medida | Viable (sí/no/condicional) | Tecnología / caso real | Actor y permiso | Costo con fuente |
|---|---|---|---|---|

## Recomendación
Una frase: mantener / ajustar / cambiar la propuesta, y por qué.
```
