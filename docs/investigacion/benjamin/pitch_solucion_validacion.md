# Pitch C6: parte de Benjamín, solución y validación (≈ 60 s)

Va después de Oscar (problema y evidencia) y antes de Matii (demo). Todas las cifras están en el repo y son del gemelo con demandas supuestas, sin conteos. Las fuentes están al final.

## Guion (lo que se dice)

> **1. La solución obvia traslada el taco.** Lo primero que probamos fue lo que haría cualquiera: semáforos inteligentes y control de acceso a Kennedy. El gemelo mostró que eso sube la demora 6 % y empuja la fila a Manquehue norte. Mueve el taco a otra calle, justo lo que pide evitar el desafío.
>
> **2. Nuestra propuesta ataca el cuello real.** Las velocidades observadas ubican el taco en Manquehue sur, en la punta escolar. Proponemos tres medidas. La primera es un semáforo adaptativo acotado en los dos cruces: le da prioridad a Manquehue, pero ninguna fase baja de 35 segundos de verde. La segunda es una bahía de detención para los colegios. La tercera, como complemento, es la entrada escalonada.
>
> **3. Lo validamos de cuatro formas, con la misma demanda.**
> - En el modelo macro calibrado, la demora baja 5 % y la fila de Manquehue sur pasa de 150 m a cero; con la entrada escalonada, la baja llega a 10 %.
> - En 10 réplicas Monte Carlo, mejora siempre.
> - En 36 escenarios de incertidumbre (más o menos tráfico, más o menos colegios), no traslada el taco en ninguno. La mediana de la ganancia es −42 %.
> - En la simulación auto por auto (SUMO), la demora baja 35 % y ninguna calle vecina empeora.
>
> **4. Es barata y no la decidimos nosotros a ojo.** La bahía cuesta unas 560 UF y lo demás es reprogramar semáforos. El gemelo además descartó para la mañana el ensanche y el control de acceso, que quedan para la tarde.
>
> **5. Y funciona en cualquier cruce de Santiago.** Con "Explorar" se marca un círculo y el gemelo arma el cruce desde OpenStreetMap, prueba las medidas y dice cuál conviene. En Apoquindo con Manquehue Sur, por ejemplo, no recomienda el semáforo adaptativo: recomienda reprogramar el ciclo a 60 s, que baja la demora 32 % sin trasladar el taco. Eso es un gemelo honesto: prueba antes de construir.

## Si el jurado pregunta
- **¿Por qué −5 % y no más?** Con la fila que hoy muestran las velocidades, el beneficio es chico pero seguro. Sube a −40 % u −85 % si la punta escolar o la salida a Manquehue son mayores (rango de robustez). Hay que presentarlo como rango, no como una cifra única.
- **¿Por qué SUMO da −35 % y el CTM −5 %?** En el micro hay detenciones escolares, peatones y cambios de pista: Manquehue sur descarga menos y hay más fila que aliviar. Son dos modelos independientes que coinciden en la dirección y en el no traslado.
- **¿Datos?** Las velocidades son observadas (Mapbox y TomTom, 5–11 oct 2026). No hay conteos de flujo: la demanda es supuesta, calibrada contra esas velocidades (`SUPUESTOS.md`).
- **¿Cómo prueban que no traslada?** Cada calle vecina se compara contra el actual. Falla si su demora sube más de 5 % (o 5 veh-h) o si su fila crece más de 50 m.
- **¿Explorar es confiable?** Es exploratorio: usa demanda por clase de vía y suma la espera en el semáforo (Webster), porque el modelo macro solo ve demora cuando el cruce se satura. Sirve para comparar medidas en un mismo cruce, no para dar cifras absolutas.

## Fuentes
- Kennedy, punta AM: tabla de `CLAUDE.md` y `docs/RECOMENDACION_COMUN.md`: actual 432 veh-h; solo semáforos 459 (+6 %, traslada); propuesta 412 (−5 %); escalonada 388 (−10 %).
- Monte Carlo: −0,3 % a −11 % en 10 réplicas (`resultados/kennedy_manquehue/`).
- Robustez: `resultados/robustez_o3.md` (36 puntos; no traslada en el 100 %, funciona en el 78 %, mediana −42 %).
- SUMO: `sumo/salidas/kennedy_manquehue/comparacion_sumo.md` (3.638 → 2.376 veh-h).
- Costos: `docs/investigacion/benjamin/costos_m6.md` (bahía 562 UF).
- Explorar, Apoquindo x Manquehue Sur: `visor/public/data/explorar/22b1f4bd2c.json` (actual 372 veh-h en el día, reprogramación a 60 s 253, −32 %, sin traslado).
