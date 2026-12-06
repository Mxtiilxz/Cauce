# CeroTaco: cero taco trasladado

Dec 5, 2026 · @Matias Lopez

CeroTaco baja la demora total en Av. Presidente Kennedy con Av. Manquehue Norte de 522 a 333 veh-h (-36%) con la misma demanda, sin trasladar la fila a Manquehue. Hackathon Infrafuturo, track Digital Twins para movilidad urbana, patrocinio Patagonia.

## Problema

En punta, las filas del nudo Kennedy con Manquehue Norte bloquean la intersección y se propagan a la red vecina. Mejorar solo los semáforos no basta: la simulación muestra que traslada la fila a otra calle.

## Propuesta

1. Semáforos inteligentes en Manquehue, coordinados según el largo de cola.
2. Semáforo de acceso a Kennedy que dosifica la entrada.
3. Salida a Manquehue ampliada a 2 pistas.
4. Bahía escolar para que la detención de buses y apoderados no ocupe pista.

Opcional: entrada escolar escalonada.

## Gemelo digital

Microsimulación del nudo y sus calles vecinas que compara el escenario actual con la propuesta bajo la misma demanda. La red y la demanda se cargan por configuración, por lo que el modelo se replica en otros nudos; Vespucio Norte se usó como caso de referencia.

## Resultados

| Escenario | Demora total (veh-h) | Variación | Demora en Manquehue (veh-h) | Fila máx. Manquehue acceso norte (m) | Viajes completados en punta | Pendientes en punta |
| --- | --- | --- | --- | --- | --- | --- |
| Actual | 522 | — | 70 | 300 | 19.950 | 165 |
| Solo semáforos | 461 | -12% | 110 (traslada) | 450 | 19.962 | 153 |
| CeroTaco | 333 | -36% | 0 | 0 | 19.937 | 178 |
| CeroTaco + entrada escolar escalonada | 317 | -39% | 0 | 0 | 19.937 | 178 |

Misma demanda en todos los escenarios: 20.115 viajes, todos completados al cierre (09:30). CeroTaco deja unos 13 viajes más pendientes en punta porque el semáforo de acceso retiene vehículos donde hay espacio; la demora total igual baja 36%. Modelo macroscópico con geometría y demanda supuestas, ver SUPUESTOS.md del repositorio.

## Costos, permisos e incentivos

| Medida | Costo referencial | Permiso y actor |
| --- | --- | --- |
| Semáforos inteligentes en Manquehue | 10 a 40 UF por controlador reprogramado; \~CLP 5 MM si se reemplaza ([La Tercera](https://www.latercera.com/investigacion-y-datos/noticia/como-una-sola-empresa-obtuvo-luz-verde-para-dominar-el-mercado-de-los-semaforos-en-chile/2L4LN4EJW5GADLGAXF4TYV3ERM/)) | UOCT y Dirección de Tránsito municipal \[supuesto: Las Condes o Vitacura\] |
| Semáforo de acceso a Kennedy | \[Supuesto\] CLP 60 a 120 MM | MOP, Dirección General de Concesiones, con Costanera Norte \[supuesto, verificar\] |
| Salida a Manquehue a 2 pistas | \[X\] | MOP si el ramal es concesionado; si no, municipio y SERVIU \[supuesto\] |
| Bahía escolar | \[X\] | Municipio y SERVIU \[supuesto\] |
| Entrada escolar escalonada | Sin costo de obra | Colegios y municipio |

Incentivo para la concesión: CeroTaco no reduce los viajes completados, así que no le quita tránsito pagado. Una obra dentro de la faja concesionada se paga con convenio compensado por plazo o pago ([DS 900, art. 19](https://iura.cl/dto-900-mop/19)); proponemos que el convenio premie el nivel de servicio \[idea del equipo\]. Piloto sugerido: semáforos de Manquehue, sin tocar el contrato.

## Criterios de evaluación

| Criterio | Peso | Cómo lo cubre CeroTaco |
| --- | --- | --- |
| Impacto | 35 | -36% de demora total sin traslado de fila |
| Creatividad | 25 | Combina gestión semafórica, geometría y medidas escolares |
| Funcionalidad | 25 | Gemelo reproducible y configurable por nudo |
| Complejidad | 15 | Mide el nudo y la red vecina para detectar traslados |

Equipo: Oscar Pichuman, Benjamín Buzeta, Matías López. \[PENDIENTE: enlace al repositorio\]
