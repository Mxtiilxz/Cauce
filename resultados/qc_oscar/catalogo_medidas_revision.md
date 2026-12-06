# Revisión de `configs/catalogo_medidas.yaml` (E1, Oscar)

Revisado contra `configs/catalogo_medidas.yaml` de main (PR #26, idéntico a `matii/api-explorar`) el 6 dic 2026. Fuentes cotejadas: `docs/investigacion/benjamin/costos_m6.md`, `docs/investigacion/equipo_matii/costos_permisos_concesion.md`, `SUPUESTOS.md`, los YAML de los nudos y el artículo de La Tercera (leído de nuevo).

## Confirmadas
| Medida | Cifra | Fuente | Estado |
|---|---|---|---|
| semaforo_adaptativo | 10–40 UF por controlador | La Tercera (6 may 2021): "Auter ofrece ... 10 UF por controlador y las empresas de la competencia ... unas 40 UF por el mismo servicio" | OK. Es una cifra de 2021 citada por una empresa del rubro; conviene decirlo en la ficha. |
| semaforo_adaptativo | escenario `peso_aledana: 2.5`, `verde_min_s: 35` | C2 (`docs/RECOMENDACION_COMUN.md`) | OK |
| bahia_escolar | 562 UF por bahía 60 × 2,5 m | M6, total 115 + 340 + 107 | OK |
| escalonamiento_escolar | `fraccion: 0.30`, `desplazamiento_min: 30`, 0 UF | C2 | OK |
| ensanche_salida | 1.173 UF (rango 47–1.484) | M6: demarcación 47, platabanda 1.173, acera 1.484 | OK. M6 también da 3.166 UF para la 2ª pista en los 300 m tal como la modela el CTM; si el escenario usa `cap_mult: 2.0` en todo el enlace, el máximo coherente con lo simulado es 3.166. |
| ramp_metering | `capex_uf: null` | Sin fuente chilena: CLP 60–120 MM es estimación del equipo | OK (null bien puesto) |
| ramp_metering | `r_min 300`, `r_max 1800`, `override_ocup 0.85` | `configs/kennedy_manquehue.yaml` (R_on) | OK (parámetros del modelo, no cifras de costo) |
| incentivo_tarifario | `fraccion_traslado 0.06`, `descuento_hombro 0.30`, `recargo_punta 0.10` | `SUPUESTOS.md` línea 19 | Son [SUPUESTO] sin elasticidad medida: agregar `supuesto: true` o un comentario |

## Correcciones
1. **`semaforo_adaptativo.plazo_meses` {1, 3}:** la tabla de costos dice "1 a 3 meses", pero La Tercera solo dice "plazos de varios meses", y la Guía MTT da 1–2 meses de evaluación más 2–6 de estudio y 2–6 de revisión UOCT para cambios con estudio. Sugerencia: `{min: 1, max: 6, fuente: guia_mtt}`. Si el cambio pasa por estudio de justificación, el plazo es mayor.
2. **`ramp_metering.plazo_meses` {6, 12, fuente: costos_permisos}:** en esa fila la fuente es "Sin fuente chilena encontrada"; el plazo es estimación del equipo. Corregir a `plazo_meses: null` (con el rango en comentario como SUPUESTO).
3. **`incentivo_tarifario.capex_uf` {valor: 0, fuente: costos_permisos}:** el estudio no dice que cueste 0; dice que es un cambio tarifario por decreto, con compensación (VPN = 0). Hay costos de sistema de cobro y de compensación no cuantificados. Corregir a `capex_uf: null`.
4. **`bahia_escolar.permisos` SERVIU:** el estudio lo marca como [Supuesto] y "sin fuente abierta"; el catálogo lo anota (SUPUESTO) pero le asigna `fuente: costos_permisos`. Está bien si la ficha conserva la marca SUPUESTO.
5. **Condición `autopista_concesionada: true`:** `red_osm` devuelve el nombre de la concesión o null. `autoconfig` debe evaluar "no null", no `== true`. Además la tabla de nombres solo reconoce Costanera Norte/Kennedy, Vespucio Norte/Sur/Oriente, Autopista Central y Nororiente.
6. **Condición `ramal_autopista`:** `red_osm` solo trae `motorway_link` cuando el ramal es uno de los brazos elegidos. En nudos a desnivel (Kennedy) `tipo_nudo` es `no_soportado` y no hay nudo central. Propuesta: evaluar `ramal_autopista` como "algún enlace con clase motorway o motorway_link".

## Lo que sigue n/d
OPEX de todas las medidas, plazo de la bahía y del ensanche, CAPEX del metering y costo del convenio con colegios. No se encontraron fuentes nuevas.
