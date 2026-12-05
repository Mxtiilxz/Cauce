# Gemelo digital de tránsito: qué es y qué decisiones de arquitectura tomar

Contexto: hackathon Infrafuturo, nudo Vespucio Norte con Ruta 5, replicable a Kennedy con Manquehue. Ya existe un simulador propio en Python (`python -m gemelo configs/<nudo>.yaml`, modelo CTM, no calibrado). Lo marcado como **[inferido]** es criterio propio, no dato de una fuente.

## 1. Qué es un gemelo digital

Un modelo de simulación pasa a ser gemelo digital cuando cumple tres cosas:

1. Representa un sistema físico concreto (este nudo, no "una autopista genérica").
2. Se alimenta de datos de ese sistema y se calibra contra ellos (conteos, velocidades, tiempos de viaje).
3. Sirve para probar decisiones antes de aplicarlas y comparar contra la situación actual.

La sincronización puede ser en tiempo real (datos en vivo, el modelo corre en paralelo a la realidad) o fuera de línea (datos históricos, escenarios "qué pasa si"). La norma ISO/IEC 30173:2023 define conceptos y terminología del gemelo digital, e ISO 23247 propone una arquitectura de referencia por capas (entidad física, captura de datos, núcleo del gemelo, usuario) pensada para manufactura pero aplicable como patrón. [inferido: para un hackathon basta el modo fuera de línea; el tiempo real no agrega evidencia al jurado y multiplica el riesgo.]

## 2. Arquitectura en capas

```
Datos  ->  Ingesta/limpieza  ->  Modelo (red + demanda + control)  ->  Motor de simulación
                                       ^                                      |
                                  Calibración  <------ métricas --------------+
                                                                              |
                                              Escenarios -> Comparación -> Visualización / reporte
```

| Capa | Pregunta de diseño | Lo que ya tienen |
|---|---|---|
| Datos | Qué fuentes, qué resolución temporal | Supuestos en YAML, sin conteos reales |
| Modelo de red | Geometría a mano o importada (OSM) | Celdas CTM definidas a mano en YAML |
| Demanda | Flujos por acceso/hora o matriz O-D | Flujos supuestos por acceso |
| Control | Semáforos, metering, peajes | ALINEA, max-pressure, incentivo tarifario |
| Motor | Macro, meso o micro | CTM macroscópico propio |
| Calibración | Contra qué métrica y con qué error aceptable | No hecha |
| Escenarios | Cómo se define y versiona un escenario | Un YAML por nudo, varios escenarios dentro |
| Salidas | Qué KPIs, qué formato | CSV, PNG, reporte HTML, Montecarlo |

## 3. Decisión principal: el motor de simulación

Nivel de detalle: **macro** (flujo como fluido, rápido, pocas variables, bueno para filas y demoras agregadas), **meso** (grupos de vehículos, asignación dinámica de rutas), **micro** (cada vehículo con seguimiento vehicular y cambio de pista, necesario para entrecruzamientos y ramales cortos).

| Motor | Tipo | Licencia / costo | A favor | En contra |
|---|---|---|---|---|
| Propio (CTM actual) | Macro | Libre, ya existe | Control total, corre en segundos, Montecarlo trivial, fácil de explicar | Sin validación externa, geometría a mano, no modela entrecruzamiento ni desvío de rutas |
| Eclipse SUMO | Micro (y meso) | EPL-2.0, gratis. `pip install eclipse-sumo`, v1.29.0 (03-12-2026) | Estándar abierto, importa OSM, API Python (TraCI/libsumo) para controlar semáforos y metering en cada paso, herramientas de calibración con detectores | Curva de aprendizaje, red OSM requiere limpieza, más lento que macro |
| UXsim | Macro/meso | MIT, `pip install uxsim` | Python puro, asignación dinámica de rutas (mide si el taco se traslada a otra calle), escala a ciudad en segundos | Menos detalle geométrico, comunidad pequeña |
| PTV Vissim | Micro | Comercial. Versión estudiante gratis pero limitada a 600 s de simulación, con marca de agua | Referencia en consultoría y en Chile, alto realismo | El límite de 600 s no alcanza para una punta AM; licencia completa costosa |
| Aimsun Next | Micro/meso/macro | Comercial. Edición estudiante gratis hasta 100 intersecciones y 200 km de pista, sin API | Híbrido meso-micro, usado por agencias | Sin API en edición estudiante, atado a un computador, poco reproducible para un jurado |
| MATSim | Agentes (planes diarios) | Abierto (Java) | Escala metropolitana, cambio de ruta/hora de salida por agente | Excesivo para un nudo; requiere población sintética |
| CityFlow | Micro simplificado | Abierto | Muy rápido, diseñado para aprendizaje por refuerzo en semáforos | Sin ramales ni metering realista, mantenimiento bajo |

Hallazgo de la literatura: una comparación 2025 de Vissim, SUMO y MATSim concluye que "ningún simulador es mejor en todos los casos"; SUMO y MATSim rinden mejor en tiempo de cómputo y memoria, Vissim en detalle fino.

## 4. Datos y calibración

Fuentes posibles para Santiago:
- UOCT / MTT: conteos y programaciones de semáforos, por solicitud formal (ChileAtiende "Solicitar información de tránsito"). [inferido: los plazos de una solicitud formal superan una hackathon.]
- Concesionarias (Vespucio Norte, Costanera Norte): flujos por pórtico TAG. No públicos en formato abierto. [inferido]
- Google/Waze: Green Light ya opera en Santiago con el MTT y la UOCT, usando datos de Maps y Waze; 10 intersecciones recibieron recomendaciones. Waze for Cities entrega datos a socios municipales, no a equipos externos. [inferido para el acceso]
- TomTom Traffic Index: velocidades agregadas por ciudad, útil como orden de magnitud.
- Conteo propio: video de 15 min en hora punta y conteo manual o con un detector abierto (p.ej. YOLO). [inferido: es la vía más realista de obtener un dato real en 48 h.]

Calibración mínima defendible [inferido]:
1. Elegir 2 o 3 KPIs observables (flujo en un acceso, largo de fila o tiempo de viaje en un tramo).
2. Ajustar capacidad, velocidad libre y demanda hasta que el escenario actual reproduzca esos valores.
3. Reportar el error (p.ej. GEH < 5 en conteos, criterio usual en microsimulación) y declarar todo lo no calibrado como supuesto.

En SUMO la herramienta `routeSampler` genera rutas que reproducen conteos de detectores, y el tutorial "HighwayDetector" muestra cómo pasar datos de loops a demanda.

## 5. Tiempo real vs fuera de línea

| | Fuera de línea | Tiempo real |
|---|---|---|
| Uso | Comparar escenarios, evaluación ex-ante | Operación, alertas, control adaptativo |
| Infraestructura | Script + archivos | Streaming (MQTT/Kafka), base de series de tiempo, motor corriendo continuo |
| Datos | Históricos o supuestos | Feed en vivo con acceso garantizado |
| Riesgo hackathon | Bajo | Alto, sin feed real accesible |

[inferido] Recomendación: fuera de línea, con una arquitectura que deje el punto de enchufe para datos en vivo (un módulo `ingesta` con interfaz común) y mencionarlo como fase 2 en la ficha.

## 6. Visualización y producto

- Reporte estático HTML (lo que ya existe): reproducible, se abre sin servidor.
- Tablero interactivo: Streamlit o Dash en Python, con selector de nudo y escenario y deslizadores de parámetros (demanda, tasa de metering, tarifa). [inferido: es el salto de mayor impacto visual por hora de trabajo.]
- Mapa: Folium/Leaflet o deck.gl/kepler.gl sobre OSM, coloreando tramos por densidad o demora.
- Animación micro: sumo-gui si se usa SUMO, grabado en video para la presentación.

## 7. Despliegue y reproducibilidad

- Repositorio Git con `requirements.txt` fijado, un YAML por nudo y por escenario, semilla aleatoria fija.
- Dockerfile de una línea de comando para que el jurado corra todo igual.
- Opcional: Streamlit Community Cloud o Hugging Face Spaces para una URL pública sin servidor propio.
- Pruebas mínimas: que cada config corra y que la conservación de vehículos se cumpla (entran = salen + en red).

## 8. Recomendación para el equipo

[inferido, basado en lo anterior]

1. Mantener el CTM propio como núcleo: rápido, ya mide filas, demoras, viajes completados y pendientes, y corre Montecarlo.
2. Agregar una validación cruzada en SUMO solo del nudo Vespucio Norte con Ruta 5 (red desde OSM, misma demanda, mismo metering vía TraCI). Si ambos motores dan la misma dirección de mejora, el argumento ante el jurado se refuerza mucho.
3. Si el tiempo alcanza, usar UXsim o la asignación de SUMO para mostrar que la demanda no se desvía a calles paralelas (la pregunta central del track).
4. Conseguir al menos un dato real (conteo por video) para calibrar el escenario actual y reportar el error.
5. Envolver todo en un tablero Streamlit con selector de nudo y escenario, y un Dockerfile.
6. Descartar Vissim y Aimsun: las versiones gratuitas no permiten simular una punta completa o no traen API, y no son reproducibles por terceros.

## Fuentes

- [Eclipse SUMO en MOSAIC: licencia EPL-2.0, TraCI y libsumo](https://eclipse.dev/mosaic/docs/simulators/traffic_simulator_sumo)
- [SUMO Download: v1.29.0 e instalación por pip](https://sumo.dlr.de/Download)
- [SUMO tutorial HighwayDetector](https://sumo.dlr.de/userdoc/Tutorials/HighwayDetector.html)
- [UXsim (GitHub)](https://github.com/toruseo/UXsim) y [artículo técnico](https://arxiv.org/pdf/2309.17114)
- [PTV Vissim Student Version](https://www.ptvgroup.com/en/products/ptv-vissim/student-version)
- [Aimsun Next Student Edition](https://www.aimsun.com/academic/student-edition/)
- [Comparación Vissim, SUMO y MATSim (MDPI, 2025)](https://www.mdpi.com/2673-7590/5/4/201)
- [CityFlow (arXiv 1905.05217)](https://arxiv.org/abs/1905.05217)
- [Overview of Agent-based Traffic Simulators (arXiv 2102.07505)](https://arxiv.org/pdf/2102.07505)
- [ISO/IEC 30173:2023 (vista previa)](https://webstore.ansi.org/preview-pages/ISO/preview_ISO+IEC+30173-2023.pdf)
- [ISO 23247 aplicado (arXiv 2508.14580)](https://arxiv.org/pdf/2508.14580)
- [Proyecto Green Light en Santiago (Google)](https://blog.google/intl/es-419/actualizaciones-de-producto/informacion/proyecto-green-light-inteligencia-artificial-al-servicio-del-trafico-y-el-medio-ambiente-de-santiago-de-chile/)
- [ChileAtiende: Solicitar información de tránsito](https://chileatiende.gob.cl/fichas/23628-solicitar-informacion-de-transito)
- [TomTom Traffic Index Santiago](https://www.tomtom.com/traffic-index/city/santiago/)
