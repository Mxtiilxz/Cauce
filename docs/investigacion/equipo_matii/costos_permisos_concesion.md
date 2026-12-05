# Costos, permisos e incentivos – Nudo Vespucio Norte

Dec 5, 2026 · @Matias Lopez

## Resumen

Las intervenciones de gestión (programación semafórica, control de accesos, información variable) cuestan cientos de millones de pesos y se tramitan en meses; las obras viales en el nudo cuestan millones de UF y tardan 4 a 6 años. La propuesta de la hackathon debería priorizar gestión operativa coordinada entre la concesión y la red municipal, porque es la única familia que cabe en el presupuesto y plazo de un piloto, y no necesita modificar el contrato de concesión.

- El caso real más cercano es el Nudo Quilicura (Vespucio Norte con Ruta 5 Norte): túnel Lo Ruiz, UF 10 millones, 50 meses de obra, compensado con 25 meses más de concesión a Autopista Central. Promete 25% menos flujo en el nudo.
- Vespucio Norte ya tiene un incentivo de precio por congestión: la tarifa de saturación (TS) se activa en tramos con velocidad media bajo 50 km/h.
- Cualquier obra nueva que el MOP ordene a la concesionaria tiene tope de 15% del presupuesto oficial y no puede exigirse en el último cuarto del plazo (Vespucio Norte vence cerca de 2033, por lo que ese límite ya aplica).

Supuestos marcados como **\[Supuesto\]**; todo lo demás tiene fuente al final.

## Costos estimados por intervención

Ordenadas de menor a mayor costo. Los montos con fuente son referencias chilenas recientes; los marcados \[Supuesto\] son órdenes de magnitud del equipo y deben presentarse como tales en la ficha.

| Intervención | Costo referencial | Plazo típico | Fuente |
| --- | --- | --- | --- |
| Reprogramación de semáforos (planes, ciclos, desfases) en la red local del nudo | 10 a 40 UF por controlador | 1 a 3 meses | [La Tercera](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/) |
| Optimización con recomendaciones de IA sobre semaforos existentes (tipo Green Light) | Sin compra de equipos; costo no publicado | Meses | [Google / MTT-UOCT](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/) |
| Reemplazo de controlador semafórico | \~CLP 5 millones por equipo | 2 a 6 meses | [La Tercera](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/) |
| Nueva intersección semaforizada | CLP 50 a 80 millones | 6 a 14 meses de tramitación más obra | [La Tercera](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/), [Guía MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf) |
| Mantención semafórica municipal (referencia de costo operativo) | CLP 9 a 52 millones al mes por comuna | Continuo | [La Tercera](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/) |
| Control de acceso en ramales (ramp metering): semáforo, detectores y señalética por ramal | \[Supuesto\] CLP 60 a 120 millones por ramal, análogo a una intersección semaforizada | 6 a 12 meses | Sin fuente chilena encontrada |
| Paneles de mensajería variable para desvíos y tiempos de viaje | \[Supuesto\] CLP 80 a 200 millones por panel | 6 a 12 meses | Sin fuente encontrada |
| Enlace tipo molino Vespucio Norte con Ruta 68 | US$ 91 millones | 2022 a 2025 | [CPI](https://cpichile.org/autoridades-inspeccionan-obras-de-vespucio-norte-llevan-50-de-avance-y-sera-una-de-las-mas-modernas-de-america-latina/) |
| Túneles Lo Ruiz, Nudo Quilicura (General Velásquez con Vespucio Norte) | UF 10 millones (\~US$ 450 millones) | 50 meses; operación estimada mediados de 2029 | [Diario Estrategia](https://www.diarioestrategia.cl/texto-diario/mostrar/4980823/mop-autopista-central-acuerdan-construccion-tuneles-unidireccionales-unir-general-velasquez-americo-vespucio-norte), [El Dínamo](https://www.eldinamo.cl/pais/2026/08/20/foto-inversion-de-us450-millones-y-casi-6-kilometros-de-obras-asi-avanza-el-tunel-lo-ruiz-al-norte-de-la-rm/) |

Referencia de beneficio para comparar en el gemelo digital: Lo Ruiz proyecta 25% menos flujo en el Nudo Quilicura y hasta 20 minutos de ahorro entre Vespucio Norte y Ruta 5 Sur; Green Light reporta hasta 30% menos detenciones en intersecciones (cifra global, no de Santiago).

## Permisos y actores

Una medida que solo toca semáforos de la red local se resuelve entre municipio y UOCT; una que toca la autopista (ramales, pistas, pórticos) entra al contrato de concesión y requiere al MOP.

| Actor | Qué autoriza o decide | Plazo referencial | Fuente |
| --- | --- | --- | --- |
| Dirección de Tránsito municipal (Huechuraba, Quilicura, Renca, Conchalí u otra según el nudo) | Recibe la solicitud, encarga el estudio de justificación, financia y mantiene semáforos de la red local | Evaluación inicial 1 a 2 meses; estudio 2 a 6 meses | [Guía MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf) |
| UOCT (MTT) | Última palabra técnica sobre nuevos semáforos; integra y opera la red centralizada; recibe recomendaciones de optimización | Revisión 2 a 6 meses | [Guía MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf), [Google](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/) |
| SEREMITT RM | Evalúa los Informes de Mitigación de Impacto Vial (IMIV, Ley 20.958) de proyectos que generan viajes. \[Supuesto\] Una medida operativa de la autoridad no requiere IMIV; sí lo requiere un proyecto inmobiliario o de equipamiento que se use como fuente de financiamiento | Según reglamento SEIM | [Reglamento IMIV](https://www.bcn.cl/leychile/navegar?idNorma=1131679) |
| MOP, Dirección General de Concesiones (inspector fiscal) | Cualquier cambio de obras o servicios dentro de la faja concesionada; modificaciones de contrato por decreto supremo firmado por MOP y Hacienda | \[Supuesto\] 1 a 3 años para un convenio | [DS 900, art. 19](https://iura.cl/dto-900-mop/19) |
| Consejo de Concesiones | Informe previo si se exime de licitar obras adicionales sobre 5% del presupuesto o 100.000 UF | Dentro del proceso anterior | [DS 900, art. 19](https://iura.cl/dto-900-mop/19) |
| SEA (SEIA) | La tipología e) del RSEIA incluye "autopistas y los caminos públicos que puedan afectar áreas protegidas". \[Supuesto\] Gestión de tránsito y ajustes de ramales no ingresan; un nuevo enlace o túnel probablemente sí (verificar con consulta de pertinencia) | DIA 6 a 12 meses; EIA más | [SEA](https://www.sea.gob.cl/node/354) |
| SERVIU Metropolitano | \[Supuesto\] Permisos de rotura y reposición de pavimentos en vías urbanas no concesionadas | 1 a 3 meses | Sin fuente abierta |

## Concesión Vespucio Norte: contrato e incentivos

El contrato ya cobra más cuando hay congestión, pero el concesionario gana por tránsito pagado, no por menos demora; cualquier mejora que le exija inversión debe compensarse para dejar su VPN igual a cero.

| Elemento | Dato | Fuente |
| --- | --- | --- |
| Concesionaria | Sociedad Concesionaria Vespucio Norte Express S.A. (Taurus Holding Chile 99,99%) | [MOP, díptico nov. 2025](https://concesiones.mop.gob.cl/uploads/sites/4/2026/01/Diptico_VNE_2025_11.pdf) |
| Tramo | Sistema Américo Vespucio Nor-Poniente, Av. El Salto a Ruta 78; 28,5 km; 17 pórticos | Mismo |
| Plazo | 30 años desde 23-04-2003 (término aprox. 2033; \[Supuesto\] sin ajustes por convenios) | Mismo |
| Inversión original | UF 21.794.860 | Mismo |
| Convenios | CC1 (2005), CC2 (2007), CAR1 a CAR4 (2016 a 2023) | Mismo |
| Tarifas 2025, ej. El Salto–Recoleta, cat. 1 | Base fuera de punta $136; base punta $272; saturación $392 | Mismo |
| Tráfico nov. 2025 | 26,2 millones de transacciones; 88% livianos; 270.527 UF de ingreso mensual | Mismo |

**Incentivos y reglas que la propuesta debe respetar**

- Tarifa de saturación: se activa en la media hora en que la velocidad media entre dos pórticos fue menor a 50 km/h en las mediciones del semestre anterior; vale unas tres veces la base. Es un incentivo de precio por congestión que ya existe y que el gemelo digital puede modelar como sensibilidad ([CPI, 2019](https://www.infraestructurapublica.cl/tarifas-de-saturacion/)).
- El reajuste real anual de 3,5% se eliminó desde 2025 y se compensa vía CAR-2, señal de que el MOP ya negocia tarifas con la concesionaria ([MOP](https://concesiones.mop.gob.cl/uploads/sites/4/2026/01/Diptico_VNE_2025_11.pdf)).
- El MOP puede modificar obras o servicios por interés público y debe compensar con subsidio, pagos de terceros, cambio de ingresos totales, plazo o tarifa ([DS 900, art. 19](https://iura.cl/dto-900-mop/19)).
- Tope de nuevas inversiones exigibles: 15% del presupuesto oficial; no exigibles tras tres cuartos del plazo sin acuerdo escrito del concesionario. Para Vespucio Norte ese umbral se cumplió hacia fines de 2025, así que hoy cualquier obra requiere su acuerdo voluntario.
- Precedente directo: Autopista Central construye Lo Ruiz (UF 10 millones) compensado con 25 meses más de concesión ([Diario Estrategia](https://www.diarioestrategia.cl/texto-diario/mostrar/4980823/mop-autopista-central-acuerdan-construccion-tuneles-unidireccionales-unir-general-velasquez-americo-vespucio-norte)).
- &#91;Supuesto\] Riesgo de desalineamiento: una medida que reduce flujo en la autopista (por ejemplo, ramp metering agresivo) baja ingresos de la concesionaria y requerirá compensación o un indicador de nivel de servicio en el contrato.

## Implicancias para la propuesta y la ficha

La propuesta más defendible es un paquete de gestión coordinada (semáforos de calles de salida y llegada más control de acceso a ramales), probado en el gemelo digital contra el escenario actual y contra la obra pesada como referencia.

1. Escenarios a correr: actual; gestión coordinada (bajo costo); obra mayor tipo Lo Ruiz (alto costo, como techo de beneficio).
2. Indicador de "no mover el taco": medir filas y demoras también en las calles municipales vecinas, no solo en la autopista. Es el argumento que necesita la UOCT para aprobar.
3. Costo por minuto ahorrado: dividir el costo de la tabla de costos por las horas de demora evitadas que entregue la simulación. Muestra por qué la gestión gana frente a la obra.
4. Modelo de financiamiento sugerido: piloto financiado por el municipio y la UOCT sobre la red local (sin tocar el contrato); fase 2 dentro de la faja concesionada mediante convenio MOP-concesionaria compensado con plazo o pago, siguiendo el precedente de Autopista Central.
5. Incentivo a proponer \[Supuesto, idea del equipo\]: que el convenio premie a la concesionaria por nivel de servicio (velocidad o demora) en vez de solo por tránsito, para que una menor congestión no le signifique pérdida.
6. Replicabilidad en Av. Presidente Kennedy con Av. Manquehue Norte: \[Supuesto, verificar\] ahí interviene Costanera Norte (otra concesionaria) y la Municipalidad de Las Condes, así que la tabla de permisos se reutiliza cambiando actores.

## Supuestos y fuentes

Supuestos abiertos que conviene validar antes de la ficha:

- Qué nudo exacto es el caso base. Este documento usa el Nudo Quilicura (Vespucio Norte con Ruta 5 Norte) como referencia; si es otro enlace, cambian municipio y precedentes.
- Costos de ramp metering y paneles variables: no se encontró fuente chilena; los rangos son estimación del equipo.
- Tarifas de Vespucio Norte: verificar en el díptico qué cuadro (enero o febrero a diciembre) corresponde al valor citado.
- Fecha de término de la concesión: calculada como 30 años desde 2003; los convenios CAR podrían haberla modificado.
- Ingreso al SEIA, IMIV y SERVIU: interpretación del equipo, no confirmada con la autoridad.

Fuentes consultadas:

- [MOP, díptico Vespucio Norte Express, nov. 2025](https://concesiones.mop.gob.cl/uploads/sites/4/2026/01/Diptico_VNE_2025_11.pdf)
- [DS 900 MOP, Ley de Concesiones, art. 19](https://iura.cl/dto-900-mop/19)
- [MTT, Guía ciudadana sobre gestión de tránsito, 2025](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf)
- [La Tercera, mercado de semáforos en Chile](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/)
- [Google, Proyecto Green Light en Santiago, ene. 2025](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/)
- [CPI, tarifas de saturación, 2019](https://www.infraestructurapublica.cl/tarifas-de-saturacion/)
- [CPI, enlace Vespucio Norte con Ruta 68, may. 2024](https://cpichile.org/autoridades-inspeccionan-obras-de-vespucio-norte-llevan-50-de-avance-y-sera-una-de-las-mas-modernas-de-america-latina/)
- [Diario Estrategia, túneles Lo Ruiz, sept. 2024](https://www.diarioestrategia.cl/texto-diario/mostrar/4980823/mop-autopista-central-acuerdan-construccion-tuneles-unidireccionales-unir-general-velasquez-americo-vespucio-norte)
- [El Dínamo, avance Lo Ruiz, ago. 2026](https://www.eldinamo.cl/pais/2026/08/20/foto-inversion-de-us450-millones-y-casi-6-kilometros-de-obras-asi-avanza-el-tunel-lo-ruiz-al-norte-de-la-rm/)
- [SEA, proyectos que ingresan al SEIA](https://www.sea.gob.cl/node/354)
- [BCN, Reglamento de mitigación de impactos (IMIV)](https://www.bcn.cl/leychile/navegar?idNorma=1131679)
