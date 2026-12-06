# Hallazgos: evidencia observada de congestión

Datos: perfiles históricos típicos por día de la semana (GPS de vehículos reales) de **Mapbox** (`duration_typical`, fuente principal) y **TomTom** (`historicTrafficTravelTimeInSeconds`, segunda fuente). Semana escolar **lun 5 – dom 11 oct 2026**, franjas de 15 min. **No es simulación.** Método en `README.md`; cifras en `data/<caso>_metrics.json`.

Definiciones: **TTI** = tiempo típico ÷ tiempo a flujo libre. "h/día hábil" = horas promedio lun–vie con TTI ≥ 1,5. Flujo libre = percentil 95 de la velocidad de la semana.

## Vespucio Norte × Ruta 5 (`case1`, referencia)

| Movimiento | Flujo libre | Peor franja | TTI | h/día hábil TTI≥1,5 | Corr. Mapbox–TomTom |
|---|---|---|---|---|---|
| Ruta 5 Norte → Vespucio Norte (oriente) | 2,1 min | 6,5 min (vie 08:00) | 3,05 | 12,8 | 0,92 |
| Ruta 5 Norte → Autopista Central (sur) | 1,5 min | 5,5 min (vie 17:45) | 3,65 | 12,5 | 0,92 |
| Vespucio Norte (poniente) → Ruta 5 Norte | 2,2 min | 6,2 min (mar 08:00) | 2,83 | 12,2 | 0,87 |
| Autopista Central (sur) → Vespucio Norte (oriente) | 1,6 min | 3,6 min (lun 17:30) | 2,24 | 11,4 | 0,93 |

- Tramos críticos: ramal hacia La Serena de 51 a **11 km/h**; Ruta 5 Norte de 94 a **21 km/h**; cada uno >10 h por día hábil bajo 40 % de su velocidad libre. Domingo: 0 h.
- Concordancia entre fuentes: correlación mediana por tramo **0,89**.
- Geometría (OSM, **por confirmar con imagen satelital**): 3 de 12 movimientos no tienen ramal directo y pasan por la caletera Av. Américo Vespucio (Central→Vespucio poniente, Ruta 5 Norte→Vespucio poniente, Vespucio oriente→Central).

## Kennedy × Manquehue (`case2`, caso principal)

| Movimiento | Flujo libre | Peor franja | TTI | h/día hábil TTI≥1,5 |
|---|---|---|---|---|
| Manquehue Norte → Manquehue Sur | 2,9 min | 6,3 min (mié 08:30) | 2,18 | 10,5 |
| Kennedy expresa (desde oriente) → Manquehue Sur | 2,6 min | 5,1 min (jue 18:00) | 1,98 | 9,9 |
| Manquehue Sur → Kennedy expresa (al poniente) | 2,9 min | 5,4 min (vie 18:15) | 1,87 | 5,8 |
| Kennedy lateral, de oriente a poniente | 2,4 min | 4,1 min (mar 08:15) | 1,68 | 3,2 |
| Kennedy expresa, de oriente a poniente | 1,2 min | 2,0 min (lun 08:30) | 1,75 | 1,2 |

- Tramos críticos en punta AM: Av. Manquehue y Manquehue Norte bajan de 51–59 a **14–17 km/h** a las 08:30.
- Concordancia entre fuentes: **sólo parcial** (mediana por tramo 0,54; buena en Kennedy lateral 0,87 y Manquehue al norte 0,93, baja en algunos ramales). En este caso se usa Mapbox como referencia.

## Implicancias para el gemelo (insumo para O3/O4, a validar en el QC)

- **Respalda** el supuesto de punta escolar: la peor congestión AM está en **Manquehue hacia el sur** (08:15–08:30), no en Kennedy.
- **Observado**: Kennedy expresa al poniente llega sólo a TTI 1,75 (≈1 h/día). El CTM la carga con 4.800 veh/h; la demanda `O_K` podría estar sobrestimada. `[Supuesto]` hasta comparar velocidades por celda.
- **Observado**: la punta PM (~18:00) es igual o peor que la AM en los movimientos hacia Manquehue Sur; el CTM sólo modela 06:30–09:30.
- **Observado (G1)**: OSM muestra expresa + calzadas laterales + Rotonda Manquehue Norte; el CTM usa un diamante de dos semáforos.

## Respaldo oficial (texto verificado en el documento original)

- PRC Quilicura, Estudio de Capacidad Vial (mayo 2020, pp. 23–25): «los ejes Américo Vespucio y Autopista Central son los que tienen mayores saturaciones»; Vespucio >15.000 veq/h, Autopista Central ~10.000 veq/h (modelo ESTRAUS). http://prcquilicura.cl/wp-content/uploads/2021/03/ARCHIVO3_PRC_QUILICURA_EST_CAP_VIAL.pdf
- DGC MOP, Túnel Lo Ruiz: obra de UF 10 millones que «permitirá liberar tránsito al Nudo Quilicura». https://concesiones.mop.gob.cl/direccion-general-de-concesiones-y-viaschile-firman-acuerdo-para-desarrollar-el-proyecto-modificacion-nudo-quilicura-tunel-lo-ruiz/
- PIIMEP Las Condes (sept. 2025, p. 47), citando el Plan Maestro de Transporte Santiago 2025: «nuevos puentes caleteras para el mejoramiento del nudo Manquehue – Av. Kennedy». https://archivos.lascondes.cl/descargas/2025/landings/piimep/2025_09_10_PIIMEP_Resumen_Ejecutivo.pdf

## Limitaciones

- Velocidades y tiempos, **no conteos** de vehículos.
- Perfil típico: no captura incidentes de un día puntual; cada fecha del mismo día de la semana devuelve el mismo valor.
- Mapbox agrupa 2–3 movimientos por consulta: posibles desfases de hasta ~15 min en los movimientos posteriores de cada consulta.
- TomTom no cubre algunos ramales.
