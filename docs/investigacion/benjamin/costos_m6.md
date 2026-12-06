# M6: costos de la salida a 2 pistas y de la bahía escolar (Benjamín)

Fecha: dom 6 dic 2026. Estimación de orden de magnitud, sin diseño ni catastro de servicios.

## Fuente de precios
Los precios unitarios salen del listado del SERVIU Región de Valparaíso: [Res. Ex. N° 3803 del 17-04-2025](https://serviuvalparaiso.minvu.gob.cl/wp-content/uploads/2025/04/RES.-EX.-N%C2%B0-3803-DE-FECHA-17-04-2025-LISTADO-OBRAS-NUEVAS.pdf), "Listado de precios unitarios referenciales año 2025, obras nuevas".
- Se usa la columna con factor 1,666, que incluye gastos generales (26 %), utilidad (14 %) e IVA.
- UF al 28-02-2025: $38.647,94.
- **[SUPUESTO]** No encontramos un listado abierto equivalente del SERVIU Metropolitano. Usamos el de Valparaíso como proxy de Santiago.

| Código | Partida | Unidad | UF con factor |
|---|---|---|---|
| 1.11 | Extracción de solera y transporte a botadero | ml | 0,2057 |
| 2.1 | Excavación y transporte a botadero | m3 | 0,6097 |
| 5.5 | Base granular CBR 100 %, e = 0,20 m | m2 | 0,4832 |
| 8.11 | Calzada HCV, e = 0,18 m | m2 | 1,3040 |
| 8.13 | Calzada HCV, e = 0,22 m | m2 | 1,6991 |
| 10.1 | Solera recta tipo A | ml | 0,8567 |
| 1.1 | Demolición de aceras y retiro de excedentes | m2 | 0,2468 |
| 9.4 | Acera HC, e = 0,10 m | m2 | 0,9475 |
| 17.1 | Demarcación de pavimentos (termoplástica) | m2 | 1,1572 |
| 17.8 | Señalética vertical | un | 6,3593 |

## Salida Kennedy→Manquehue a 2 pistas (`ensanche_salida`)
**Supuestos de cantidades [SUPUESTO]:**
- 2ª pista de 3,5 m en los últimos 100 m, más una transición de 30 m: 400 m2.
- Calzada de hormigón de 0,22 m sobre base de 0,20 m; se excava 0,47 m.
- Solera nueva en 130 ml.
- 30 m2 de demarcación (líneas y flechas) y 2 señales.

| Variante | CAPEX UF | CAPEX MM$ |
|---|---|---|
| Solo demarcación, si la calzada lateral ya tiene el ancho | 47 | 1,8 |
| **Ensanche sobre la platabanda (base)** | **1.173** | **45** |
| Ensanche corriendo la acera 2 m en 130 m | 1.484 | 57 |
| 2ª pista en los 300 m de `R_off`, como la modela el CTM | 3.166 | 122 |

**Qué no incluye:**
- Traslado de postes, sumideros, árboles o servicios.
- Expropiación.
- Ingeniería, inspección y permisos.
- Reprogramación del semáforo; esa ya está en `semaforo_adaptativo` (10 a 40 UF por controlador, `costos_permisos_concesion.md`).

Todo eso queda como n/d. Si la salida está en la faja de Costanera Norte, la obra pasa por la DGC y su plazo es el de un convenio (1 a 3 años, ver `costos_permisos_concesion.md`).

**OPEX:** n/d. La mantención de la demarcación no tiene fuente abierta.

## Bahía de detención escolar en Manquehue (`bahia_escolar`)
**Supuestos de cantidades [SUPUESTO]:**
- Bahía de 60 m × 2,5 m (unos 10 autos detenidos), con transiciones de 15 m a cada lado: 190 m2 tomados de la acera o la platabanda.
- Calzada de hormigón de 0,18 m sobre base de 0,20 m.
- 90 ml de solera.
- 15 m2 de demarcación y 2 señales ("detención escolar 07:15–08:15").

| Ítem | CAPEX UF |
|---|---|
| Demolición de acera, extracción de solera y excavación | 115 |
| Base y calzada HCV | 340 |
| Solera, demarcación y señales | 107 |
| **Total** | **562 (≈ 22 MM$)** |

**Qué no incluye:** traslado de servicios, árboles y reposición de acera si no hay platabanda (n/d).

**OPEX:** n/d. El protocolo de bajada rápida necesita inspectores de los colegios en la punta. No tenemos el costo hora ni sabemos si lo cubren los colegios.

## Lectura
- La salida a 2 pistas cuesta en torno a 1.200 UF si hay platabanda, y unas 50 UF si basta con demarcar. Es más de 1.000 veces menos que una obra de nudo como Lo Ruiz (UF 10 millones).
- La bahía escolar cuesta en torno a 560 UF.
- Ambas son obras menores de SERVIU y la Dirección de Obras de Las Condes, salvo que la salida esté en la faja concesionada.
- Antes de comprometer la variante de demarcación hay que medir en terreno el ancho de la calzada lateral de Kennedy en la salida.

En `configs/kennedy_manquehue.yaml` se cargan los valores base: `ensanche_salida.capex_uf: 1173` y `bahia_escolar.capex_uf: 562`. Los OPEX quedan como n/d (null).
