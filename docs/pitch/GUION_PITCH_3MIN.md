# Guion de pitch de CeroTaco: 3 minutos, con storytelling (Giovanni)

Reemplaza la duración de `GUION_PITCH.md` (60–90 s) por la ronda inicial real de **3 minutos**. Está armado en **módulos**: el núcleo dura 3 min y, si en la final dan más tiempo, se agregan los bloques de extensión sin reescribir nada (§4). Si dan menos, se usa la versión corta (§5).

Reparto: **Oscar** problema y evidencia, **Benjamín** la propuesta (la plataforma) y su prueba en Kennedy, **Matii** producto en vivo, negocio y cierre.

## Qué es "la propuesta" (vocabulario del equipo)

- **La propuesta es CeroTaco, el SaaS**: una plataforma web de gemelo digital que prueba medidas en cualquier cruce con la misma demanda y certifica que el taco no se traslada, con costo y permiso de cada medida. Es lo que exigen las reglas de la hackathon y lo que vendemos.
- **Las medidas de Kennedy** (semáforos que priorizan Manquehue con verde mínimo de 35 s, bahía escolar, entrada escalonada) **no son la propuesta**: son **lo que CeroTaco recomendó** en el primer cruce donde lo probamos. En otro cruce recomendará otras. En el guion se dicen "la recomendación" o "lo que encontró CeroTaco".
- En el visor ese escenario se llama "Propuesta (misma demanda)". Al mostrarlo, decir "la recomendación de CeroTaco".

Reglas que no cambian:
- Lo medido se dice "medimos"; lo simulado, "el gemelo" o "CeroTaco". No decir "Explorar está calibrado con datos reales" (Mapbox da 401 en producción, `resultados/qc_oscar/explorar.md`).
- Solo cifras con fuente (§7).
- **Giovanni es un personaje**: su viaje está hecho con datos medidos, pero él no existe. Se dice una vez ("Giovanni es un personaje; su viaje no"), para que nadie del jurado sienta que lo engañamos.

Ritmo: ~2,3 palabras por segundo con pausas. 3 min ≈ 410 palabras en total.

---

## 1. El hilo de la historia

Giovanni conecta los dos nudos del proyecto:
- **Vive en Lampa** y baja por la Ruta 5 Norte hasta Vespucio Norte (nudo de referencia, Quilicura).
- **Trabaja soldando en un edificio en construcción en Kennedy con Manquehue** (el primer cruce donde probamos CeroTaco, Las Condes).
- Así, su ida y su vuelta pasan por los dos cruces que medimos, y la historia lleva sola del problema general (Vespucio, todo el día) al cruce donde mostramos la plataforma funcionando (Kennedy, punta escolar).

Arco en 3 actos, uno por integrante:
1. **Oscar: el problema.** Giovanni llega tarde; no es flojera, es el taco. Lo medimos. Y hoy nadie puede probar una solución antes de gastar.
2. **Benjamín: la propuesta.** CeroTaco, la plataforma. En el cruce de Giovanni descarta la solución obvia (traslada el taco) y encuentra una que no.
3. **Matii: el producto y el cierre.** La plataforma en vivo en cualquier cruce, cuánto vale y quién paga. Vuelve Giovanni.

---

## 2. Núcleo de 3 minutos

### Oscar (≈ 65 s, ≈ 155 palabras): el problema

**[Slide 1: ilustración de Giovanni, casco de soldador, auto, reloj marcando 08:10]**
> "Giovanni tiene 54 años y es soldador. Vive en Lampa y trabaja en un edificio en construcción en Las Condes. Hace dos años se compró su primer auto, justamente para llegar a la hora. Pero sigue llegando atrasado. *(pausa)* Y no es por flojo. Es por el enemigo de todos los chilenos apurados: el taco."

**[Slide 2: mapa de Vespucio Norte × Ruta 5 en rojo + tres cifras grandes]**
> "Giovanni es un personaje. Su viaje, no. Medimos una semana de clases de octubre con velocidades GPS reales. En Vespucio Norte con Ruta 5, la Ruta 5 cae de 94 a 21 kilómetros por hora. A las ocho de la mañana, ese cruce toma tres veces lo normal, y el nudo pasa más de once horas de cada día hábil congestionado. Le pega a Giovanni a la ida y a la vuelta."

**[Slide 3: captura "Dato real" de Kennedy × Manquehue a las 08:30]**
> "Y cuando por fin llega a Kennedy con Manquehue, a las ocho y media Manquehue va al 32 % de su velocidad, justo cuando entran casi cinco mil alumnos de cinco colegios."

**[Slide 4: dos flechas: "ensanchar" y "semáforos inteligentes", con un signo de pregunta]**
> "¿La respuesta típica? Ensanchar o poner semáforos inteligentes. Pero la salida que todos querrían ensanchar no tiene taco en la mañana. Y muchas veces, sacar el taco de una calle es dejárselo a otro Giovanni en la calle de al lado. *(pausa)* Hoy nadie lo puede saber antes de gastar. Esa fue nuestra pregunta: ¿cómo probar que una medida baja el taco sin trasladarlo, antes de construirla?"

*(Pasa a Benjamín.)*

### Benjamín (≈ 55 s, ≈ 130 palabras): la propuesta

**[Slide 5: logo de CeroTaco + flujo de la plataforma: elegir cruce → gemelo calibrado → misma demanda → prueba de no traslado → costo y permiso]**
> "Nuestra propuesta es CeroTaco: una plataforma web que crea un gemelo digital de cualquier cruce. Lo calibra con velocidades medidas, prueba cada medida con exactamente la misma demanda, con un modelo de toda la red y otro auto por auto, y revisa calle por calle que la fila no aparezca en otra parte."

**[Slide 6: visor, escenario "Solo semáforos adaptativos", etiqueta "traslada"]**
> "La probamos en el cruce de Giovanni. Primero, lo obvio: semáforos inteligentes. CeroTaco dijo que no: la demora sube 6 % y la fila se va a Manquehue norte. Le pasábamos el taco a otro Giovanni."

**[Slide 7: tabla Actual / Solo semáforos / Recomendación de CeroTaco / + entrada escalonada]**
> "Entonces CeroTaco buscó una combinación que sí funciona: priorizar Manquehue con un verde mínimo de 35 segundos y una bahía escolar. Con la misma demanda, la demora baja 5 %, y 10 % si se suma entrada escalonada. La fila de Manquehue sur pasa de 150 metros a cero. Y en 36 escenarios de incertidumbre no traslada el taco en ninguno."

*(Pasa a Matii.)*

### Matii (≈ 60 s, ≈ 145 palabras): producto, negocio y cierre

**[Demo en vivo: Explorar → clic en Apoquindo × Manquehue → resultado ya calentado]**
> "Y lo mejor: no es solo el cruce de Giovanni. Se marca cualquier cruce de Santiago y en un minuto CeroTaco arma la red desde OpenStreetMap, simula el día completo y entrega un primer diagnóstico: qué medida probar, cuánto cuesta y qué permiso necesita."

**[Slide 8: impacto en el cruce de Giovanni: 21,5 MM CLP/año · se paga en 13 meses · 1.173 UF que no se gastan]**
> "En Kennedy, lo que recomendó CeroTaco ahorra 21,5 millones de pesos al año en tiempo de viaje, se paga en 13 meses y evita gastar 1.173 UF en un ensanche que no cambia nada."

**[Slide 9: modelo SaaS: diagnóstico gratis → estudio calibrado 145 UF → suscripción anual · clientes: municipios, consultoras, concesionarias]**
> "No vendemos semáforos ni obras: vendemos la plataforma que dice cuál conviene. El diagnóstico es gratis. Direcciones de tránsito, consultoras y concesionarias pagan el estudio calibrado de un cruce, 145 UF, que cabe en una Compra Ágil, y una suscripción anual para seguir probando sus cruces."

**[Slide 10: Giovanni llegando a la obra, reloj 07:55 · logo CeroTaco]**
> "Giovanni no necesita otra autopista. Necesita que, antes de gastar, alguien pruebe que la solución funciona y no le manda el taco a otro. *(pausa)* CeroTaco: cero taco trasladado."

---

## 3. Cómo encaja con la rúbrica

| Criterio (peso) | Dónde se gana | Quién |
|---|---|---|
| **Impacto (35 %)** | Giovanni + evidencia medida; 21,5 MM CLP/año, 13 meses, ensanche evitado en el primer cruce | Oscar, Matii |
| **Creatividad (25 %)** | Un SaaS cuya prueba de no traslado es el producto; "la solución obvia empeora" | Benjamín |
| **Funcionalidad (25 %)** | Demo en vivo de la plataforma: Explorar en cualquier cruce y visor de Kennedy | Matii |
| **Complejidad técnica (15 %)** | Calibrado con velocidades, modelo de red + auto por auto, 36 escenarios, misma demanda | Benjamín |

---

## 4. Bloques de extensión para la final (si dan 4–5 min)

Se insertan al final de la parte de cada uno, en este orden de prioridad. Cada bloque dura ~20–30 s.

**E1. Oscar, la evidencia es sólida (+25 s).** Después del slide 3.
> "No nos fiamos de una sola fuente: cruzamos Mapbox con TomTom y en Vespucio coinciden con una correlación de 0,89. Y no somos los únicos que lo vemos: el MOP está construyendo el túnel Lo Ruiz, una obra de 10 millones de UF, para liberar ese nudo. Y el plan de inversiones de Las Condes ya nombra el nudo Manquehue–Kennedy."

**E2. Matii, el modelo de negocio (+30 s).** Después del slide 9.
> "El diagnóstico gratis detecta el cruce problemático. El municipio compra el estudio calibrado por Compra Ágil, sin licitar, y lo renueva con una suscripción anual de 120 UF. Las consultoras pagan por proyecto de mitigación vial, y las concesionarias, una licencia anual. Correr la plataforma nos cuesta menos de 100 dólares al mes: el costo real son horas de ingeniería, y cada cruce nuevo la automatiza más."

**E3. Benjamín, la plataforma también dice que no (+25 s).** Después del slide 7.
> "CeroTaco también descarta. En la tarde, ensanchar la salida no cambia la demora y el semáforo de acceso a Kennedy traslada la fila. La plataforma lo dice en la ficha: sirve justamente para descartar obras antes de pagarlas."

**E4. Matii, concesión e incentivos (+20 s).** Si el jurado es del MOP o de una concesionaria.
> "En Kennedy, lo que recomendó CeroTaco no toca la faja de Costanera Norte ni le baja ingresos. Y si una medida sí entrara a la concesión, la ficha de la plataforma ya indica el camino: un convenio compensado por el artículo 19 de la Ley de Concesiones."

---

## 5. Versión corta (si dan 90 s)

- **Oscar (30 s):** slide 1 (Giovanni, 3 frases) + slide 3 (Kennedy 32 % y alumnos) + "hoy nadie lo puede saber antes de gastar". Se salta Vespucio.
- **Benjamín (25 s):** "Nuestra propuesta es CeroTaco, una plataforma de gemelo digital" + "en el cruce de Giovanni, la solución obvia trasladaba el taco; CeroTaco encontró una que baja la demora sin trasladarlo en ningún escenario".
- **Matii (35 s):** Explorar en vivo (10 s) + "diagnóstico gratis, estudio por Compra Ágil, suscripción anual" + cierre con Giovanni.

---

## 6. Ensayo y riesgos

- **Cronometrar con el PPT y la demo juntos.** Cambiar de las slides al navegador consume 3–5 s: tener la app abierta en otra ventana y pasar con `Alt+Tab`.
- **Calentar Explorar antes de entrar** (`POST /api/analizar` en Apoquindo, ver `GUIA_VIDEO_PITCH.md` §2). En frío tarda ~66 s. Si falla: "aquí está uno ya calculado".
- **Imagen de Giovanni:** ilustración o foto de banco con licencia. No usar la foto de una persona real sin permiso.
- **Verificar el apodo "la mariposa"** antes de usarlo para Vespucio × Ruta 5: si no es el nombre conocido del nudo, decir "el nudo Quilicura, Vespucio Norte con Ruta 5".
- No hacer clic en "Abrir evidencia histórica completa" (404 en producción).
- Si se pasa de 3 min, se recorta primero "con un modelo de toda la red y otro auto por auto" de Benjamín (queda para las preguntas).

**Preguntas probables y quién responde:**
| Pregunta | Responde | Respuesta |
|---|---|---|
| ¿Qué proponen: las medidas o el software? | Benjamín | "El software. Las medidas de Kennedy son lo que CeroTaco recomendó en el primer cruce; en otro cruce recomendará otras." |
| ¿Giovanni existe? | Oscar | "Es un personaje; su viaje está hecho con velocidades medidas de una semana de clases." |
| ¿Sin conteos de autos? | Oscar | "Velocidades medidas y demanda calibrada contra ellas; los conteos de la UOCT son el siguiente paso." |
| ¿Por qué solo −5 % en Kennedy? | Benjamín | "Es lo que sostiene la evidencia en ese cruce. Lo importante: elimina la fila de Manquehue sur y no traslada. Con entrada escalonada llega a −10 %." |
| ¿Explorar es igual de preciso? | Matii | "Es un primer diagnóstico con demanda estimada; el estudio calibrado es el plan pagado." |
| ¿Cómo ganan plata? | Matii | Bloque E2 y `Detalles_negocio.md`. |
| ¿En qué se diferencian de Google Green Light? | Matii | "Green Light ajusta semáforos existentes; CeroTaco también evalúa obras, prueba que el taco no se traslade y da costo y permiso de cada medida." |

---

## 7. Cifras usadas y su fuente

| Cifra | Tipo | Fuente |
|---|---|---|
| Ruta 5 Norte de 94 a 21 km/h; cruce a las 08:00 con TTI 3,05 ("tres veces lo normal"); 11,4–12,8 h por día hábil con TTI ≥ 1,5 ("más de once horas") | Medido (Mapbox) | `evidence/HALLAZGOS.md` |
| Correlación Mapbox–TomTom 0,89 en Vespucio | Medido | `evidence/HALLAZGOS.md` |
| Manquehue sur al 32 % a las 08:30 | Medido (Mapbox) | `evidence/HALLAZGOS.md`, `docs/FICHA.md` |
| 4.701 alumnos en 5 colegios ("casi cinco mil") | MINEDUC 2025 | `SUPUESTOS.md` |
| Salida Kennedy→Manquehue a 64–78 % en la AM ("no tiene taco") | Medido | `docs/FICHA.md` |
| Solo semáforos: +6 % y traslada a Manquehue norte | Gemelo | `docs/FICHA.md` |
| Recomendación −5 %, con escalonada −10 %; Manquehue sur 150 m → 0 | Gemelo | `CLAUDE.md`, `docs/FICHA.md` |
| 36 escenarios sin traslado | Gemelo | `docs/FICHA.md`, `resultados/robustez_o3.md` |
| 21,5 MM CLP/año, recupera en 13 meses | Gemelo + VST MDSF | `resultados/kennedy_manquehue/ahorro.md` |
| Ensanche 1.173 UF sin efecto | SERVIU 2025 + gemelo | `docs/investigacion/benjamin/costos_m6.md`, `punta_pm/resumen.md` |
| Estudio 145 UF, suscripción anual 120 UF, Compra Ágil, infraestructura < USD 100/mes | Propuesta del equipo `[SUPUESTO]` | `Detalles_negocio.md` |
| Lo Ruiz UF 10 millones | DGC MOP | `evidence/HALLAZGOS.md` |
| Giovanni (54 años, soldador, Lampa, auto hace 2 años) | **Personaje ficticio** | – |
