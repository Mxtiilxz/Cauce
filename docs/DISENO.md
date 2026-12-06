# Diseño del visor (CeroTaco)

Gemelo (`visor/`) y evidencia histórica (`evidence/viewer/`) comparten un mismo sistema visual. Lo único que cambia entre ellos es el modo.

## Sistema compartido
- Las superficies, la tipografía (Inter), los radios, los botones y las tablas son iguales en ambos. El objetivo es que se sientan como un solo producto (consistencia interna, ley de semejanza de Gestalt).
- Ambos usan una sola escala de congestión: velocidad / velocidad libre con cortes 0,8, 0,6 y 0,4 (Fluido, Moderado, Lento, Congestionado). El gemelo convierte la densidad CTM a esa misma razón. Así un color significa lo mismo en los dos.
- "Fluido" es verde: se lee como funcionamiento deseado. El gris queda reservado para calles sin modelo o sin dato, para que no parezca un error.

## Distinguir simulación de dato real
- Una etiqueta de modo con un acento propio. SIMULACIÓN es violeta y DATO REAL es cian. Ninguno de los dos acentos compite con la escala de congestión.
- La etiqueta aparece en el encabezado, la leyenda, los tooltips y el botón de cambio de vista. Siempre se sabe qué se está mirando (visibilidad del estado del sistema, Nielsen).
- El lima es solo de marca (logo y botón reproducir). No se usa para datos.

## Jerarquía del gemelo
1. El escenario se elige en tarjetas que ya muestran su resultado (Δ demora y si traslada o no el taco). Se puede comparar sin hacer clic (reconocer antes que recordar).
2. El veredicto de no traslado va arriba, en verde o rojo.
3. Después vienen los indicadores, la curva del sistema y la tabla gemelo vs real.
- El modo "Δ vs actual" colorea por diferencia con la misma demanda: verde mejora, rojo empeora.
- En 3D, la altura es la densidad (muro del taco). La inclinación aporta un dato nuevo y no es solo ángulo.
- Macro y micro se distinguen así: corredores CTM coloreados, y la zona micro SUMO en un círculo violeta con vehículos individuales.

## Rendimiento
- La animación se actualiza a 12 cuadros/s en macro y a 24 cuadros/s en micro (10x/30x), no a 60, porque cada cuadro vuelve a dibujar el panel.
- Los autos SUMO se calculan solo dentro de su ventana de tiempo y con zoom ≥ 14,75. Como cajas 3D aparecen solo de cerca (zoom ≥ 16 e inclinado); si no, son puntos.
- El muro del taco solo se dibuja con la vista inclinada.
