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

## Pendiente (toca JSX; hacer después de que mergee el hilo de menús)
| # | Prioridad | Hallazgo | Propuesta |
|---|---|---|---|
| 9 | Crítica | Filas de tablas (`tr onClick`) y medidas (`li onClick`) no son alcanzables con teclado | `<button>` dentro de la celda, o `tabIndex=0` + `onKeyDown` Enter |
| 10 | Alta | Estado solo por color en el mapa (rojo/verde congestión, "traslada") | Ya hay texto en tarjetas y leyenda; en el mapa sumar patrón o borde punteado al tramo que traslada |
| 11 | Alta | Móvil 390 px: la línea de tiempo queda sobre el mapa, las etiquetas del mapa se cortan y los controles de MapLibre quedan bajo el panel | Panel como hoja inferior colapsable (encaja con los menús colapsables del otro hilo) |
| 12 | Media | Botones de modo usan `role="tablist"` sin `role="tab"`/`aria-selected` | `aria-pressed` en cada botón, o completar el patrón de pestañas |
| 13 | Media | Botón reproducir usa glifos `▶`/`❚❚` | SVG con `aria-hidden` (ya tiene `aria-label`) |
| 14 | Baja | El select de nudo corta el nombre ("…punta AM, Kennedy") | Nombre corto en la opción y detalle debajo |
| 15 | Baja | La línea de tiempo muestra 10:30 con ventana 06:30–09:30 | Rotular el tramo de vaciado o recortar a 09:30 |

Sugerencias de la skill que no se aplican: paleta teal/naranja y tipografía Fira (romperían la marca definida en `DISENO.md`); el resto del diagnóstico (dashboard denso, evitar color solo, foco visible, movimiento reducido) coincide.
