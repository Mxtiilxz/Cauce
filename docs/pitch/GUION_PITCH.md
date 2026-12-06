# Guion de pitch de CeroTaco: 3 integrantes, 2 versiones (60–90 s)

Reparto según lo que cada uno construyó:
- **Oscar:** introducción, historia y prueba de que el problema existe (evidencia medida).
- **Benjamín:** solución y validación (simulación, robustez, SUMO).
- **Matías López (Matii):** producto en vivo, para quién es y cierre.

Cifras y fuentes: `docs/pitch/GUIA_VIDEO_PITCH.md`, sección 5. Regla: lo medido se dice "medido" y lo simulado, "el gemelo".

---

## Versión A: juicio inicial, un juez en la mesa (≈ 80 s)
Tono de conversación con un cliente: se le habla de "usted" o por su nombre, se le muestra la pantalla de cerca y se dejan pausas para que pregunte. Hay que preguntarle algo, no solo contarle cosas.

**Oscar (≈ 25 s): problema y evidencia**
> "Buenos días. Le muestro algo que pasa todos los días hábiles a las ocho y media en Kennedy con Manquehue. *(señala "Dato real")* Esto no es una simulación: son velocidades medidas en una semana de clases. Manquehue hacia el sur cae al 32 % de su velocidad libre, y cruzar toma 2,2 veces lo normal. Coincide con la entrada de casi cinco mil alumnos de cinco colegios a menos de un kilómetro. Y la salida de Kennedy, que es lo primero que uno ensancharía, no tiene taco en la mañana. ¿Usted ha pasado por ahí a esa hora?"

**Benjamín (≈ 25 s): solución y validación**
> "Lo primero que probamos fue lo obvio: semáforos inteligentes. *(escenario "Solo semáforos")* El gemelo muestra que la demora sube 6 % y la fila se va a Manquehue norte: el taco se traslada. Nuestra propuesta prioriza Manquehue con un verde mínimo de 35 segundos, agrega una bahía escolar y entrada escalonada. Con la misma demanda baja entre 5 y 10 %, y 35 % en la simulación auto por auto. Y en 36 escenarios de incertidumbre no traslada el taco en ninguno."

**Matii (≈ 30 s): producto, cliente y cierre**
> "Y esto funciona en cualquier cruce. *(Explorar, clic en Apoquindo, "Generar")* Se marca un punto y en un minuto el gemelo arma la red desde OpenStreetMap, simula el día completo y entrega costos, permisos y qué datos faltan. Está pensado para direcciones de tránsito, la UOCT, las concesionarias y las consultoras de tránsito: reprogramar un semáforo cuesta decenas de UF, una obra de nudo cuesta millones. CeroTaco les dice qué conviene antes de gastar y les da el argumento para aprobarlo: el taco no se mueve a otra calle. ¿Qué cruce le gustaría probar?"

**Si el juez interrumpe:** responde quien tenga el tema (datos → Oscar, modelo → Benjamín, producto o negocio → Matii) y se retoma donde se quedó.

---

## Versión B: frente a un público (≈ 85 s)
Tono de escenario: frases cortas, una idea por frase, pausas después de cada cifra. La pantalla grande muestra la app; quien no habla maneja el computador.

**Oscar (≈ 30 s): historia y evidencia**
> "Son las ocho y media. Vas por Manquehue, en Las Condes, a dejar a tus hijos al colegio. *(pausa)* No avanzas. *(Dato real en pantalla)* Y no es una sensación. Medimos una semana completa de clases: Manquehue cae al 32 % de su velocidad. Cruzar toma más del doble. A esa misma hora entran casi cinco mil alumnos. *(pausa)* Y cuando la ciudad intenta arreglarlo, muchas veces el taco no desaparece: se cambia de calle."

**Benjamín (≈ 25 s): la trampa y la solución**
> "Lo comprobamos. Semáforos inteligentes, sin más: *(escenario "Solo semáforos")* la demora sube y la fila se va a la calle de al lado. Por eso construimos un gemelo digital que prueba cada medida con la misma demanda y revisa calle por calle que el taco no se traslade. Nuestra propuesta, semáforos que priorizan Manquehue, una bahía escolar y entrada escalonada, baja la demora sin mover el taco. En ningún escenario."

**Matii (≈ 30 s): demo y cierre**
> "Y lo pueden probar ustedes. *(Explorar)* Cualquier cruce de Santiago: un clic y el gemelo arma la red, simula el día completo y les dice qué medida conviene, cuánto cuesta y qué permiso necesita. *(pausa)* Una obra vial cuesta millones y tarda años. Reprogramar un semáforo cuesta decenas de UF. Antes de construir, pruébenlo. *(pausa)* CeroTaco: cero taco trasladado."

---

## Ensayo y riesgos
- Cronometrar cada parte: si pasa de 90 s, se recorta la de Benjamín (las cifras de robustez quedan para las preguntas).
- **Respaldo sin internet:** tener abierta antes la vista Kennedy y una pestaña con un Explorar ya generado (Apoquindo). Si la API demora, decir "aquí está uno ya calculado".
- **No decir:** "Explorar está calibrado con datos reales" ni "−32 % en Apoquindo" (ver `resultados/qc_oscar/explorar.md`). El botón "Abrir evidencia histórica" da 404 en producción: no hacer clic.
- **Preguntas probables:**
  - ¿Sin conteos? → "Velocidades medidas y demanda calibrada contra ellas; los conteos de la UOCT son el siguiente paso."
  - ¿Por qué −5 % y no más? → "Es lo que sostiene la evidencia; el rango de robustez llega a −42 % de mediana."
  - ¿Modelo de negocio? → "Estudio por cruce para municipios y consultoras; suscripción para la UOCT y las concesionarias." Es una propuesta del equipo, sin precios validados.
