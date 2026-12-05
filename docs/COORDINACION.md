# Coordinación entre integrantes y sus agentes

## Dueños
Ver tabla de dueños en `TAREAS.md` y `.github/CODEOWNERS`. El dueño revisa y aprueba los PR que tocan su carpeta. Nadie edita la carpeta de otro sin avisar.

## Flujo
1. `git pull origin main` antes de empezar.
2. Rama `<nombre>/<tarea>` (ej. `benjamin/sumo-propuesta`, `oscar/evidence-kennedy`, `matii/visor-kpis`).
3. Marcar la tarea "en curso" en `TAREAS.md` en el primer commit de la rama.
4. Commits pequeños en español: `<área>: <qué>` (ej. `ctm: rango de caida_cap en sensibilidad`).
5. Antes del PR: `python -m gemelo.todo` sin error (y `npm run build` si tocaste `visor/`).
6. PR a `main` con: qué, por qué, cómo se probó, archivos de resultados. Revisa el dueño del área; si tocas `configs/`, también revisa otro integrante.
7. Merge, borrar rama, marcar "hecha" en `TAREAS.md`.

## Investigación y convergencia (quality check)
- Cada estudio va en `docs/investigacion/<nombre>/`. El de `equipo_matii/` es la base actual (arquitectura, costos/permisos/concesión, ficha).
- Cada agente corre `docs/QUALITY_CHECK.md` y entrega `resultados/qc_<nombre>.md` + `resultados/qc_<nombre>/` (CSV de sensibilidad).
- Convergencia: cuando estén los QC, un agente (cualquiera) junta los reportes en `docs/RECOMENDACION_COMUN.md`:
  - Parámetro por parámetro: si 2 de 3 QC coinciden, se adopta; si no, se usa el valor con fuente; si ninguno tiene fuente, se queda el actual y se reporta como rango.
  - Medidas: se mantiene una medida solo si es viable en los 3 QC o condicional con actor claro.
  - Cambios aceptados van en un único PR `config/recomendacion-comun` que actualiza `configs/`, `SUPUESTOS.md` y la tabla de resultados de `CLAUDE.md` y `README.md`.
- Hora límite de convergencia sugerida: dom 6 dic 09:00 (deja margen para demo y pitch).

## Reglas para agentes
- Leer `CLAUDE.md` completo al inicio de cada sesión.
- No inventar datos, fuentes ni historial. Si falta un dato: n/d y anotarlo en `SUPUESTOS.md`.
- No tocar archivos de otra área sin dejarlo explícito en el PR.
- No subir archivos > 10 MB ni salidas regenerables pesadas.
- No hacer push a `main`.
