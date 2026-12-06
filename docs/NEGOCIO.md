# CeroTaco: modelo de negocio

Borrador para el pitch del 6 dic 2026 y para decidir si seguimos después de la hackathon. `[SUPUESTO]` = criterio del equipo sin fuente; n/d = falta el dato. Valores de referencia: UF $41.481,24 (6-12-2026, [uf-hoy](https://www.uf-hoy.com/valor-uf-diciembre-2026.html)); UTM dic 2026 $72.802 ([calcular.cl](https://www.calcular.cl/valor-utm-2026)). Precios de proveedores en USD, sin IVA.

## 1. En una frase

CeroTaco vende **certeza antes de gastar**: un gemelo digital que, con la misma demanda, compara la situación actual contra medidas de gestión u obra en un nudo y **certifica que la fila no se traslada a las calles vecinas**, con costo, permiso y beneficio social de cada medida. Una bahía escolar cuesta 562 UF y una obra de nudo como Lo Ruiz cuesta UF 10 millones; nuestro estudio cuesta una fracción de lo primero y evita equivocarse en lo segundo.

Versión pitch (20 s): *"Hoy un municipio decide un semáforo o una pista nueva sin saber si el taco se va a la calle de al lado. CeroTaco lo prueba antes en un gemelo digital, en minutos para cualquier cruce de Santiago y calibrado con datos reales en una semana. En Kennedy × Manquehue la propuesta ahorra 21,5 MM CLP al año en tiempo de viaje y se paga en 13 meses."*

## 2. Lógica de negocio

**Problema del cliente.** Quien decide una medida vial (Dirección de Tránsito, UOCT, MOP, concesionaria, inmobiliaria que mitiga) hoy:
1. Encarga estudios de tránsito caros y lentos (meses), por nudo, que no se reutilizan.
2. No tiene cómo mostrar al vecino o al concejo que la medida no empuja el taco a otra calle, que es justo la crítica que bloquea las aprobaciones.
3. No compara medidas baratas de gestión (reprogramar, max-pressure, escalonar entradas) contra obras caras con la misma vara.

**Qué hacemos distinto.**
- *Prueba de no traslado* como entregable estándar: falla si una calle vecina gana > 5 % (o 5 veh-h) de demora o > 50 m de fila (`docs/FICHA.md`).
- *Explorar*: cualquier cruce del Gran Santiago en ~1–2 min (red OSM, demanda por clase de vía o velocidades Mapbox, actual vs reprogramación vs adaptativo, ficha). Es el gancho comercial: muestra valor sin vender nada.
- *Costos y permisos con fuente* (`configs/catalogo_medidas.yaml`): la ficha ya dice quién aprueba y cuánto cuesta.
- *Beneficio social en pesos* (VST MDSF 2025, 3.126 CLP/h-pasajero): el lenguaje que usa el Sistema Nacional de Inversiones para aprobar proyectos.

**Cadena de valor.** Explorar gratis (detecta el nudo) → estudio calibrado de un nudo (vende) → suscripción para monitorear y reevaluar varios nudos (retiene) → datos y casos acumulados mejoran el catálogo de medidas y la calibración por defecto (foso).

**Por qué ahora.** Green Light (Google) ya opera con UOCT en Santiago y validó que la autoridad acepta recomendaciones algorítmicas sobre semáforos existentes ([Google](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/)). Green Light no evalúa obra, no entrega prueba de no traslado ni costo/permiso por medida: ese es nuestro espacio.

## 3. Clientes potenciales

Ordenados por prioridad de venta `[SUPUESTO]`.

| # | Cliente | Dolor concreto | Qué compra | Quién firma / cómo compra | Ciclo de venta | Prioridad |
|---|---|---|---|---|---|---|
| 1 | **Municipios** (Dir. de Tránsito; Las Condes, Vitacura, Providencia, Ñuñoa, Santiago) | Reclamos de vecinos y colegios; deben justificar estudios de semáforos ante UOCT (2–6 meses, Guía MTT) | Estudio de nudo calibrado + suscripción | Director de Tránsito / SECPLA; Compra Ágil (≤ 100 UTM ≈ 175 UF, [ChileCompra](https://www.chilecompra.gob.cl/ley-compra-agil/)) o licitación | 1–3 meses vía Compra Ágil; 6–12 meses vía licitación | **Alta**: primer cliente, ticket chico, decide rápido |
| 2 | **Consultoras de tránsito e inmobiliarias (IMIV / ex-EISTU, Ley 20.958)** | Los IMIV deben mostrar mitigación; la SEREMITT observa traslados de flujo | Corrida por proyecto (escenario con/sin proyecto + prueba de no traslado) | Consultora que hace el IMIV (B2B), la inmobiliaria paga | Semanas | **Alta**: volumen y pago privado, sin licitar |
| 3 | **UOCT / MTT / SEREMITT** | Aprobar o priorizar intervenciones en ~2.000+ cruces con poco personal `[SUPUESTO]` | Licencia institucional / convenio marco | Licitación pública o convenio | 12–24 meses | Media: gran ticket, ciclo largo. Entrar con piloto vía municipio |
| 4 | **Concesionarias** (Costanera Norte, Vespucio Norte, Autopista Central) y **MOP-DGC** | Convenios compensados (DS 900 art. 19) necesitan cuantificar beneficio; tarifa de saturación; riesgo reputacional del taco en salidas | Estudio de enlace/salida, escenarios tarifarios, evidencia para convenios | Gerencia de operaciones; contrato privado | 6–12 meses | Media: pagan bien, pero hoy la AM de Kennedy no toca la faja |
| 5 | **Colegios y malls** | Entrada/salida genera taco y reclamos; mall necesita su IMIV | Estudio de escalonamiento o de accesos | Sostenedor / gerencia de operaciones | 1–3 meses | Baja como pagador directo: mejor como **cofinanciador** del estudio municipal |
| 6 | Gobiernos regionales y otras ciudades (Concepción, Valparaíso, Antofagasta) | Igual que 1, menos capacidad técnica | Estudio + suscripción | GORE / municipio, FNDR | 6–18 meses | Expansión año 2 |

Usuario ≠ pagador: el ingeniero de tránsito usa la herramienta; el alcalde o el concejo valora el mensaje "no trasladamos el taco". El pitch debe hablarle a ambos.

## 4. Tipo de negocio

- **GovTech B2G + B2B**, modelo **"gemelo digital como servicio"**: software con servicio de ingeniería encima.
- Ingresos: (a) estudios por nudo (proyecto), (b) suscripción anual por municipio o cliente, (c) corridas por proyecto para consultoras IMIV.
- Activo diferencial: motor propio (CTM + SUMO), prueba de no traslado, catálogo de costos/permisos con fuente y, con el tiempo, una base de nudos calibrados de Santiago.
- No vendemos hardware (semáforos, cámaras, detectores) ni ejecutamos obra: somos neutrales frente a proveedores, lo que ayuda a vender al sector público.

## 5. Tipo de servicio: recomendación

| Opción | A favor | En contra | Veredicto |
|---|---|---|---|
| **SaaS web** (lo que ya existe en Vercel) | Sin instalación, actualizaciones centrales, Explorar como demo permanente, datos y catálogo compartidos, ingreso recurrente | Requiere cuidar licencias de datos y disponibilidad; municipio no siempre compra suscripciones | **Recomendado como producto** |
| Consultoría pura | Vende hoy, sin producto maduro; el cliente público la entiende | No escala: cada nudo son horas de ingeniero; compite con consultoras establecidas | Solo como puerta de entrada |
| Ejecutable / instalable | Funciona sin internet, datos en el PC del cliente | Municipios sin TI para instalar SUMO/Python; versiones desalineadas; perdemos el aprendizaje entre clientes | **Descartar** (salvo exigencia de una concesionaria) |

**Recomendación: SaaS web, vendido el primer año como "estudio de nudo + licencia"** (software-enabled service). El cliente público compra un entregable (estudio, ficha, reporte) que entiende y puede adquirir por Compra Ágil; nosotros lo producimos en la plataforma y le dejamos acceso al visor. Desde el segundo estudio con el mismo cliente, se convierte en suscripción.

## 6. Costos para nosotros

### 6.1 Infraestructura y datos (variables y casi variables)

| Ítem | Precio público hoy | Uso estimado | Costo mensual estimado |
|---|---|---|---|
| Hosting Vercel Pro (obligatorio para uso comercial `[SUPUESTO: Hobby es para uso personal, verificar términos]`) | USD 20/mes con 1 asiento y USD 20 de crédito; asiento extra USD 20 ([Vercel](https://vercel.com/docs/plans/pro-plan)) | 3 asientos | **USD 60** |
| Cómputo de Explorar (funciones Vercel) | Por CPU activa y memoria; cubierto por el crédito de USD 20 a bajo volumen | ~1–2 min por círculo | ~0 hasta cientos de corridas/mes `[SUPUESTO]` |
| Mapbox Directions (velocidades históricas) | 100.000 solicitudes/mes gratis; luego USD 2,00 por 1.000 ([Mapbox](https://www.mapbox.com/pricing/)) | Una semana de un nudo a 15 min = 672 franjas × 13 tramos = **8.736 solicitudes** | Gratis hasta ~11 nudos/mes; luego **~USD 17,5 por nudo** |
| TomTom Routing (segunda fuente) | 20.000 solicitudes/mes gratis; tramos por volumen ([TomTom](https://docs.tomtom.com/pricing)) | 672 por nudo-semana | Gratis hasta ~29 nudos/mes |
| TomTom Traffic Stats / O-D Analysis | Solo "contactar ventas" | Para calibración seria a escala | n/d (cotizar) |
| IA para redactar la ficha (Gemini Flash-Lite, pago) | USD 0,25 / 1M tokens entrada y USD 1,50 / 1M salida ([Google](https://ai.google.dev/gemini-api/docs/pricing)) | ~3k entrada + 1k salida por ficha | **~USD 0,002 por ficha** |
| Mapa base (CARTO/MapLibre) | n/d (plan gratuito con clave hoy) | Visor | n/d |
| Dominio | ~USD 15/año `[SUPUESTO]` | 1 | ~USD 1 |
| **Total infra + datos** | | 10 nudos/mes | **≈ USD 60–100/mes (≈ 1,5–2,5 UF)** `[SUPUESTO tipo de cambio ~950 CLP/USD]` |

Conclusión: **la infraestructura es casi gratis**; el costo real son las personas.

Riesgos de datos (importante para el pitch y para escalar):
- Hoy Mapbox responde 401 en producción (`docs/FICHA.md`): Explorar cae a demanda por clase de vía. Hay que rotar el token y poner alerta.
- Los términos de Mapbox y TomTom limitan guardar o revender resultados de rutas `[SUPUESTO, verificar términos]`. Para uso comercial habría que cotizar licencias de datos históricos (TomTom Traffic Stats, Mapbox Movement), o depender de conteos propios/UOCT.
- La capa gratuita de Gemini usa los datos para mejorar productos de Google ([Google](https://ai.google.dev/gemini-api/docs/pricing)): con clientes, usar capa pagada (costo marginal ~0).

### 6.2 Personas (costo fijo dominante)

| Ítem | Supuesto | Costo mensual |
|---|---|---|
| 3 ingenieros (modelo/calibración, plataforma, datos/ventas) | 1,5 MM CLP bruto c/u, junior `[SUPUESTO; referencia: ingeniería informática promedio ~1,55 MM, [Redimin](https://www.redimin.cl/ingenieria-en-informatica-sueldo-promedio-de-1-550-000-y-la-especializacion-que-empuja-su-demanda-en-2026/amp/)]` | 4,5 MM CLP ≈ **108 UF** |
| Contabilidad, SpA, firma electrónica, inscripción en ChileProveedores | `[SUPUESTO]` | ~3–5 UF |
| Conteo en terreno (video de punta + conteo, por nudo) | 1 persona, 1 día + procesamiento `[SUPUESTO]` | ~5–10 UF por nudo |
| **Costo fijo total** | | **≈ 115 UF/mes (≈ 4,8 MM CLP)** |

Horas por estudio calibrado `[SUPUESTO]`: 40–60 h (configurar nudo, datos, conteo, calibración, escenarios, revisión de la ficha, reunión). Con 3 personas a tiempo completo (~480 h/mes) la capacidad teórica es ~8–10 estudios/mes, pero en la práctica ventas y desarrollo se comen la mitad: **~4 estudios/mes**.

## 7. Precio para clientes y justificación

### 7.1 Planes

| Plan | Para quién | Incluye | Precio propuesto | Justificación |
|---|---|---|---|---|
| **Explorar** | Cualquiera (municipios, vecinos, prensa) | Círculo en cualquier cruce, escenario exploratorio, ficha con datos faltantes | **Gratis** (límite de corridas/día) | Es marketing: genera el lead y muestra la prueba de no traslado. Costo marginal ~USD 0,01 |
| **Estudio de nudo** | Municipio, colegio + municipio | 1 nudo calibrado (velocidades Mapbox/TomTom + conteo propio), actual vs 3–4 medidas con la misma demanda, Monte Carlo, prueba de no traslado, costo/permiso/beneficio social, visor 12 meses | **150–170 UF** (bajo 100 UTM ≈ 175 UF) | Cabe en **Compra Ágil**: el municipio compra en semanas sin licitar. Equivale a 15–30 % del beneficio social de **un** año en Kennedy (21,5–47,6 MM CLP/año ≈ 520–1.150 UF, `resultados/kennedy_manquehue/ahorro.md`) y a menos de un tercio de la bahía escolar (562 UF) que ayuda a decidir |
| **Suscripción municipal** | Municipio con varios nudos críticos | Explorar ilimitado privado, 4 nudos calibrados/año, reevaluación semestral, soporte para presentar a UOCT/concejo | **45–60 UF/mes (540–720 UF/año)** | Más barato que 4 estudios sueltos (600–680 UF). Por sobre 100 UTM: exige licitación o trato directo justificado; no fraccionar compras para caer bajo el umbral |
| **Corrida IMIV** | Consultoras de tránsito / inmobiliarias / malls | Escenario con y sin proyecto, prueba de no traslado lista para el expediente | **60–100 UF por proyecto** | El IMIV ya es un costo obligado del proyecto; reducir observaciones de la SEREMITT ahorra meses de permiso. Precio de un IMIV completo: n/d (preguntar a consultoras) |
| **Enterprise** | Concesionarias, MOP-DGC, UOCT | Varios enlaces, escenarios tarifarios (tarifa de saturación), acople con datos de pórticos, SLA | **1.000–2.500 UF/año** `[SUPUESTO]` | Una obra de enlace vale millones de UF (Lo Ruiz: UF 10 MM); un convenio DS 900 necesita cuantificar beneficio. Ticket pequeño frente a la decisión |

### 7.2 Margen por estudio (unit economics) `[SUPUESTO]`

| | UF |
|---|---|
| Precio | 160 |
| Datos + cómputo + IA | ~0–1 |
| Conteo en terreno | 5–10 |
| Horas de ingeniero (50 h a ~0,9 UF/h de costo cargado) | ~45 |
| **Margen de contribución** | **≈ 105–110 (≈ 67 %)** |

**Punto de equilibrio:** costo fijo ~115 UF/mes ÷ contribución ~160 UF por estudio (si las horas se cuentan como fijo) ≈ **0,7 estudios/mes ≈ 9 estudios/año**, o **2 suscripciones municipales + 1 estudio cada dos meses**. Con 3 municipios suscritos y 1 consultora IMIV recurrente el equipo es sostenible.

### 7.3 Argumento de precio para el cliente público

- Beneficio social Kennedy × Manquehue: 20 veh-h/día, 21,5 MM CLP/año; con escalonamiento 44 veh-h/día, 47,6 MM CLP/año (VST MDSF 2025 × 1,4 pas/auto × 245 días, `ahorro.md`).
- Las medidas recomendadas cuestan 582–642 UF y se recuperan en 13–14 meses (6 con escalonamiento).
- Agregar un estudio de 160 UF sube la recuperación en ~3 meses, y en cambio evita invertir en una medida que no sirve: en Kennedy, la salida a 2 pistas (1.173 UF) **no cambia la demora** en la punta PM, y "solo semáforos" **traslada** el taco. Ese hallazgo solo vale ~1.200 UF ahorrados.

## 8. Métricas de negocio que hoy no estamos considerando

Hoy medimos bien el **impacto vial** (veh-h, filas, traslado, CO2, recuperación). Faltan las del **negocio**:

1. **Horas de ingeniero por nudo calibrado** (y cómo baja con autoconfig). Es nuestro costo real y el límite de escala.
2. **Costo de adquisición (CAC) y ciclo de venta B2G**: reuniones, viajes y meses hasta la orden de compra. En sector público suele ser lo que mata a las startups.
3. **Conversión del embudo**: círculos Explorar → contactos → reuniones → estudios → suscripciones.
4. **Valor de vida del cliente (LTV) y renovación anual**: ¿el municipio renueva tras el cambio de alcalde o de director de tránsito?
5. **Margen bruto por plan** y **tasa de utilización** del equipo (horas facturables / horas disponibles).
6. **Precisión del modelo como SLA**: error de calibración (GEH < 5 en conteos, error de velocidad por tramo). Sin esto no se puede vender "calibrado".
7. **Tasa de implementación**: % de recomendaciones que el cliente ejecuta, y **beneficio verificado ex-post** (velocidades antes/después). Es la mejor prueba comercial y hoy no existe.
8. **Costo de datos por nudo y dependencia de proveedor**: qué pasa si Mapbox/TomTom cambian precios o licencias (ya vimos el 401).
9. **Disponibilidad y tiempo de respuesta** de Explorar (uptime, minutos por corrida).
10. **Concentración de ingresos**: % del ingreso en el cliente más grande; con pocos municipios es alto.
11. **Estacionalidad presupuestaria**: los municipios formulan presupuesto en el segundo semestre y gastan con fuerza a fin de año; las ventas no serán parejas.
12. **Burn y runway**: meses que el equipo sobrevive sin ventas, y cuánto capital (CORFO Semilla, Startup Chile, premio de la hackathon) hace falta para llegar a 9 estudios/año.
13. **Riesgo legal**: responsabilidad si una recomendación falla; seguro y cláusulas de "resultado exploratorio, no calibrado".
14. **Tamaño de mercado**: n.º de cruces semaforizados críticos por comuna y n.º de IMIV/año en la RM (n/d: pedir a SEREMITT/UOCT por Transparencia).

## 9. Preguntas para el equipo

1. ¿Queremos seguir después de la hackathon como empresa, o el modelo es solo para el pitch? Cambia cuánto detalle de costos fijos mostrar.
2. ¿Tenemos un primer cliente realista? ¿Algún contacto en la Dirección de Tránsito de Las Condes o en un colegio del sector?
3. ¿El código será abierto (el repo es público) o cerrado? Si es abierto, el negocio es el servicio y los datos calibrados, no el software.
4. ¿Podemos hacer conteos en terreno (video de 15 min por acceso) o dependemos solo de Mapbox/TomTom?
5. ¿Cuántas horas por semana puede poner cada uno? Define si el primer año es consultoría con plataforma o producto.
6. ¿Precios en UF bajo Compra Ágil (≤ 175 UF) les parecen bien, o prefieren un modelo gratuito para municipios financiado por consultoras/inmobiliarias?
7. ¿Queremos acercarnos a concesionarias (Costanera Norte) aunque la propuesta AM de Kennedy no toque su faja?
8. ¿Patagonia (sponsor) o Infrafuturo podrían ser canal hacia municipios o MOP?

## Fuentes

- Internas: `docs/FICHA.md`, `resultados/kennedy_manquehue/ahorro.md`, `docs/investigacion/benjamin/costos_m6.md`, `docs/investigacion/equipo_matii/costos_permisos_concesion.md`, `arquitectura_gemelo_digital.md`, `SUPUESTOS.md`, `evidence/README.md`.
- [Mapbox pricing](https://www.mapbox.com/pricing/) · [TomTom pricing](https://docs.tomtom.com/pricing) · [Vercel Pro](https://vercel.com/docs/plans/pro-plan) · [Vercel pricing](https://vercel.com/docs/pricing) · [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing)
- [ChileCompra, Compra Ágil hasta 100 UTM](https://www.chilecompra.gob.cl/ley-compra-agil/) · [UF dic 2026](https://www.uf-hoy.com/valor-uf-diciembre-2026.html) · [UTM 2026](https://www.calcular.cl/valor-utm-2026)
- [MDSF, Precios Sociales 2025](https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf) · [Google Green Light Santiago](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/) · [Guía MTT gestión de tránsito](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf) · [DS 900 art. 19](https://iura.cl/dto-900-mop/19) · [Reglamento IMIV](https://www.bcn.cl/leychile/navegar?idNorma=1131679)
