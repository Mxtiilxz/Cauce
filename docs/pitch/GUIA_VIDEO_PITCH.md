# Guía para un agente: video pitch de CeroTaco (90 s)

**Para quién es:** un agente (Claude Code u otro) que graba la pantalla de https://certaco.vercel.app/ y genera la voz con ElevenLabs.
**Qué produce:** `video_pitch_cerotaco.mp4`, de 1920 × 1080 y ≤ 90 s, con voz en español de Chile, sin música encima de la voz y con subtítulos quemados.
**Arco del video:** problema → afectado → software → propuesta probada → demo rápida → cierre.

## 0. Reglas que el agente no puede romper
1. **No inventar cifras.** Solo valen las de la sección 5. Si la app muestra otra cosa, se usa lo que muestra la app y se avisa al equipo.
2. **Separar dato real de simulación.** Lo medido se dice "medido". Lo del gemelo se dice "el gemelo", "simulado" o "con la misma demanda".
3. **Explorar es exploratorio.** No decir que Explorar está "calibrado con datos reales". La app lo marca como "demanda supuesta" (el token de Mapbox de producción da 401, ver `resultados/qc_oscar/explorar.md`).
4. **No tocar el repositorio ni la configuración de Vercel.** El agente solo usa la app publicada.
5. **No grabar información personal.** Nada de pestañas, notificaciones ni sesiones iniciadas de nadie.

## 1. Herramientas
| Tarea | Herramienta | Nota |
|---|---|---|
| Grabar el navegador | Playwright (Chromium, `recordVideo`, viewport 1920 × 1080) | Usar Chromium con GPU (WebGL de deck.gl). En headless sin GPU el mapa 3D puede salir en negro: probar antes con una captura. |
| Voz | ElevenLabs Text-to-Speech, modelo `eleven_multilingual_v2` | Una voz neutra en español. La clave va en la variable `ELEVENLABS_API_KEY`, nunca en el repo. Un archivo por escena: `voz/E1.mp3` … `voz/E7.mp3` |
| Montaje | ffmpeg | Corta la espera de Explorar, alinea cada escena con su audio y quema los subtítulos (`.srt`). |

Ajustes de voz sugeridos: `stability 0.45`, `similarity_boost 0.8`, `style 0.2`, velocidad normal. **Midan la duración de cada mp3 antes de montar:** la escena dura lo que su audio más 0,3 s, y si el total pasa de 90 s se recorta el texto, no se acelera la voz.

## 2. Preparación (antes de grabar)
1. Abrir `https://certaco.vercel.app/index.html?nudo=kennedy_manquehue`, esperar unos 8 s a que carguen el mapa y el JSON, y comprobar con una captura que se ve el mapa con colores.
2. Calentar la API: `POST https://certaco.vercel.app/api/analizar` con `{"lon":-70.5675,"lat":-33.4086,"radio_m":300}`. Hay caché por círculo, y así la demo de Explorar responde rápido. En frío tarda unos 66 s.
3. Cerrar cualquier otra pestaña, ocultar la barra de marcadores y usar zoom del navegador al 100 %.

## 3. Guion sincronizado (voz + pantalla)
Ritmo: unas 2,4 palabras por segundo, alrededor de 200 palabras en total. Los tiempos son objetivos; manda la duración real del audio.

| # | Tiempo | Voz (texto exacto para ElevenLabs) | Pantalla (acciones del agente) |
|---|---|---|---|
| E1 | 0–10 s | "Ocho y media de la mañana en Kennedy con Manquehue, Las Condes. Cruzar este nudo hacia el sur toma más del doble de lo normal." | Vista Kennedy, botón **Punta AM**, escenario **Actual**. Mover el reloj a **08:30** y hacer un zoom lento hacia el cruce. |
| E2 | 10–22 s | "No es una simulación. Son velocidades medidas en una semana de clases: Manquehue al sur cae al treinta y dos por ciento de su velocidad libre, justo cuando entran casi cinco mil alumnos de cinco colegios cercanos." | Clic en **Dato real** (arriba al centro). Reloj en 08:30, con Manquehue sur en rojo. Mantener 2 s quieto. |
| E3 | 22–34 s | "El problema es que la solución obvia mueve el taco. Si solo ponemos semáforos inteligentes, la demora sube seis por ciento y la fila se va a Manquehue norte." | Clic en **Simulación**. Elegir el escenario **Solo semáforos adaptativos + metering**: se ve la etiqueta "traslada". Clic en **Δ vs actual**. |
| E4 | 34–50 s | "CeroTaco es un gemelo digital que prueba medidas antes de construirlas, con la misma demanda, y verifica calle por calle que el taco no se traslade. Nuestra propuesta: semáforos que priorizan Manquehue con verde mínimo, una bahía escolar y entrada escalonada. Baja la demora entre cinco y diez por ciento, y treinta y cinco en la simulación auto por auto, sin trasladar el taco." | Elegir **Propuesta (misma demanda)** (etiqueta "no traslada"), luego **Propuesta + entrada escolar escalonada**. Mostrar los indicadores del panel (demora total, demora en calles vecinas). Clic en **Micro SUMO** y dejar 3 s de autos. |
| E5 | 50–72 s | "Y no solo sirve para Kennedy. Marcas cualquier cruce de Santiago y en un minuto el gemelo arma la red desde OpenStreetMap, simula el día completo, compara medidas y entrega costos, permisos y los datos que faltan." | Selector de nudo → **Explorar Santiago · cualquier cruce**. Clic en el mapa sobre Apoquindo × Manquehue Sur (−70,5675, −33,4086), radio **300 m** y **Generar análisis**. **Cortar la espera en el montaje.** Mostrar el resultado: sello, tabla de escenarios y las secciones **Costos** y **Permisos**. |
| E6 | 72–82 s | "Una obra vial grande cuesta millones de UF y años. Reprogramar un semáforo cuesta decenas de UF. CeroTaco te dice cuál conviene antes de gastar." | Hacer scroll lento por **Costos** y **Datos que faltan**. |
| E7 | 82–90 s | "CeroTaco: cero taco trasladado. Pruébalo en certaco punto vercel punto app." | Volver a Kennedy en **Ver nudo en 3D** y, al final, una placa con el logo y la URL `certaco.vercel.app` (2 s). |

**Subtítulos:** el mismo texto de la voz, partido en líneas de 42 caracteres como máximo.

## 4. Montaje
1. Grabar cada escena como un clip aparte (más fácil de repetir) o una toma continua marcando los tiempos de cada clic.
2. En E5, quitar la espera de la API; si se quiere mostrar que tarda, dejar 1 s de la barra "Analizando…".
3. Concatenar los clips, superponer los `voz/E*.mp3` en sus tiempos y quemar los subtítulos.
4. Revisar: duración ≤ 90 s, ninguna cifra distinta de la sección 5, audio sin cortes y texto legible en un celular.

## 5. Cifras permitidas (con fuente)
| Cifra | Tipo | Fuente |
|---|---|---|
| Manquehue sur al 32 % de su velocidad libre a las 08:30; cruce norte→sur 2,2 veces lo normal | Medido (Mapbox, lun–vie 5–9 oct 2026) | `evidence/HALLAZGOS.md`, `resultados/qc_oscar/calibracion.md` |
| 4.701 alumnos en 5 colegios a menos de 900 m ("casi cinco mil") | Dato (MINEDUC 2025) | `SUPUESTOS.md` |
| Solo semáforos: +6 % y traslada a Manquehue norte | Gemelo | `CLAUDE.md`, tabla de resultados |
| Propuesta −5 % y con escalonada −10 %, sin traslado | Gemelo calibrado | `docs/RECOMENDACION_COMUN.md` |
| −35 % en SUMO (auto por auto), sin traslado | Gemelo micro, 1 semilla | `sumo/salidas/kennedy_manquehue/comparacion_sumo.md` |
| Reprogramar 10–40 UF por controlador; obra de nudo ~UF 10 millones (Lo Ruiz) | Fuente externa | `configs/catalogo_medidas.yaml`, `docs/FICHA.md` |

**No decir:** "−32 % en Apoquindo" (ese resultado sale del ciclo supuesto, no del cruce), "calibrado con Mapbox" para Explorar, ni ninguna cifra de ahorro en pesos que no esté en `docs/FICHA.md`.
