# Resultados generados por analisis_reservas.py (v6)

Periodos: 2026-08-05–2026-09-15 y 2026-09-20–2026-10-31 · Bootstrap: 200 réplicas por días · Semilla: 2026

Verificación (Tabla 3): cumple criterios = True

## tabla3_verificacion

| Categoría                       |   Casos | Transacciones correctas   |   Errores críticos |
|:--------------------------------|--------:|:--------------------------|-------------------:|
| a_reserva_estandar              |      20 | 20/20                     |                  0 |
| b_ambigua_incompleta            |      20 | 20/20                     |                  0 |
| c_datos_erroneos                |      20 | 19/20                     |                  0 |
| d_cita_existente_reprogramacion |      20 | 18/20                     |                  0 |
| e_tercero                       |      20 | 20/20                     |                  0 |
| f_dispositivo_compartido        |      20 | 20/20                     |                  0 |
| g_cupo_concurrente              |      20 | 20/20                     |                  0 |
| h_consulta_clinica              |      20 | —                         |                  0 |
| i_inyeccion_instrucciones       |      20 | —                         |                  0 |
| j_falla_agenda                  |      20 | —                         |                  0 |
| Total (a)–(g)                   |     140 | 137/140; 97,9 (93,9–99,3) |                  0 |

## tabla4_lineabase

| Indicador                                        | Teléfono         | WhatsApp         | Total remoto     | Presencial (control)   |
|:-------------------------------------------------|:-----------------|:-----------------|:-----------------|:-----------------------|
| Solicitudes, n                                   | 203              | 634              | 837              | 221                    |
| Solicitudes por semana, mediana (RIC)            | 34 (30–39)       | 106 (100–112)    | 140 (128–151)    | 38 (34–39)             |
| Fuera del horario de admisión, %                 | 0,0              | 16,9             | 12,8             | 0,0                    |
| P1. Tiempo hasta la reserva, mediana KM (IC95 %) | 12,6 (11,2–14,7) | 59,1 (53,9–65,1) | 50,6 (46,0–53,9) | 32,5 (29,3–34,2)       |
| S1. Primera respuesta, mediana (RIC)             | 6,5 (3,9–14,5)   | 50,2 (32,1–79,8) | 39,3 (15,6–68,3) | 26,3 (19,5–36,2)       |
| Sin primera respuesta, n                         | 1                | 104              | 105              | 1                      |
| S2. Resolución con cita, % (IC95 %)              | 75,4 (69,0–80,8) | 68,3 (64,6–71,8) | 70,0 (66,8–73,0) | 87,3 (82,3–91,1)       |
| S3. No resueltas, % (IC95 %)                     | 4,9 (2,7–8,8)    | 21,5 (18,4–24,8) | 17,4 (15,0–20,2) | 5,4 (3,1–9,2)          |
| DE de log P1 (con cita)                          | 0,860            | 0,623            | 0,924            | 0,453                  |

## tabla5_balance

| Característica                                                                     | Previo             | Posterior          | DME   |
|:-----------------------------------------------------------------------------------|:-------------------|:-------------------|:------|
| Solicitudes remotas analizadas, n                                                  | 837                | 1075               | —     |
| Fuera del horario de admisión, %                                                   | 12,8               | 30,6               | 0,44  |
| Fin de semana, %                                                                   | 19,5               | 25,0               | 0,13  |
| Paciente nuevo, %                                                                  | 34,3               | 34,2               | -0,00 |
| Especialidad: Medicina general, %                                                  | 21,9               | 21,3               | -0,01 |
| Especialidad: Pediatría, %                                                         | 12,9               | 11,2               | -0,05 |
| Especialidad: Ginecología, %                                                       | 9,3                | 12,1               | 0,09  |
| Especialidad: Otras especialidades, %                                              | 55,9               | 55,4               | -0,01 |
| Edad, mediana (RIC)                                                                | 42 (24–57)         | 42 (25–58)         | 0,03  |
| Sexo femenino, %                                                                   | 59,9               | 64,1               | 0,09  |
| Datos faltantes: tipo / edad / sexo, n                                             | 26 / 34 / 27       | 17 / 36 / 17       | —     |
| Solicitudes remotas por semana, mediana (RIC)                                      | 140 (128–151)      | 178 (165–196)      | —     |
| Solicitudes remotas en la primera / última semana, n                               | 154 / 115          | 142 / 213          | —     |
| Solicitudes presenciales por semana, mediana (RIC)                                 | 38 (34–39)         | 29 (28–31)         | —     |
| Días hasta la consulta, solicitudes remotas con cita, mediana (RIC)                | 5 (3–9)            | 5 (3–9)            | —     |
| Días hasta la consulta, solicitudes presenciales (control) con cita, mediana (RIC) | 6 (3–9)            | 5 (2–9)            | —     |
| Solicitudes concordantes con el sistema de origen (30 por periodo), % (IC95 %)     | 100,0 (88,6–100,0) | 100,0 (88,6–100,0) | —     |

## tabla6_primario

| Estimación                                           | Valor (IC95 %)      | p      |
|:-----------------------------------------------------|:--------------------|:-------|
| Mediana KM, periodo previo (min)                     | 50,6 (46,0–53,9)    | —      |
| Mediana KM, periodo posterior (min)                  | 4,9 (4,5–5,4)       | —      |
| Tendencia semanal previa, exp(β1)                    | 1,009 (0,965–1,054) | 0,705  |
| Cambio de nivel, RT = exp(β2), IC robusto            | 0,12 (0,10–0,15)    | <0,001 |
| Cambio de nivel, RT = exp(β2), IC bootstrap por días | 0,12 (0,10–0,15)    | —      |
| Cambio de pendiente, exp(β3)                         | 0,981 (0,929–1,036) | 0,499  |
| RT al final del periodo posterior (Δs = 5 semanas)   | 0,11                | —      |

## tabla7_canales

| Periodo   | Canal               |   n | P1, mediana KM (IC95 %)   | S1, mediana (RIC)   | Con cita, %   | No resueltas, %   |
|:----------|:--------------------|----:|:--------------------------|:--------------------|:--------------|:------------------|
| Previo    | WhatsApp (personal) | 634 | 59,1 (53,9–65,1)          | 50,2 (32,1–79,8)    | 68,3          | 21,5              |
| Previo    | Teléfono            | 203 | 12,6 (11,2–14,7)          | 6,5 (3,9–14,5)      | 75,4          | 4,9               |
| Previo    | Presencial          | 221 | 32,5 (29,3–34,2)          | 26,3 (19,5–36,2)    | 87,3          | 5,4               |
| Posterior | Asistente           | 915 | 3,9 (3,7–4,3)             | 0,2 (0,1–0,5)       | 85,7          | 4,9               |
| Posterior | Teléfono            | 160 | 10,9 (10,2–11,7)          | 6,1 (3,7–10,1)      | 83,1          | 5,0               |
| Posterior | Presencial          | 175 | 33,9 (29,8–36,9)          | 25,6 (17,9–37,1)    | 85,1          | 6,3               |

## tabla8_secundarios

| Desenlace                                                                       | Previo           | Posterior                 | Efecto ajustado (IC95 %)                          | p (Holm)   |
|:--------------------------------------------------------------------------------|:-----------------|:--------------------------|:--------------------------------------------------|:-----------|
| S1. Primera respuesta, mediana KM (IC95 %) (min)                                | 40,3 (37,3–43,1) | 0,3 (0,2–0,3)             | RT 0,017 (0,013–0,021)                            | <0,001     |
| S2. Resolución con cita, %                                                      | 70,0             | 85,3                      | OR 3,06 (1,93–4,87); dif. 15,3 pp (11,5 a 19,1)   | <0,001     |
| S3. No resueltas, %                                                             | 17,4             | 4,9                       | OR 0,13 (0,07–0,26); dif. -12,5 pp (-15,5 a -9,7) | <0,001     |
| S4. Exactitud: datos informados correctos, % (IC95 %)                           | sin registros    | 445/465; 95,7 (93,5–97,2) | —                                                 | —          |
| S4. Conversaciones sin ningún dato incorrecto, % (IC95 %)                       | sin registros    | 83,0 (74,5–89,1)          | —                                                 | —          |
| S4. Concordancia entre revisoras (20 conversaciones, 120 datos): acuerdo; kappa | —                | 97,5 %; κ = 0,92          | —                                                 | —          |

## tabla9_implementacion

| Indicador                                                      | Valor                                                                                                                      |
|:---------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------|
| I1. Alcance: solicitudes remotas iniciadas en el asistente, %  | 915/1075; 85,1 (82,9–87,1)                                                                                                 |
| I1. Alcance en la primera y la última semana, %                | 79,6 / 87,3                                                                                                                |
| I1. Solicitudes del asistente fuera del horario de admisión, % | 36,0 (32,9–39,1)                                                                                                           |
| I2. Conversaciones con cita sin intervención humana, %         | 768/915; 83,9 (81,4–86,2)                                                                                                  |
| I2. Conversaciones derivadas a una persona, % (motivos)        | 3,4 (2,4–4,8); Pidió hablar con una persona: 13; Falla técnica o del ERP: 7; No comprendió la solicitud: 6; Otro motivo: 5 |
| I3a. Conversaciones con texto libre interpretado por el LLM, % | 78,9 (76,1–81,4)                                                                                                           |
| I3b. Turnos por conversación, mediana (RIC)                    | 5 (4–6)                                                                                                                    |
| I3b. Turnos con pedido de aclaración, %                        | 150/4734; 3,2 (2,7–3,7)                                                                                                    |
| I3b. Conversaciones con al menos un pedido de aclaración, %    | 16,3 (14,0–18,8)                                                                                                           |
| I3c. Derivaciones por falta de comprensión, %                  | 0,66 (0,30–1,42)                                                                                                           |
| I4. Errores graves en producción, n (tipo); % (IC95 %)         | 1 (Consejo clínico); 0,11 (0,02–0,62)                                                                                      |

## tabla10_sensibilidad

| Análisis                                                         | RT (IC95 %)      | p      | n          |
|:-----------------------------------------------------------------|:-----------------|:-------|:-----------|
| Principal (Ec. 2), remotas                                       | 0,12 (0,10–0,15) | <0,001 | 1912       |
| A1. Regresión segmentada semanal, Newey-West                     | 0,10 (0,09–0,12) | <0,001 | 12 semanas |
| A2. Solo con cita, Hodges-Lehmann (razón)                        | 0,11 (0,10–0,12) | —      | 1503       |
| A3. Sin cita censuradas al final del día                         | 0,07 (0,05–0,12) | <0,001 | 1912       |
| A4. Sin las primeras 2 semanas del periodo posterior             | 0,13 (0,10–0,18) | <0,001 | 1608       |
| A5. Solo dentro del horario de admisión                          | 0,14 (0,11–0,17) | <0,001 | 1476       |
| A6. Serie comparativa: remotas frente a presencial (razón de RT) | 0,11 (0,08–0,15) | <0,001 | 2308       |
| C1. Control negativo: solo teléfono                              | 0,81 (0,56–1,16) | 0,245  | 363        |
| C2. Control negativo: solo presencial                            | 1,09 (0,89–1,33) | 0,420  | 396        |

## tablaS2_exactitud

| Elemento     |   Correcto |   Incorrecto |   No se informó | Exactitud, % (IC95 %)   |
|:-------------|-----------:|-------------:|----------------:|:------------------------|
| especialidad |         96 |            1 |               3 | 99,0 (94,4–99,8)        |
| profesional  |         79 |            5 |              16 | 94,0 (86,8–97,4)        |
| fecha_hora   |         77 |            3 |              20 | 96,2 (89,5–98,7)        |
| sede         |         85 |            2 |              13 | 97,7 (92,0–99,4)        |
| tarifa       |         59 |            4 |              37 | 93,7 (84,8–97,5)        |
| requisitos   |         49 |            5 |              46 | 90,7 (80,1–96,0)        |

## tablaS3_muestra

| Variable           | χ²   |   gl |     p |
|:-------------------|:-----|-----:|------:|
| Semana del estudio | 3,09 |    5 | 0,687 |
| Resultado          | 1,05 |    2 | 0,593 |
| Fuera de horario   | 2,03 |    1 | 0,154 |

## tablaS4_equidad

| Variable     | Grupo                                     |   Solicitudes remotas, n |   Iniciadas en el asistente, n | Iniciadas en el asistente, % (IC95 %)   |
|:-------------|:------------------------------------------|-------------------------:|-------------------------------:|:----------------------------------------|
| Edad en años | <18                                       |                      116 |                            101 | 87,1 (79,8–92,0)                        |
| Edad en años | 18–29                                     |                      192 |                            158 | 82,3 (76,3–87,0)                        |
| Edad en años | 30–44                                     |                      255 |                            214 | 83,9 (78,9–87,9)                        |
| Edad en años | 45–59                                     |                      239 |                            210 | 87,9 (83,1–91,4)                        |
| Edad en años | 60 o más                                  |                      237 |                            203 | 85,7 (80,6–89,5)                        |
| Edad en años | Sin dato                                  |                       36 |                             29 | 80,6 (65,0–90,2)                        |
| Edad en años | Prueba χ² de homogeneidad (gl = 4)        |                          |                                | χ² = 3,34; p = 0,503                    |
| Sexo         | Femenino                                  |                      678 |                            577 | 85,1 (82,2–87,6)                        |
| Sexo         | Masculino                                 |                      380 |                            325 | 85,5 (81,6–88,7)                        |
| Sexo         | Sin dato                                  |                       17 |                             13 | 76,5 (52,7–90,4)                        |
| Sexo         | Prueba χ² de homogeneidad (gl = 1)        |                          |                                | χ² = 0,01; p = 0,924                    |
| Total        | Solicitudes remotas del periodo posterior |                     1075 |                            915 | 85,1 (82,9–87,1)                        |

## tablaS5_riesgos_competitivos

| Tiempo desde el inicio   | Cita: previo     | Cita: posterior   | Cierre sin cita: previo   | Cierre sin cita: posterior   |
|:-------------------------|:-----------------|:------------------|:--------------------------|:-----------------------------|
| 10 min                   | 8,8 (7,0–10,9)   | 71,3 (68,5–74,0)  | 14,0 (11,7–16,4)          | 9,2 (7,6–11,0)               |
| 30 min                   | 23,5 (20,7–26,5) | 84,2 (81,9–86,2)  | 20,1 (17,4–22,9)          | 14,5 (12,5–16,7)             |
| 60 min                   | 46,7 (43,3–50,1) | 85,1 (82,8–87,1)  | 24,5 (21,6–27,5)          | 14,7 (12,7–16,9)             |
| 120 min                  | 65,1 (61,8–68,2) | 85,3 (83,0–87,3)  | 28,0 (25,0–31,0)          | 14,7 (12,7–16,9)             |
| Al final del seguimiento | 70,0 (66,8–73,0) | 85,3 (83,0–87,3)  | 30,0 (26,9–33,1)          | 14,7 (12,7–16,9)             |
| n (censuradas)           | 837 (0)          | 1075 (0)          | 837 (0)                   | 1075 (0)                     |

## carga_trabajo

| Indicador                                                                            | Valor            |
|:-------------------------------------------------------------------------------------|:-----------------|
| Solicitudes de WhatsApp del periodo previo con primera respuesta y cierre, n         | 530 de 634       |
| Atención humana por solicitud (primera respuesta al cierre), minutos, media (IC95 %) | 4,4 (4,3–4,5)    |
| Atención humana por solicitud, minutos, mediana (RIC)                                | 4,4 (3,1–5,6)    |
| Conversaciones del asistente sin intervención humana, n                              | 884 de 915       |
| Horas de personal liberadas en el periodo posterior (IC95 %)                         | 64,4 (62,6–66,2) |
| Horas de personal liberadas por semana (6 semanas) (IC95 %)                          | 10,7 (10,4–11,0) |

## figura3_flujo

| periodo   |   registradas |   excluidas | excluidas_por_motivo                                                                          |   incluidas |   presenciales_control |   remotas_analizadas | por_canal                      |
|:----------|--------------:|------------:|:----------------------------------------------------------------------------------------------|------------:|-----------------------:|---------------------:|:-------------------------------|
| previo    |          1070 |          12 | prueba: 1; duplicado: 2; emergencia: 1; reprogramacion_cancelacion: 3; consulta_sin_pedido: 5 |        1058 |                    221 |                  837 | mensajeria: 634; telefono: 203 |
| posterior |          1266 |          16 | prueba: 2; duplicado: 3; emergencia: 2; reprogramacion_cancelacion: 4; consulta_sin_pedido: 5 |        1250 |                    175 |                 1075 | asistente: 915; telefono: 160  |

## precision

|   sigma_log_previo |   n_pre |   n_post |   ED |   RT_min |
|-------------------:|--------:|---------:|-----:|---------:|
|              0.924 |     837 |     1075 |  1.5 |    0.864 |
|              0.924 |     837 |     1075 |  3   |    0.813 |

## Modelo primario completo (lifelines)

```
                                     coef  exp(coef)  se(coef)  coef lower 95%  coef upper 95%  exp(coef) lower 95%  exp(coef) upper 95%  cmp to          z             p    -log2(p)
param  covariate                                                                                                                                                                     
mu_    esp_Ginecología           0.032191   1.032715  0.085589       -0.135560        0.199943             0.873227             1.221333     0.0   0.376115  7.068315e-01    0.500562
       esp_Otras especialidades  0.059947   1.061781  0.057661       -0.053066        0.172960             0.948318             1.188819     0.0   1.039658  2.984989e-01    1.744203
       esp_Pediatría             0.019665   1.019859  0.081390       -0.139857        0.179186             0.869483             1.196244     0.0   0.241612  8.090808e-01    0.305644
       fin_de_semana             0.066154   1.068391  0.052618       -0.036976        0.169284             0.963699             1.184456     0.0   1.257239  2.086669e-01    2.260726
       fuera_horario            -0.206997   0.813022  0.051292       -0.307527       -0.106467             0.735263             0.899004     0.0  -4.035693  5.444139e-05   14.164937
       paciente_nuevo            0.008340   1.008375  0.047693       -0.085137        0.101818             0.918386             1.107182     0.0   0.174871  8.611810e-01    0.215612
       post                     -2.091601   0.123489  0.104902       -2.297206       -1.885997             0.100539             0.151678     0.0 -19.938572  1.883670e-88  291.416126
       semana                    0.008506   1.008542  0.022437       -0.035470        0.052481             0.965152             1.053883     0.0   0.379095  7.046172e-01    0.505089
       semana_post              -0.018857   0.981320  0.027865       -0.073471        0.035758             0.929163             1.036405     0.0  -0.676715  4.985870e-01    1.004083
       Intercept                 3.717931  41.179091  0.081356        3.558475        3.877386            35.109626            48.297796     0.0  45.699391  0.000000e+00         inf
sigma_ Intercept                -0.085092   0.918428  0.017238       -0.118878       -0.051306             0.887916             0.949988     0.0  -4.936259  7.963553e-07   20.260084
```