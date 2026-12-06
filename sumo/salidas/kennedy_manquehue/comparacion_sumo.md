# SUMO kennedy_manquehue: actual vs propuesta vs propuesta_robusta vs propuesta_mqn8 vs propuesta_mqn12 vs propuesta_mqn16

| KPI | actual | propuesta | propuesta_robusta | propuesta_mqn8 | propuesta_mqn12 | propuesta_mqn16 |
|---|---|---|---|---|---|---|
| cargados | 21812 | 21812 | 21812 | 21812 | 21812 | 21812 |
| completados_fin_punta | 19072 | 19902 | 19996 | 19983 | 19735 | 19622 |
| pendientes_fin_punta | 2740 | 1910 | 1816 | 1829 | 2077 | 2190 |
| pendientes_fin_simulacion | 630 | 41 | 293 | 285 | 381 | 405 |
| demora_red_vehh | 1475 | 1621 | 1432 | 1363 | 1372 | 1368 |
| demora_origen_vehh | 3838 | 3122 | 2841 | 2890 | 3210 | 3049 |
| demora_total_vehh | 5313 | 4743 | 4273 | 4253 | 4582 | 4417 |
| veh_h_en_sistema | 6746 | 5831 | 5559 | 5479 | 5982 | 5866 |

Demora por enlace y origen (veh-h) y fila máx (m):

| Elemento | aledaña | actual | propuesta | propuesta_robusta | propuesta_mqn8 | propuesta_mqn12 | propuesta_mqn16 |
|---|---|---|---|---|---|---|---|
| K_up | no | 580.0 / 1500 m | 628.0 / 1500 m | 633.1 / 1500 m | 637.6 / 1500 m | 640.2 / 1497 m | 640.0 / 1500 m |
| K_mid | no | 5.9 / 0 m | 5.8 / 0 m | 6.0 / 0 m | 6.0 / 0 m | 5.8 / 0 m | 6.0 / 0 m |
| K_dn | no | 4.8 / 0 m | 5.0 / 0 m | 5.1 / 0 m | 5.1 / 0 m | 5.0 / 0 m | 5.1 / 0 m |
| R_off | no | 128.0 / 300 m | 128.8 / 178 m | 133.2 / 300 m | 133.1 / 300 m | 134.9 / 300 m | 135.4 / 300 m |
| R_on | no | 2.9 / 0 m | 3.2 / 0 m | 3.3 / 0 m | 3.4 / 0 m | 3.3 / 0 m | 3.4 / 0 m |
| MQS_up | sí | 546.0 / 600 m | 371.2 / 600 m | 384.6 / 600 m | 384.4 / 600 m | 406.1 / 600 m | 416.6 / 600 m |
| MQS_mid | sí | 147.4 / 154 m | 103.6 / 153 m | 99.7 / 153 m | 101.2 / 153 m | 109.3 / 148 m | 113.7 / 148 m |
| MQS_out | sí | 4.2 / 0 m | 3.7 / 0 m | 3.8 / 0 m | 3.8 / 0 m | 3.8 / 0 m | 3.8 / 0 m |
| MQN_up | sí | 65.8 / 600 m | 335.6 / 600 m | 156.9 / 377 m | 81.1 / 304 m | 55.1 / 305 m | 41.7 / 304 m |
| MQN_mid | sí | 30.8 / 104 m | 17.8 / 90 m | 20.4 / 97 m | 21.7 / 104 m | 24.2 / 104 m | 25.7 / 111 m |
| MQN_out | sí | 9.5 / 438 m | 8.8 / 399 m | 8.5 / 395 m | 8.7 / 400 m | 8.4 / 396 m | 8.4 / 385 m |
| AC_colegio | sí | 149.6 | 55.7 | 64.9 | 67.7 | 73.9 | 72.5 |
| AC_edificios | sí | 1.7 | 0.5 | 0.0 | 0.0 | 0.0 | 0.0 |
| O_ESC | sí | 709.7 | 338.5 | 382.7 | 386.9 | 432.5 | 443.2 |
| O_K | no | 831.3 | 1706.7 | 1241.5 | 1271.5 | 1401.6 | 1200.2 |
| O_MQN | sí | 0.2 | 2.7 | 0.2 | 0.2 | 0.2 | 0.2 |
| O_MQS | sí | 2145.1 | 1018.2 | 1151.2 | 1164.0 | 1301.4 | 1333.3 |

**propuesta**: delta demora total -10.7 %; traslada taco a: MQN_up.

**propuesta_robusta**: delta demora total -19.6 %; traslada taco a: MQN_up.

**propuesta_mqn8**: delta demora total -20.0 %; traslada taco a: MQN_up.

**propuesta_mqn12**: delta demora total -13.8 %; no traslada taco.

**propuesta_mqn16**: delta demora total -16.9 %; no traslada taco.
