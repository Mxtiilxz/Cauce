# Auditoría UI/UX del visor (skill ui-ux-pro-max)

Fecha: 6 dic 2026. Base: `main` (de06d44), build local a 1440x900 y 390x844. Criterios: prioridades de la skill (accesibilidad, interacción, layout, tipografía/color, movimiento, mapas) y `docs/DISENO.md`.

## Aplicado en este PR (`visor/src/accesibilidad.css`, solo CSS)
| # | Prioridad | Hallazgo | Cambio |
|---|---|---|---|
| 1 | Crítica | Sin foco visible para teclado en botones, tarjetas, selector y línea de tiempo | Anillo lima con `:focus-visible` |
| 2 | Crítica | `--faint` (#5c6b7a) da 3,0:1 sobre `surface-2` y 2,7:1 sobre `surface-3`; se usa en notas, ejes y encabezados de tabla | `#7f8d9c` (4,8:1 / 4,3:1) |
| 3 | Alta | Rojo de UI `#eb4848` sobre `surface-3` da 3,8:1 (chips "traslada", deltas) | `#f06262` (4,6:1). El rojo del mapa no cambia |
| 4 | Alta | Botones de la barra superior de 27 px de alto; táctil exige 44 px | 32 px con mouse, 44 px con `pointer: coarse` |
| 5 | Media | Deshabilitado con opacidad 0,35 ("Δ vs actual" ilegible) | 0,55 |
| 6 | Media | Textos de 9,5 px (ticks, badge pequeño, etiquetas de tooltip, ejes) | Mínimo 10,5 px |
| 7 | Media | La leyenda tapa la atribución de MapLibre | Controles sobre la leyenda |
| 8 | Media | Sin `prefers-reduced-motion` | Transiciones en 0 con movimiento reducido (MapLibre ya omite `flyTo` no esenciales) |

## Segunda pasada (JSX, aplicada después del PR de menús)
| # | Prioridad | Hallazgo | Cambio |
|---|---|---|---|
| 9 | Crítica | Filas de tablas, medidas y resumen del panel plegado no eran alcanzables con teclado | `teclado.js`: `tabIndex`, `role=button`, Enter/Espacio |
| 10 | Alta | Tramo que traslada marcado solo con rojo, y tapado por las calles | Trazo punteado encima de la calle (PathStyleExtension) y leyenda a juego |
| 11 | Alta | Móvil: el panel plegado quedaba fuera de la vista; controles del mapa bajo el panel | Panel plegado anclado abajo; controles arriba a la derecha |
| 12 | Media | `role="tablist"` sin pestañas | `role="group"` + `aria-pressed` en modos, ventana, escenarios, micro y 3D auto |
| 13 | Media | Glifos `▶`/`❚❚` en reproducir | SVG con `aria-hidden` |
| 14 | Baja | Nombre del nudo cortado en el selector | Nombre corto; el completo queda en `title` |
| 15 | Baja | Línea de tiempo hasta 10:30 sin explicar | Tramo posterior al cierre marcado como "vaciado" |

Sugerencias de la skill que no se aplican: paleta teal/naranja y tipografía Fira (romperían la marca definida en `DISENO.md`); el resto del diagnóstico (dashboard denso, evitar color solo, foco visible, movimiento reducido) coincide.
