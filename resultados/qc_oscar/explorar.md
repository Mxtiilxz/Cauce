# QC de "Explorar Santiago" con datos reales (Oscar, 6 dic 2026 ~06:00)

Corrí `POST https://certaco.vercel.app/api/analizar` (radio 300 m) en 3 de los 5 círculos precalculados
y comparé lo que el gemelo da por acceso con la evidencia observada (`evidence/`, Mapbox/TomTom, 5–11 oct 2026).

| Círculo | Estado | Duración | Actual (veh-h/día) | Propuesta adaptativa | Reprogramación (ciclo 60 s) | Recomienda |
|---|---|---|---|---|---|---|
| Apoquindo x Manquehue Sur (Las Condes) | ok | 66 s | 371,9 | 400,0 (+7,6 %) | 253,0 (−32,0 %) | reprogramación |
| Providencia x Pedro de Valdivia (Providencia) | ok | 102 s | 265,5 | 263,8 (−0,6 %) | 178,7 (−32,7 %) | reprogramación |
| Irarrázaval x Pedro de Valdivia (Ñuñoa) | ok | 108 s | 294,5 | 304,2 (+3,3 %) | 199,4 (−32,3 %) | reprogramación |

Producción da las mismas cifras que `visor/public/data/explorar/*.json`: la demo es reproducible. Todas pasan la prueba de no traslado.

## 1. El gemelo de Explorar no está usando velocidades Mapbox (bloqueante para el pitch)

- En los 3 círculos, `resumen.evidencia` = `{"estado": "error", "detalle": "HTTP Error 401: Unauthorized", "accesos": []}`.
  El `MAPBOX_TOKEN` de Vercel no es válido (vencido, revocado o con restricción de URL).
- Los precalculados del repo dicen `"estado": "sin_token"`: se generaron sin token.
- Por eso la demanda de los 3 cruces es **por clase de vía** (primary 600 y secondary 450 veh/h/pista), no la que despeja
  `gemelo/evidencia_cruce.py`. No hay "velocidades Mapbox del gemelo" que comparar.
- **Acción (Matii, antes de las 11:00):** cargar un token válido en Vercel (Settings → Environment Variables,
  `MAPBOX_TOKEN`, sin restricción de URL o con `certaco.vercel.app` permitido), redeploy, y volver a correr
  `python scripts/precalcular_explorar.py` con el token en `.env`. Mientras tanto, **no decir en el pitch que Explorar se calibra con Mapbox**.

## 2. Qué da el gemelo por acceso (punta 08:00, escenario actual)

El CTM no satura ningún acceso: densidad 12,0 veh/km/pista en primary y 9,0 en secondary, idénticas en los 3 cruces;
velocidad CTM = 50 km/h (100 %) y fila 0 m en todos. Toda la demora es la espera de Webster en el semáforo.
Reconstruí a mano esa espera (ciclo 100 s, perdido 10 s, splits 0,57/0,43, s = 1.800) para pasarla a velocidad equivalente del acceso:

| Cruce | Acceso | q (veh/h) | x | Espera (s/veh) | v equivalente | % de la libre (50) |
|---|---|---|---|---|---|---|
| Apoquindo | E1 Apoquindo | 1.800 | 0,65 | 18 | 27 km/h | 54 % |
| Apoquindo | E2 Manquehue Sur | 900 | 0,65 | 25 | 22 km/h | 43 % |
| Apoquindo | E3 Apoquindo | 1.800 | 0,65 | 18 | 29 km/h | 57 % |
| Apoquindo | E4 Manquehue (desde el norte) | 1.140 | 0,82 | 27 | 23 km/h | 46 % |
| Providencia | E2 Pedro de Valdivia | 900 | 0,65 | 25 | 26 km/h | 53 % |
| Providencia | E3 Nueva Providencia | 1.800 | 0,65 | 18 | 27 km/h | 54 % |
| Providencia | E4 Pedro de Valdivia | 1.140 | 0,82 | 27 | 18 km/h | 36 % |
| Irarrázaval | E1 Pedro de Valdivia | 900 | 0,65 | 25 | 21 km/h | 42 % |
| Irarrázaval | E2 Irarrázaval | 1.200 | 0,65 | 18 | 23 km/h | 47 % |
| Irarrázaval | E3 Pedro de Valdivia | 900 | 0,65 | 25 | 24 km/h | 49 % |
| Irarrázaval | E4 Irarrázaval | 1.200 | 0,65 | 18 | 30 km/h | 60 % |

## 3. Comparación con mi evidencia

Mi evidencia cubre Kennedy x Manquehue (caso 2, lat −33,390 a −33,406) y Vespucio x Ruta 5 (caso 1).
**Ninguno de los 3 cruces cae dentro**: el más cercano, Apoquindo x Manquehue, está ~300 m al sur del borde del caso 2.
Sin token Mapbox/TomTom en este equipo no pude bajar velocidades nuevas de esos cruces. Lo único comparable es la misma
avenida unos 1–1,5 km al norte, por lo que se usa solo como orden de magnitud:

| | Gemelo Explorar (Apoquindo, E4 Manquehue desde el norte, 08:00) | Observado (Manquehue hacia el sur junto a Kennedy, 08:30) |
|---|---|---|
| Velocidad | 23 km/h equivalente (CTM a 50 km/h + espera Webster) | 14–17 km/h (libre 51–59) |
| Fracción de la libre | 46 % | 27–32 % |
| Índice de tiempo de viaje | ≈ 2,2 | 2,18 (`evidence/HALLAZGOS.md`) |
| Fila | 0 m (x = 0,82, no satura) | Hay fila: el mínimo de Manquehue sur está a 08:30 (O3) |

Lectura: el orden de magnitud de la demora por vehículo calza, pero el gemelo **no forma fila** y lo observado sí. Con demanda por
clase de vía, Explorar subestima la congestión de los ejes cargados y no puede mostrar traslado (ningún acceso llega a x = 1).

## 4. Otros hallazgos (para Matii y Benjamín)

1. **El −32 % de la reprogramación es el mismo en los 3 cruces (−32,0, −32,7, −32,3 %)** porque sale de la fórmula, no del cruce:
   con x < 1 la espera uniforme de Webster es casi proporcional al ciclo, y bajar de 100 a 60 s la baja ~1/3. El término aleatorio
   de Webster y el tiempo perdido por ciclo (que castigan los ciclos cortos) no se modelan. Presentarlo como "con la demanda supuesta",
   no como resultado del cruce. Sugerencia: si hay tiempo, probar con `x` despejado de Mapbox (punto 1) antes de mostrarlo.
2. **Demora en calles aledañas casi igual en los 3 cruces** (actual 159,2 / 159,1 / 152,7; propuesta 127,8 / 127,8 / 122,7;
   reprogramación 104,6 / 104,6 / 100,5 veh-h): consecuencia de la demanda por clase de vía con los mismos factores horarios.
   Un jurado que pruebe dos cruces lo nota.
3. **Ficha de Apoquindo lista el semáforo adaptativo y la bahía escolar** entre las medidas, aunque el adaptativo empeora (+7,6 %)
   y "propuesta + bahía escolar" da lo mismo que la propuesta (400,0). La ficha debería mostrar solo la medida recomendada y marcar las otras como probadas sin beneficio.
4. **Providencia x Pedro de Valdivia tiene 3 accesos** (falta E1, Providencia es de un sentido en el par Providencia/Nueva Providencia): bien detectado por `red_osm`.
5. El CTM pone exactamente la misma densidad a las 17:30 que a las 08:00 en los accesos principales (11,9 vs 12,0): el perfil 24 h
   genérico no distingue punta AM de PM en estos cruces.

6. **Fuera de Explorar, pero afecta la demo:** en producción `https://certaco.vercel.app/evidencia/index.html?caso=case2` da 404,
   así que el botón "Abrir evidencia histórica completa" (M3) está roto. `visor/scripts/copiar_evidencia.mjs` copia el visor a
   `visor/public/evidencia/` en `prebuild`, pero esa carpeta no llega a lo que sirve Vercel desde PR #39. No lo toqué porque es la forma de
   servir el visor (Matii). El respaldo de GitHub Pages (`mxtiilxz.github.io/cerotaco/`) también da 404.

## Cómo se reprodujo
```bash
curl -s -X POST https://certaco.vercel.app/api/analizar -H 'Content-Type: application/json' \
  -d '{"lon":-70.5675,"lat":-33.4086,"radio_m":300}'    # Apoquindo; Providencia -70.6116,-33.4253; Irarrázaval -70.6058,-33.4545
```
Velocidades del gemelo: densidad `visor.escenarios.actual.dens[E*_in]` a t = 480 min con diagrama triangular (libre 50 km/h,
onda 20 km/h, kj 140); espera con el término uniforme de Webster (`gemelo/espera_semaforo.py`), reconstruida fuera del código.
