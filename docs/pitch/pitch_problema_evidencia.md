# Pitch C6: parte de Oscar, problema y evidencia (≈ 60 s)

Abre el pitch. Va antes de Benjamín (solución y validación) y de Matii (demo). **Todas las cifras de este tramo son observadas, no simuladas**:
velocidades típicas Mapbox, promedio lun–vie de la semana escolar 5–9 oct 2026, franjas de 15 min (`evidence/`, `evidence/HALLAZGOS.md`), y matrícula MINEDUC 2025.

## Guion (lo que se dice)

> **1. El lugar.** Kennedy con Manquehue, en Las Condes: autopista concesionada arriba, una avenida con cinco colegios abajo.
>
> **2. Cifra 1: a las 8:30, Manquehue hacia el sur va al 32 % de su velocidad libre.** Cruzar el nudo de norte a sur toma 2,2 veces lo normal. No es una simulación: son velocidades GPS medidas de una semana de clases. Y en la tarde se repite: 39 % a las 17:00.
>
> **3. Cifra 2: el taco coincide con la entrada de 4.701 alumnos de cinco colegios a menos de 900 m del nudo** (MINEDUC 2025). Los apoderados bajan por Manquehue y se detienen en doble fila: el cuello es escolar.
>
> **4. Cifra 3: la salida de Kennedy hacia Manquehue NO tiene taco en la mañana: va entre 64 y 78 % de su velocidad libre.** La solución obvia, ensanchar esa salida, ataca un cuello que la mañana no tiene. Y si solo ponemos semáforos inteligentes, el taco se muda a otra calle. Por eso necesitamos un gemelo digital: para probar antes de construir y para mostrar que el taco no se traslada.
>
> *(Pasa a Benjamín.)*

## Qué mostrar en pantalla (https://certaco.vercel.app/)
1. `capturas/kennedy_am.png`: Kennedy × Manquehue, punta AM, reloj en 08:30 (captura de producción, 6 dic 06:00).
2. **Vista "Dato real"** (botón arriba al centro), reloj en 08:30: Manquehue sur en rojo. Es la captura clave de este tramo y **falta sacarla a mano**:
   abrir `https://certaco.vercel.app/index.html?nudo=kennedy_manquehue`, clic en "Dato real", arrastrar el reloj a 08:30 y capturar la pantalla. Guardar como `capturas/kennedy_dato_real_0830.png`.
3. Opcional: la misma vista a las 17:00 (39 %).

**No usar** el botón "Abrir evidencia histórica completa": en producción da 404 (`/evidencia/index.html`, ver abajo). Tampoco el respaldo de GitHub Pages: da 404 (Pages no está activado, M2).

## Si el jurado pregunta
- **¿De dónde salen las velocidades?** Mapbox Directions con tráfico típico (patrón histórico por día y hora), tramo por tramo, con TomTom como segunda fuente. Son velocidades, no conteos: muestran dónde hay taco, pero no cuántos autos hay.
- **¿Por qué la semana del 5 al 11 de octubre?** Es una semana escolar normal, sin feriados.
- **¿Y la demanda?** No hay conteos públicos por ramal: la demanda es supuesta y se calibró hasta que el gemelo pone el taco donde lo muestran las velocidades (`resultados/qc_oscar/calibracion.md`).

## Cuidado con el cierre de Benjamín (punto 5 de su guion)
Su guion dice que en Apoquindo × Manquehue Sur Explorar recomienda reprogramar a 60 s y que la demora baja 32 %. La cifra es real del gemelo, pero
**sale ≈ −32 % en los 3 cruces que probé** (Apoquindo, Providencia, Irarrázaval): refleja el ciclo supuesto de 100 s, no el cruce. Además, hoy Explorar
**no usa Mapbox en producción** (responde 401). Sugerencia de frase: "con la demanda estimada, el gemelo recomienda reprogramar el ciclo". Detalle en `resultados/qc_oscar/explorar.md`.

## Fuentes
- 32 % a las 08:30, ×2,2, 39 % a las 17:00, 52 % en Kennedy, salida a 64–78 %: `evidence/HALLAZGOS.md`, `resultados/qc_oscar/calibracion.md`, `docs/FICHA.md`.
- 4.701 alumnos en 5 colegios: MINEDUC, Directorio Oficial EE 2025 (`evidence/data/colegios_case2.csv`, `SUPUESTOS.md`).
