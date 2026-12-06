# CeroTaco: detalles de negocio

Documento consolidado de la lógica de negocio de CeroTaco al 6 dic 2026. Parte del estado más reciente del repositorio (`origin/main`, incluye el PR #53 `docs/NEGOCIO.md` de Benjamín, que todavía no está en la rama `oscar/entrega-oscar`) y lo completa con los factores que faltaban: impuestos, tope real de Compra Ágil, propiedad intelectual, licencias de datos, competencia, proyección a 3 años, financiamiento, riesgos legales y la ruta desde el MVP hasta un producto vendible.

Convenciones del proyecto: `[SUPUESTO]` = criterio del equipo sin fuente; **n/d** = falta el dato; `[VERIFICAR]` = hay que confirmarlo antes de comprometerlo con un cliente. No se inventan cifras: todo número viene de un archivo del repo o de una fuente citada.

Valores de referencia: **UF $41.481,24** (6-12-2026, [uf-hoy](https://www.uf-hoy.com/valor-uf-diciembre-2026.html)); **UTM dic 2026 $72.802** ([calcular.cl](https://www.calcular.cl/valor-utm-2026)); **100 UTM = $7.280.200 ≈ 175,5 UF**; IVA 19 %; USD ≈ 950 CLP `[SUPUESTO]`.

---

## 0. Resumen ejecutivo

| Pregunta | Respuesta corta |
|---|---|
| ¿Qué vendemos? | **Certeza antes de gastar**: un gemelo digital que compara la situación actual contra medidas con la **misma demanda** y certifica que el taco **no se traslada** a calles vecinas, con costo, permiso y beneficio social de cada medida. |
| ¿Es SaaS? | **Sí, SaaS web** (ya corre en Vercel). Pero el primer año se vende como **"estudio de nudo + acceso a la plataforma"** (servicio habilitado por software), porque así compra un municipio. |
| ¿Licencia o suscripción? | **Suscripción / plan anual**, nunca licencia perpetua. El código es privado y no se entrega. Única excepción: instalación local para un cliente Enterprise que lo exija, como licencia anual con sobreprecio. |
| ¿Quién paga? | 1) Municipios (Dirección de Tránsito), 2) consultoras de tránsito / inmobiliarias (IMIV), 3) concesionarias y MOP, 4) UOCT/MTT. Colegios y malls cofinancian. |
| ¿Cuánto cobramos? | Estudio de nudo **145 UF neto** (≈ $6,0 MM + IVA, cabe en Compra Ágil aun con IVA incluido); plan anual municipal **120 UF/año**; corrida IMIV **60–100 UF**; plan consultora **80 UF/año**; Enterprise **1.000–2.500 UF/año**; Explorar básico **gratis**. |
| ¿Cuánto nos cuesta? | Infraestructura y datos ≈ **USD 60–100/mes**. El costo real son las personas: ≈ **115 UF/mes** con 3 ingenieros a tiempo completo. |
| ¿Cuándo es rentable? | Con ~**10 estudios-equivalentes al año** se cubre el equipo a tiempo completo. Año 1 conviene a tiempo parcial o con subsidio CORFO. |
| ¿Qué falta para vender? | Token Mapbox válido en producción, repo privado con licencia, SpA + ChileProveedores, contrato/términos de uso, 1 caso piloto con datos UOCT y seguimiento ex-post. |

---

## 1. Estado del MVP: qué existe y qué no

Lo que se vende tiene que corresponder con lo que existe. Estado al 6 dic 2026 (`origin/main`):

| Pieza | Estado | Evidencia | Relevancia comercial |
|---|---|---|---|
| Motor CTM propio (macro) con Monte Carlo y prueba de no traslado | **Hecho** | `gemelo/`, `python -m gemelo.todo` | Núcleo del producto y del foso técnico |
| Caso Kennedy × Manquehue calibrado con velocidades Mapbox/TomTom | **Hecho** (sin conteos) | `resultados/precision_modelo.md` (RMSE 0,287 en razón v/v_libre) | Caso de referencia para vender |
| Microsimulación SUMO (actual vs propuesta) | **Hecho**, 1 semilla | `sumo/salidas/kennedy_manquehue/comparacion_sumo.md` (−35 %) | Credibilidad técnica ante UOCT/consultoras |
| Día completo 24 h y punta PM | **Hecho** | `gemelo/dia.py`, `gemelo/punta_pm.py` | Permite vender "estudio de día completo" |
| Ahorro social en CLP, CO2 y plazo de recuperación | **Hecho** | `gemelo/ahorro.py`, `resultados/kennedy_manquehue/ahorro.md` | Es el argumento de precio (lenguaje SNI/MDSF) |
| Catálogo de medidas con costo, permiso y fuente | **Hecho** (validado por Oscar 6 dic) | `configs/catalogo_medidas.yaml` | La ficha dice qué cuesta y quién aprueba |
| Visor web 2D/3D (deck.gl + MapLibre) | **Hecho** | `visor/`, https://certaco.vercel.app/ | Lo que ve el cliente |
| **Explorar**: cualquier cruce de Gran Santiago en 1–2 min | **Parcial** | `servidor/`, `api/CONTRATO.md`, `resultados/qc_oscar/explorar.md` | Gancho comercial. Hoy Mapbox da **401** en producción: la demanda sale por clase de vía y el −32 % es casi igual en todos los cruces |
| Ficha redactada por IA (Gemini/Groq) con cifras solo del catálogo | **Hecho** | `gemelo/analista.py` | Ahorra horas de redacción |
| Cuentas de usuario, login, multi-cliente, permisos | **No existe** | – | Imprescindible para cobrar suscripción |
| Cobro, facturación, límites de uso | **No existe** | – | Imprescindible para self-service |
| Ingesta de conteos / programación UOCT / datos de pórticos | **No existe** | – | Lo que convierte "exploratorio" en "calibrado" |
| Acople CTM–SUMO por TraCI | **No implementado** | `CLAUDE.md` | Mejora técnica, no bloquea ventas |
| Seguimiento ex-post (antes/después de implementar) | **No existe** | – | La mejor prueba comercial posible |
| Términos de uso, contrato tipo, licencia del software | **No existe** | Repo **público sin LICENSE** | Bloqueante legal (ver §11) |

**Lectura:** el MVP prueba la lógica central (misma demanda + no traslado + costo/permiso/beneficio) en un caso real y la escala a cualquier cruce en modo exploratorio. Lo que falta es lo típico de pasar de demo a producto: cuentas, cobro, contratos, datos oficiales y prueba ex-post.

---

## 2. Propuesta de valor

### 2.1 El problema del cliente
Quien decide una medida vial (Dirección de Tránsito, UOCT, MOP, concesionaria, inmobiliaria que mitiga):
1. Encarga estudios de tránsito caros y lentos (meses), por nudo, que no se reutilizan.
2. No tiene cómo demostrar al vecino o al concejo que la medida **no empuja el taco a otra calle**, que es la objeción que frena aprobaciones.
3. No compara medidas baratas de gestión (reprogramar, max-pressure, escalonar entradas) contra obras caras con la misma vara.
4. Usa la intuición obvia, que muchas veces falla: en Kennedy, "solo semáforos adaptativos" **sube la demora 6 % y traslada la fila** a Manquehue norte; ensanchar la salida a 2 pistas (1.173 UF) **no cambia la demora** porque esa salida no se satura en la mañana.

### 2.2 Qué entregamos distinto
- **Prueba de no traslado como entregable estándar**: falla si una calle vecina gana > 5 % (o 5 veh-h) de demora o > 50 m de fila.
- **Misma demanda** en todos los escenarios (exigencia del track y regla de buena evaluación).
- **Costo, permiso y plazo con fuente** para cada medida (`configs/catalogo_medidas.yaml`).
- **Beneficio social en pesos** con el valor social del tiempo del MDSF (3.126 CLP/h-pasajero, [Precios Sociales 2025](https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf)), el lenguaje que usa el Sistema Nacional de Inversiones.
- **Velocidad**: exploratorio en minutos (Explorar), calibrado con velocidades en ~1 semana `[SUPUESTO]`, frente a 2–6 meses de un estudio tradicional ([Guía MTT](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf)).
- **Neutralidad**: no vendemos semáforos, cámaras ni obra. No tenemos incentivo a recomendar lo más caro.

### 2.3 El caso que lo demuestra (Kennedy × Manquehue)
| Indicador | Valor | Fuente |
|---|---|---|
| Demora punta AM actual → propuesta | 432 → 412 veh-h (−5 %); con escalonada 388 (−10 %) | `docs/FICHA.md` |
| Fila Manquehue sur | 150 m → 0 | `CLAUDE.md` |
| Traslado | No, en 10 réplicas MC, 36 combinaciones de robustez, SUMO y 24 h | `docs/FICHA.md` |
| Beneficio social | 20 veh-h/día, **21,5 MM CLP/año** (47,6 MM con escalonada) | `ahorro.md` |
| CAPEX de las medidas | 582–642 UF | `ahorro.md` |
| Recuperación | 13–14 meses (6 con escalonada) | `ahorro.md` |
| CO2 | ≈ 14 t/año `[SUPUESTO]` | `ahorro.md` |
| Inversión que evita | Salida a 2 pistas, 1.173 UF, sin efecto | `costos_m6.md`, `punta_pm/resumen.md` |

Pitch en una línea: *"Una obra de nudo como Lo Ruiz cuesta UF 10 millones y reprogramar un semáforo, decenas de UF. CeroTaco le dice cuál conviene antes de gastar, y prueba que el taco no se va a la calle de al lado."*

---

## 3. Clientes

### 3.1 Segmentos, ordenados por prioridad de venta `[SUPUESTO]`

| # | Cliente | Dolor concreto | Qué compra | Quién firma / cómo compra | Ciclo | Prioridad |
|---|---|---|---|---|---|---|
| 1 | **Municipios** (Dirección de Tránsito; parte por Las Condes, Vitacura, Providencia, Ñuñoa, Santiago) | Reclamos de vecinos y colegios; justificar cambios ante UOCT (2–6 meses) | Estudio de nudo + plan anual | Director de Tránsito / SECPLA, **Compra Ágil** (≤ 100 UTM) | 1–3 meses | **Alta**: ticket chico, decisión rápida, sin licitar |
| 2 | **Consultoras de tránsito e inmobiliarias** (IMIV, Ley 20.958) | El IMIV debe mostrar mitigación; la SEREMITT observa traslados de flujo | Corrida IMIV por proyecto o plan consultora | Consultora (B2B); paga la inmobiliaria | Semanas | **Alta**: privado, volumen, sin licitación |
| 3 | **UOCT / MTT / SEREMITT** | Priorizar intervenciones en miles de cruces con poco personal | Licencia institucional / convenio | Licitación pública, trato directo o convenio de colaboración | 12–24 meses | Media: ticket grande, ciclo largo. Entrar por piloto municipal |
| 4 | **Concesionarias** (Costanera Norte, Vespucio Norte, Autopista Central) y **MOP-DGC** | Convenios compensados (DS 900 art. 19) necesitan cuantificar beneficio; tarifa de saturación; taco en salidas | Estudio de enlace, escenarios tarifarios, evidencia para convenios | Gerencia de operaciones; contrato privado | 6–12 meses | Media: pagan bien; hoy la propuesta AM de Kennedy no toca su faja |
| 5 | **Colegios y malls** | Su entrada/salida genera taco y reclamos; el mall necesita IMIV | Estudio de escalonamiento o accesos | Sostenedor / gerencia | 1–3 meses | Baja como pagador; **cofinanciador** del estudio municipal |
| 6 | **Gobiernos regionales y otras ciudades** (Concepción, Valparaíso, Antofagasta) | Igual que 1, con menos capacidad técnica | Estudio + plan anual | GORE / municipio, FNDR | 6–18 meses | Expansión año 2 |
| 7 | **Academia y ONG de movilidad** | Investigación, docencia | Licencia académica | Universidad | Variable | Baja: reputación, no ingreso |

### 3.2 Usuario ≠ pagador ≠ decisor
- **Usuario:** el ingeniero de tránsito municipal o de la consultora. Valora rapidez, que las cifras tengan fuente y poder exportar.
- **Pagador:** SECPLA / administración municipal, o la inmobiliaria.
- **Decisor político:** alcalde y concejo. Valoran el mensaje "**no trasladamos el taco**" y poder mostrarlo a los vecinos con el visor.
- **Aprobador técnico:** UOCT/SEREMITT. Valoran la metodología y la trazabilidad de los supuestos. Si la UOCT no confía en el método, el municipio no compra: por eso hay que validar la metodología con UOCT temprano aunque no sea el primer cliente.

### 3.3 Perfil del cliente ideal (primer año)
Municipio del Gran Santiago con presupuesto de tránsito propio, al menos un cruce con reclamos documentados de vecinos o colegios, y un director de tránsito que ya haya pedido un estudio de justificación a la UOCT. Las comunas del oriente (Las Condes, Vitacura, Providencia, Lo Barnechea) tienen más presupuesto `[SUPUESTO]`; Kennedy × Manquehue está en Las Condes, el primer candidato natural.

---

## 4. Tamaño de mercado (orden de magnitud)

Faltan datos oficiales; esta es una cota ilustrativa, no una proyección.

| Nivel | Definición | Cálculo | Valor |
|---|---|---|---|
| **TAM** (Chile) | Todos los municipios + IMIV + concesiones + UOCT/regiones | 345 municipios; n.º de IMIV/año n/d; concesiones urbanas ~6 `[SUPUESTO]` | n/d (faltan IMIV/año y presupuesto de estudios de tránsito) |
| **SAM** (Región Metropolitana) | 52 municipios × (1 estudio + 1 plan) al año | 52 × (145 + 120) UF | ≈ **13.800 UF/año** (≈ 572 MM CLP) solo municipios, sin IMIV ni concesiones |
| **SOM** (meta año 3) | ~10–15 % del SAM municipal + IMIV + 2–3 enterprise | ver §9 | ≈ **11.000–12.000 UF/año** |

Datos a pedir por Ley de Transparencia para cerrar el TAM: n.º de cruces semaforizados por comuna (UOCT), n.º de IMIV ingresados por año en la RM (SEREMITT), gasto municipal en estudios de tránsito (Mercado Público, búsqueda histórica por "estudio de tránsito").

---

## 5. Competencia y alternativas

| Alternativa | Qué hace | Por qué el cliente la usaría | Nuestra diferencia |
|---|---|---|---|
| **No hacer nada / intuición** | Decidir sin modelar | Gratis | Kennedy muestra que la intuición falla (semáforos solos trasladan; ensanche no sirve) |
| **Consultoras de ingeniería de tránsito** | Estudios a medida, conteos en terreno | Conocidas, aceptadas por UOCT | Más rápidos y baratos, y estandarizamos la prueba de no traslado. Pueden ser **clientes** (plan consultora), no solo competencia |
| **Software comercial de micro/macrosimulación** (PTV Vissim/Visum, Aimsun, TransModeler) | Herramienta de modelación profesional | Estándar de la industria | Requieren licencia y modelador experto; precios n/d `[VERIFICAR]`. Nosotros vendemos el resultado, no la herramienta |
| **SUMO** (open source) | Microsimulación gratuita | Gratis | Lo usamos por dentro; la plataforma, la calibración, el catálogo y la prueba de no traslado son nuestros |
| **Google Green Light** | Recomendaciones de IA sobre semáforos existentes, ya opera con UOCT en Santiago ([Google](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/)) | Gratis para la ciudad `[VERIFICAR]`, marca Google | No evalúa obra, no entrega prueba de no traslado ni costo/permiso por medida. Además **valida** que la autoridad acepta recomendaciones algorítmicas |
| **Control adaptativo de los proveedores de semáforos** | Hardware + software de control en tiempo real | Viene con el equipo | Vendemos la evaluación previa y somos neutrales frente a proveedores |
| **Modelos estratégicos de SECTRA** | Planificación a escala de ciudad | Oficiales | Otra escala (ciudad, años); nosotros trabajamos a nivel de nudo y punta horaria |

**Foso defendible:** (1) la prueba de no traslado como estándar reconocido, (2) catálogo de costos/permisos con fuente, (3) base creciente de nudos calibrados de Santiago, (4) relación con UOCT y municipios. El motor CTM en sí es replicable; la base de datos y la confianza institucional no lo son.

---

## 6. Modelo de negocio

### 6.1 Tipo de negocio
- **GovTech B2G + B2B**, "gemelo digital como servicio": software con servicio de ingeniería encima.
- No vendemos hardware ni ejecutamos obra. Esa neutralidad ayuda a vender al sector público.

### 6.2 SaaS, licencia o consultoría
| Opción | A favor | En contra | Veredicto |
|---|---|---|---|
| **SaaS web** (ya existe en Vercel) | Sin instalación, actualizaciones centrales, Explorar como demo permanente, ingreso recurrente, aprendizaje entre clientes | Hay que cuidar licencias de datos y disponibilidad; el municipio no siempre compra suscripciones | **Recomendado como producto** |
| **Licencia perpetua / instalable** | Funciona sin internet, datos en el PC del cliente | Municipios sin TI para instalar SUMO/Python; versiones desalineadas; expone el código; un pago grande supera 100 UTM y obliga a licitar | **Descartar**, salvo Enterprise |
| **Consultoría pura** | Vende hoy, el cliente público la entiende | No escala; compite con consultoras establecidas | Solo como puerta de entrada |

**Decisión recomendada:** **SaaS web vendido el primer año como "estudio de nudo + acceso"**. El municipio compra un entregable que entiende (estudio, ficha, visor) por Compra Ágil; lo producimos en la plataforma y le dejamos acceso. Desde el segundo año, renueva con un **plan anual** (suscripción prepagada).

### 6.3 Cobro por licencia vs suscripción
- **Suscripción anual prepagada** para municipios, consultoras y Enterprise. Para el sector público, "suscripción" se presenta como **servicio anual** con entregables concretos (reevaluación semestral, soporte), porque así se justifica en una orden de compra.
- **Pago por proyecto** para estudios de nudo y corridas IMIV.
- **Nunca licencia perpetua** del código. Si un Enterprise exige instalación local: licencia **anual** (no perpetua), sobreprecio ×1,5–2 `[SUPUESTO]`, contrato de confidencialidad y, si lo piden, depósito del código en custodia (escrow).
- **Freemium:** Explorar básico gratis con límite de corridas al día. Es marketing con costo marginal ~USD 0,01 por corrida.

### 6.4 Cadena de valor
Explorar gratis (detecta el nudo) → estudio calibrado de un nudo (vende) → plan anual para reevaluar los nudos estudiados (retiene) → los datos y casos acumulados mejoran el catálogo y la calibración por defecto (foso) → seguimiento ex-post (prueba de que funcionó → siguiente venta).

---

## 7. Precios

### 7.1 Restricción clave: el tope de Compra Ágil y el IVA
- Compra Ágil permite comprar sin licitar hasta **100 UTM = $7.280.200 ≈ 175,5 UF** ([ChileCompra](https://www.chilecompra.cl/compraagil/)); la guía 2025 dice que "el monto total no debe superar las 100 UTM".
- `[VERIFICAR]` si ese tope se mide **con IVA incluido**. Si es así, el precio neto máximo es 175,5 / 1,19 ≈ **147 UF**. El rango de 150–170 UF de `docs/NEGOCIO.md` quedaría fuera del tope (170 UF + IVA = 202 UF).
- `[VERIFICAR con contador]` si el servicio está afecto a IVA. Desde la Ley 21.420 (2023) la mayoría de los servicios lo están; un SaaS y un estudio entregado por una SpA casi con seguridad sí.
- **Regla prudente:** fijar los precios municipales para que **el total con IVA no pase de 100 UTM**. Por eso el estudio queda en **145 UF neto** (172,6 UF con IVA ≈ $7,16 MM).
- **No fraccionar**: cada compra debe ser un servicio distinto (estudio de otro nudo, plan anual), nunca un mismo servicio partido para quedar bajo el tope. Fraccionar es ilegal y expone al municipio y a nosotros.
- El valor de la UTM cambia cada mes: revisar el precio en CLP en cada cotización y facturar en UF.

### 7.2 Planes propuestos

| Plan | Para quién | Incluye | Precio neto | Con IVA | Justificación |
|---|---|---|---|---|---|
| **Explorar** | Cualquiera (municipios, vecinos, prensa) | Círculo en cualquier cruce, escenario exploratorio, ficha con datos faltantes; marca de agua "exploratorio, no calibrado" | **Gratis** (límite diario) | – | Genera el lead. Costo marginal ~0 |
| **Estudio de nudo** | Municipio (con o sin cofinanciamiento de colegio) | 1 nudo calibrado con velocidades y fuentes oficiales (sin conteos en terreno), actual vs 3–4 medidas con la misma demanda, Monte Carlo, prueba de no traslado, costo/permiso/beneficio social, ficha, visor 12 meses, 1 reunión de presentación | **145 UF** (≈ $6,0 MM) | 172,6 UF (≈ $7,16 MM) | Cabe en Compra Ágil aun con IVA. Es ~28 % del beneficio social de **un** año en Kennedy (21,5 MM CLP ≈ 518 UF) y un cuarto de la bahía escolar (562 UF) que ayuda a decidir |
| **Estudio de nudo + micro (SUMO)** | Municipio o UOCT que pide validación auto a auto | Lo anterior + microsimulación SUMO (varias semillas) y video de trayectorias | **220–300 UF** `[SUPUESTO]` | 262–357 UF | Sobre el tope: requiere licitación (L1) o trato directo, o pagarlo dos clientes distintos |
| **Plan anual municipal** | Municipio que ya hizo un estudio | Explorar privado ilimitado, reevaluación semestral de los nudos estudiados con datos nuevos, soporte para presentar a UOCT/concejo, exportes | **120 UF/año** | 142,8 UF | Retención sin licitar, una Compra Ágil al año |
| **Corrida IMIV** | Consultoras / inmobiliarias / malls | Escenario con y sin proyecto, prueba de no traslado lista para el expediente | **60–100 UF** por proyecto | + IVA | El IMIV ya es costo obligado; reducir observaciones de la SEREMITT ahorra meses de permiso. Precio de un IMIV completo: n/d (preguntar a consultoras) |
| **Plan consultora** | Consultora de tránsito | Explorar profundo ilimitado, exportes, 2 usuarios, descuento 20 % en corridas IMIV | **80 UF/año** (o 8 UF/mes) `[SUPUESTO]` | + IVA | Convierte a la "competencia" en canal. Precio a validar con 3 consultoras |
| **Enterprise** | Concesionarias, MOP-DGC, UOCT | Varios enlaces, escenarios tarifarios (tarifa de saturación), acople con datos de pórticos o programación UOCT, SLA, usuarios ilimitados | **1.000–2.500 UF/año** `[SUPUESTO]` | + IVA | Una obra de enlace vale millones de UF (Lo Ruiz: UF 10 MM); un convenio DS 900 necesita cuantificar beneficio |
| **Académico** | Universidades | Explorar profundo para docencia/tesis | Gratis o simbólico | – | Reputación, talento y validación externa |

### 7.3 Política de precios
- **Moneda:** cotizar y facturar en **UF** (protege de la inflación; el sector público está habituado).
- **Piloto fundador:** el primer municipio paga el estudio a precio completo pero recibe el **primer plan anual gratis** a cambio de ser caso público y permitir el seguimiento ex-post. No regalar el estudio: un servicio gratis no genera orden de compra ni precedente de precio.
- **Cofinanciamiento:** si un colegio o mall aporta, el estudio se factura a quien emite la orden de compra; el cofinanciador paga su parte por separado como servicio distinto (p. ej., estudio de escalonamiento).
- **Descuento por volumen:** 3 o más nudos en el mismo año, −10 %. Sobre el tope, el paquete va a licitación.
- **Sin precio por usuario** para municipios (desincentiva el uso interno); sí por usuario en consultoras grandes.
- **Revisión de precios:** después de los primeros 5 clientes, con datos reales de horas por estudio.

### 7.4 Argumento de precio para el cliente público
- Beneficio social en Kennedy: 21,5 MM CLP/año (47,6 MM con escalonada).
- Las medidas recomendadas cuestan 582–642 UF y se pagan en 13–14 meses (6 con escalonada). Sumar el estudio (145 UF) alarga la recuperación unos 3 meses.
- A cambio, el estudio evitó invertir en una medida sin efecto: la salida a 2 pistas (1.173 UF) no cambia la demora y "solo semáforos" traslada el taco. **Solo ese hallazgo vale ~8 veces el precio del estudio.**

---

## 8. Costos

### 8.1 Infraestructura y datos

| Ítem | Precio público | Uso estimado | Costo mensual |
|---|---|---|---|
| Hosting Vercel Pro (uso comercial; Hobby es para uso personal `[VERIFICAR términos]`) | USD 20/mes por asiento, incluye USD 20 de crédito ([Vercel](https://vercel.com/docs/plans/pro-plan)) | 3 asientos | **USD 60** |
| Cómputo de Explorar (funciones Vercel) | Por CPU activa y memoria; cubierto por el crédito a bajo volumen | ~1–2 min por círculo | ~0 hasta cientos de corridas/mes `[SUPUESTO]` |
| Mapbox Directions (velocidades) | 100.000 solicitudes/mes gratis; luego USD 2,00 por 1.000 ([Mapbox](https://www.mapbox.com/pricing/)) | 1 nudo-semana a 15 min = 8.736 solicitudes | Gratis hasta ~11 nudos/mes; luego ~USD 17,5 por nudo |
| TomTom Routing (2ª fuente) | 20.000 solicitudes/mes gratis ([TomTom](https://docs.tomtom.com/pricing)) | 672 por nudo-semana | Gratis hasta ~29 nudos/mes |
| TomTom Traffic Stats / Mapbox Movement (datos históricos con licencia comercial) | Solo "contactar ventas" | Para escalar con derecho a guardar datos | **n/d** (cotizar; probablemente el ítem de datos más caro) |
| IA para la ficha (Gemini Flash-Lite pago) | USD 0,25 / 1M tokens entrada, USD 1,50 / 1M salida ([Google](https://ai.google.dev/gemini-api/docs/pricing)) | ~3k + 1k tokens por ficha | ~USD 0,002 por ficha |
| Mapa base (CARTO / MapLibre) | n/d (plan gratuito con clave hoy) | Visor | n/d `[VERIFICAR]` si el plan gratuito permite uso comercial |
| Dominio | ~USD 15/año `[SUPUESTO]` | 1 | ~USD 1 |
| Repositorio privado (GitHub Team) | n/d `[VERIFICAR]` | 3 usuarios | n/d (bajo) |
| **Total infra + datos** | | ~10 nudos/mes | **≈ USD 60–100/mes ≈ 1,5–2,5 UF** |

**Conclusión:** la infraestructura es casi gratis. Dos riesgos pesan más que el costo:
1. **Licencias de datos.** Los términos de Mapbox y TomTom limitan guardar o revender resultados de rutas `[VERIFICAR]`. Hoy guardamos velocidades en `evidence/` para calibrar. Para uso comercial hay que cotizar una licencia de datos históricos o conseguir datos oficiales (UOCT, pórticos) por convenio o Ley de Transparencia.
2. **Privacidad de la IA.** La capa gratuita de Gemini usa los datos para mejorar productos de Google: con clientes, usar la capa pagada (costo ~0).

### 8.2 Personas (costo fijo dominante)

| Ítem | Supuesto | Costo mensual |
|---|---|---|
| 3 ingenieros (modelo/calibración, plataforma, datos/ventas) | 1,5 MM CLP bruto c/u, nivel junior `[SUPUESTO]`; referencia: ingeniería informática promedio ~1,55 MM ([Redimin](https://www.redimin.cl/ingenieria-en-informatica-sueldo-promedio-de-1-550-000-y-la-especializacion-que-empuja-su-demanda-en-2026/amp/)) | 4,5 MM CLP ≈ **108 UF** |
| Cotizaciones del empleador (seguro de cesantía, SIS, mutual) | ~3–5 % del bruto `[SUPUESTO, VERIFICAR]` | ≈ 4–5 UF |
| Contabilidad, SpA, firma electrónica, ChileProveedores | `[SUPUESTO]` | ~3–5 UF |
| Seguro de responsabilidad civil profesional | n/d (cotizar) | n/d |
| Ventas: traslados, reuniones, eventos de municipios | `[SUPUESTO]` | ~2–4 UF |
| **Costo fijo total** | | **≈ 120 UF/mes (≈ 5,0 MM CLP) ≈ 1.440 UF/año** |

### 8.3 Costos de puesta en marcha (una vez)
| Ítem | Costo |
|---|---|
| Constitución de SpA (Registro de Empresas y Sociedades, "Tu empresa en un día") | ~0 `[VERIFICAR]` |
| Inscripción en ChileProveedores (requisito para que el Estado pague) | n/d (tiene tarifa anual) `[VERIFICAR]` |
| Abogado: términos de uso, contrato tipo, licencia de software, pacto de socios | n/d (cotizar; orden de 20–50 UF `[SUPUESTO]`) |
| Registro de marca "CeroTaco" en INAPI (clases 9 y 42) | n/d `[VERIFICAR]` tasas INAPI |
| Licencia de datos de tránsito histórico | n/d (cotizar) |

### 8.4 Horas por estudio y capacidad
- Horas por estudio calibrado `[SUPUESTO]`: **40–60 h** (configurar nudo, datos, calibración, escenarios, revisión de la ficha, reunión).
- Capacidad teórica con 3 personas a tiempo completo (~480 h/mes): 8–10 estudios/mes. En la práctica ventas y desarrollo se comen la mitad: **~4 estudios/mes**.
- La palanca de margen es **bajar las horas por nudo** con `gemelo/autoconfig.py` y Explorar: cada hora que se automatiza es margen directo.

---

## 9. Economía unitaria y proyección

### 9.1 Margen por estudio `[SUPUESTO]`
| | UF |
|---|---|
| Precio neto | 145 |
| Datos + cómputo + IA | ~0–1 |
| Horas de ingeniero (50 h × ~0,9 UF/h de costo cargado) | ~45 |
| **Margen de contribución** | **≈ 99 (≈ 68 %)** |

| Plan | Precio (UF) | Horas `[SUPUESTO]` | Margen aprox. |
|---|---|---|---|
| Plan anual municipal | 120 | ~20 h/año (2 reevaluaciones) | ~85 % |
| Corrida IMIV | 80 | ~15–25 h | ~75 % |
| Plan consultora | 80 | ~5 h/año de soporte | ~95 % |
| Enterprise | 1.500 | ~300–600 h/año | ~65–80 % |

Los planes recurrentes tienen mejor margen que los estudios: el objetivo es que el ingreso recurrente supere al de proyectos hacia el año 3.

### 9.2 Punto de equilibrio
- Costo fijo ≈ 1.440 UF/año con 3 personas a tiempo completo.
- Si las horas se cuentan como costo fijo, cada estudio aporta ~144 UF: **≈ 10 estudios-equivalentes al año** cubren el equipo (p. ej., 6 estudios + 4 planes anuales + 3 corridas IMIV).
- A tiempo parcial (≈ 50 %), el equilibrio baja a ~6 estudios-equivalentes al año.

### 9.3 Proyección ilustrativa a 3 años `[SUPUESTO, escenario base]`

| Línea (UF netas) | Año 1 (2027) | Año 2 (2028) | Año 3 (2029) |
|---|---|---|---|
| Estudios de nudo (145) | 5 → 725 | 10 → 1.450 | 15 → 2.175 |
| Planes anuales municipales (120) | 1 → 120 | 5 → 600 | 12 → 1.440 |
| Corridas IMIV (80) | 3 → 240 | 8 → 640 | 15 → 1.200 |
| Planes consultora (80) | 0 | 10 → 800 | 20 → 1.600 |
| Enterprise (1.500–1.750) | 0 | 1 → 1.500 | 3 → 5.250 |
| **Ingreso total** | **1.085 UF (≈ 45 MM CLP)** | **4.990 UF (≈ 207 MM)** | **11.665 UF (≈ 484 MM)** |
| Equipo | 3 a tiempo parcial ≈ 720 | 4 a tiempo completo ≈ 1.920 | 6 ≈ 3.000 |
| Datos (licencia comercial), infra, legal, ventas | ≈ 120 | ≈ 400 | ≈ 700 |
| **Resultado operacional** | **≈ +245** | **≈ +2.670** | **≈ +7.965** |
| Ingreso recurrente / total | 11 % | 58 % | 71 % |

Lecturas:
- **Año 1 a tiempo completo da pérdida** (~−480 UF): hay que partir a tiempo parcial o con subsidio (§10).
- El año 2 depende de **un** cliente Enterprise: es el supuesto más frágil.
- Las cifras son un escenario para discutir, no un compromiso. Revisar con los primeros 5 clientes reales.

### 9.4 Flujo de caja
- **Plazo de pago del Estado:** 30 días desde la recepción conforme de la factura (Ley 21.131 de pago a 30 días) `[VERIFICAR]`. En la práctica hay atrasos: planificar 45–60 días.
- **Estacionalidad:** los municipios formulan presupuesto en el 2º semestre y gastan con fuerza a fin de año; enero–febrero son lentos. Las ventas no serán parejas.
- **Factoring** de facturas municipales como opción si el flujo aprieta.

---

## 10. Financiamiento

| Fuente | Para qué | Nota |
|---|---|---|
| Premio de la hackathon / sponsor Patagonia / Infrafuturo | Primeros meses, legal y marca | También como **canal** hacia municipios o MOP (pregunta abierta del equipo) |
| CORFO Semilla Inicia / Semilla Expande | Validación comercial y primer piloto | Montos y requisitos de la convocatoria vigente `[VERIFICAR]` |
| Start-Up Chile (CORFO) | Aceleración | `[VERIFICAR]` convocatoria 2027 |
| Fondos ANID / I+D aplicada | Acople CTM–SUMO, calibración con pórticos | Alianza con universidad |
| Fondos regionales (FNDR) vía GORE | Paquete de estudios para varias comunas | El GORE es cliente y financista a la vez |
| Clientes (bootstrapping) | Crecer sin diluir | Viable a tiempo parcial con ~6 estudios-equivalentes/año |

Recomendación: **no levantar capital de riesgo en 2027**. Validar con 3–5 clientes pagando y un subsidio no reembolsable; levantar solo si aparece un Enterprise o la expansión a otras ciudades.

---

## 11. Aspectos legales, propiedad intelectual y datos

### 11.1 Propiedad intelectual: hay una contradicción que corregir ya
- El equipo decidió **código privado** (`docs/NEGOCIO.md` §9), pero el repositorio `Mxtiilxz/CeroTaco` en GitHub es **público y no tiene archivo LICENSE**, y el visor se publica en GitHub Pages y Vercel.
- Sin licencia, el código queda "todos los derechos reservados" por defecto, pero cualquiera puede leerlo, copiarlo para estudiarlo y replicar el método.
- **Acciones:** (1) decidir si se hace privado después de la evaluación del jurado, (2) agregar una licencia propietaria o un aviso de derechos reservados, (3) revisar que no haya claves en el historial (`.env` está en `.gitignore`; las claves de Mapbox/Gemini/Groq deben rotarse si alguna vez se publicaron), (4) **pacto de socios** que diga que la propiedad intelectual es de la SpA y cómo se reparte entre Matii, Benjamín y Oscar, incluidos los aportes previos a la hackathon y las bases de la competencia `[VERIFICAR bases Infrafuturo sobre PI]`.
- **Marca:** registrar "CeroTaco" en INAPI antes de hacer difusión.

### 11.2 Licencias de terceros que usamos
| Componente | Licencia | Implicancia comercial |
|---|---|---|
| OpenStreetMap (red vial, colegios, semáforos) | ODbL | Uso comercial permitido. Hay que **atribuir** "© OpenStreetMap contributors" en el visor y en las fichas. Si publicamos una base derivada de OSM, debe compartirse con la misma licencia `[VERIFICAR alcance]` |
| SUMO | EPL-2.0 `[VERIFICAR]` | Uso comercial permitido; si modificamos SUMO y lo distribuimos, publicar los cambios. Como SaaS no se distribuye |
| deck.gl, MapLibre, React | MIT / BSD | Sin restricción relevante |
| Mapbox / TomTom (velocidades) | Términos comerciales del proveedor | Restricciones de guardar y revender datos `[VERIFICAR]`; cotizar licencia comercial |
| MINEDUC (matrícula), MDSF (precios sociales), SERVIU (precios unitarios) | Datos públicos | Citar la fuente |

### 11.3 Responsabilidad y forma de presentar resultados
- Un estudio puede llevar a una inversión que no da el resultado esperado. El contrato debe:
  - distinguir **"exploratorio, no calibrado"** (Explorar) de **"calibrado con velocidades"** (estudio) y de "calibrado con conteos" (aún no lo ofrecemos);
  - limitar la responsabilidad al monto del contrato;
  - declarar los supuestos (`SUPUESTOS.md`) como parte del entregable.
- Lenguaje honesto: decir "calibrado con velocidades medidas", **nunca** "calibrado con conteos" ni "Explorar está calibrado con datos reales" mientras Mapbox dé 401 (`docs/pitch/GUION_PITCH.md`).
- Seguro de responsabilidad civil profesional: cotizar (n/d).

### 11.4 Protección de datos
- Hoy trabajamos con velocidades agregadas y datos públicos, sin datos personales. Riesgo bajo.
- Si se integran pórticos (TAG), cámaras o datos de apps, puede haber datos personales: aplicar la nueva ley de protección de datos personales (Ley 21.719) `[VERIFICAR vigencia y obligaciones]`, anonimizar y agregar antes de guardar.
- Para clientes Enterprise: acuerdo de tratamiento de datos y alojamiento en región si lo exigen.

### 11.5 Compras públicas
- Inscribirse en **ChileProveedores** y operar en **Mercado Público**.
- Compra Ágil (≤ 100 UTM): cotización simple, sin garantías normalmente `[VERIFICAR]`.
- Sobre 100 UTM: licitación (L1, LE, LP según monto) o trato directo justificado. Las licitaciones grandes piden garantía de seriedad y de fiel cumplimiento `[VERIFICAR montos]`.
- Explorar a futuro el **Convenio Marco** de servicios de software / consultoría si existe una categoría aplicable `[VERIFICAR]`.

---

## 12. Estrategia comercial (go-to-market)

### 12.1 Primeros 6 meses (sin contactos previos)
1. **Arreglar la demo:** token Mapbox válido en producción, alerta si falla, botón "evidencia" sin 404.
2. **Venta en frío con valor por delante:** correr Explorar en el cruce más reclamado de cada comuna objetivo y llevar la ficha impresa a la Dirección de Tránsito. "Ya le hicimos el diagnóstico gratis; el estudio calibrado cuesta 145 UF y cabe en Compra Ágil."
3. **Monitorear Mercado Público:** responder Compras Ágiles con "estudio de tránsito", "semáforo", "gestión de tránsito".
4. **3 consultoras de tránsito:** ofrecer el plan consultora gratis 3 meses a cambio de usar CeroTaco en un IMIV real y validar el precio.
5. **UOCT:** presentar la metodología (no vender). Su visto bueno técnico desbloquea a los municipios.
6. **Canal Infrafuturo / Patagonia / sponsor:** pedir presentación a municipios o MOP.
7. **Caso fundador:** Las Condes con Kennedy × Manquehue, ya modelado.

### 12.2 Mensajes por audiencia
| Audiencia | Mensaje |
|---|---|
| Director de Tránsito | "Justifique el cambio ante la UOCT en semanas, con la prueba de que el taco no se va a otra calle." |
| Alcalde / concejo | "Una medida que baja el taco sin mandárselo a otros vecinos, con el costo y el plazo de recuperación." |
| Consultora / inmobiliaria | "Su IMIV con prueba de no traslado lista para la SEREMITT: menos observaciones, menos meses." |
| Concesionaria / MOP | "Cuantifique el beneficio de un convenio antes de negociarlo, y vea si una medida reduce su tránsito pagado." |
| UOCT | "Una herramienta para priorizar entre miles de cruces con método trazable y supuestos explícitos." |

### 12.3 Equipo y roles comerciales
- **Matii:** producto, integración, pitch, costos/permisos/concesión → ventas a municipios y concesionarias.
- **Benjamín:** modelo micro y QC del CTM → credibilidad técnica ante UOCT y consultoras.
- **Oscar:** evidencia, datos y calibración → licencias de datos, convenios de datos con UOCT, seguimiento ex-post.
- Falta un perfil con experiencia en **ventas al Estado**: considerarlo como asesor o socio minoritario.

---

## 13. Ruta del MVP al producto

| Fase | Plazo | Qué | Por qué importa al negocio |
|---|---|---|---|
| **0. Post-hackathon** | dic 2026 | Repo privado + licencia; rotar claves; token Mapbox; pacto de socios; decidir dedicación horaria | Proteger el activo y la demo |
| **1. Vendible** | ene–mar 2027 | SpA, ChileProveedores, términos de uso, contrato tipo, plantilla de estudio, marca de agua "exploratorio" | Poder emitir factura y recibir una orden de compra |
| **2. Piloto** | mar–jun 2027 | 1–2 municipios pagando; programación UOCT del cruce; calibración con datos oficiales | Primer caso pagado, precio validado |
| **3. Plataforma** | 2º sem 2027 | Cuentas, organizaciones, permisos, límites de Explorar, exportes, facturación | Habilita planes anuales y consultoras self-service |
| **4. Prueba ex-post** | 2028 | Medir antes/después en el piloto implementado | La mejor herramienta de venta |
| **5. Enterprise** | 2028 | Ingesta de pórticos y programación UOCT, escenarios tarifarios, SLA, acople CTM–SUMO | Concesionarias, MOP, UOCT |
| **6. Expansión** | 2029 | Otras ciudades de Chile; luego Perú/Colombia `[SUPUESTO]` | Crecimiento con el mismo producto (OSM es global) |

---

## 14. Métricas de negocio a seguir

Hoy medimos bien el **impacto vial** (veh-h, filas, traslado, CO2, recuperación). Faltan las del **negocio**:

1. **Horas de ingeniero por nudo calibrado** y su baja con autoconfig (nuestro costo real y límite de escala).
2. **CAC y ciclo de venta B2G**: reuniones, traslados y meses hasta la orden de compra.
3. **Embudo**: corridas Explorar → contactos → reuniones → estudios → planes anuales.
4. **LTV y renovación anual**: ¿el municipio renueva tras un cambio de alcalde o de director de tránsito?
5. **Margen bruto por plan** y **utilización del equipo** (horas facturables / disponibles).
6. **Precisión del modelo como SLA**: error de velocidad por tramo contra Mapbox/TomTom (hoy RMSE 0,287 en Kennedy).
7. **Tasa de implementación** de nuestras recomendaciones y **beneficio verificado ex-post**.
8. **Costo de datos por nudo y dependencia de proveedor** (ya vimos el 401 de Mapbox).
9. **Disponibilidad y tiempo de respuesta** de Explorar.
10. **Concentración de ingresos** en el cliente más grande.
11. **Ingreso recurrente / total**.
12. **Burn y runway**: meses que el equipo aguanta sin ventas.
13. **Días de cobro** reales del sector público.

---

## 15. Riesgos principales

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Ciclo de venta B2G largo; el equipo se queda sin caja | Alta | Alto | Compra Ágil, consultoras (privado), tiempo parcial, subsidio CORFO |
| UOCT no reconoce el método | Media | Alto | Presentar metodología temprano; publicar validación; ofrecer piloto gratis a UOCT |
| Explorar se percibe como "calibrado" y falla en un cruce | Media | Alto | Marca de agua, lenguaje honesto, ficha con datos faltantes |
| Licencias de datos (Mapbox/TomTom) impiden uso comercial | Media | Medio | Cotizar licencia; convenio con UOCT; Ley de Transparencia |
| El tope de Compra Ágil incluye IVA y el precio queda fuera | Media | Medio | Precio de 145 UF neto (§7.1) |
| Google Green Light u otro actor grande entra al mismo nicho | Baja–media | Alto | Foco en no traslado + obra + costo/permiso; relación con municipios |
| Cambio de autoridades municipales corta la renovación | Alta | Medio | Contratos anuales cortos, varios municipios, valor visible para el concejo |
| Código público copiado | Media | Medio | Repo privado, licencia, el valor real está en datos y relaciones |
| Responsabilidad por una recomendación fallida | Baja | Alto | Contrato con límites, supuestos explícitos, seguro |
| Dependencia de 3 personas sin pacto de socios | Media | Alto | Pacto de socios, vesting `[SUPUESTO]`, documentación (`CLAUDE.md`, `docs/`) |

---

## 16. Decisiones del equipo y preguntas abiertas

**Tomadas (6 dic 2026, `docs/NEGOCIO.md`):** sin contactos previos con clientes; **código privado**; **sin conteos en terreno**, solo fuentes oficiales y de terceros; **precios para municipios dentro de Compra Ágil**.

**Abiertas:**
1. ¿Cuántas horas por semana pone cada uno en 2027? Define si el año 1 es consultoría con plataforma o producto.
2. ¿Se hace privado el repo después del jurado? ¿Qué licencia se agrega?
3. ¿El tope de 100 UTM de Compra Ágil incluye IVA? Si no, el estudio puede subir a ~170 UF neto.
4. ¿Nos acercamos a concesionarias (Costanera Norte) aunque la propuesta AM no toque su faja?
5. ¿Patagonia o Infrafuturo pueden ser canal hacia municipios o MOP?
6. ¿Cómo se reparte la propiedad de la SpA entre los tres? ¿Hay vesting?
7. ¿Qué dicen las bases de la hackathon sobre la propiedad intelectual de lo desarrollado?
8. ¿Ofrecemos conteos en terreno subcontratados como agregado opcional en el futuro, aunque hoy se decidió no hacerlos?

---

## Fuentes

**Internas (repo, `origin/main`):** `docs/NEGOCIO.md`, `docs/FICHA.md`, `resultados/kennedy_manquehue/ahorro.md`, `resultados/kennedy_manquehue/punta_pm/resumen.md`, `resultados/precision_modelo.md`, `resultados/qc_oscar/explorar.md`, `docs/investigacion/benjamin/costos_m6.md`, `docs/investigacion/equipo_matii/costos_permisos_concesion.md`, `docs/MODELO_GENERAL.md`, `docs/pitch/GUION_PITCH.md`, `configs/catalogo_medidas.yaml`, `api/README.md`, `SUPUESTOS.md`, `TAREAS.md`.

**Externas:** [ChileCompra, Compra Ágil](https://www.chilecompra.cl/compraagil/) · [Guía de uso Compra Ágil 2025](https://chilecompra-notifications-pinpoint.mercadopublico.cl/Documentos+de+%C3%81rea+atenci%C3%B3n+usuaria/Gu%C3%ADa+de+Uso+-+Compra+%C3%81gil+M%C3%A1s+Participaci%C3%B3n+y+Transparencia.+2025.pdf) · [UF dic 2026](https://www.uf-hoy.com/valor-uf-diciembre-2026.html) · [UTM 2026](https://www.calcular.cl/valor-utm-2026) · [MDSF, Precios Sociales 2025](https://sni.gob.cl/storage/docs/Precios_Sociales_2025.pdf) · [Google Green Light Santiago](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/) · [Guía MTT gestión de tránsito](https://www.transporteinforma.cl/content/uploads/2025/09/Guia-ciudadana-para-conocer-sobre-la-gestion-de-transito.pdf) · [DS 900 art. 19](https://iura.cl/dto-900-mop/19) · [Reglamento IMIV](https://www.bcn.cl/leychile/navegar?idNorma=1131679) · [La Tercera, mercado de semáforos](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/) · [Mapbox pricing](https://www.mapbox.com/pricing/) · [TomTom pricing](https://docs.tomtom.com/pricing) · [Vercel Pro](https://vercel.com/docs/plans/pro-plan) · [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) · [Redimin, sueldos ingeniería 2026](https://www.redimin.cl/ingenieria-en-informatica-sueldo-promedio-de-1-550-000-y-la-especializacion-que-empuja-su-demanda-en-2026/amp/)
