# Reporte del producto · Prompt, Token & Pray

**Integrantes:** Patrick Tello Mendoza, Kiara Caushi Vasquez, Dylan Cuadros Matias, Lesly Daga Espinoza
**Producto:** WARAY · Pronóstico y prevención climática, app web móvil. Se ejecuta con `python app/servidor.py` y se abre en `http://localhost:8000` (ver README).
**Video pitch:** https://youtu.be/mkZqdvSmVPU

---

## 1. ¿Qué modelo o arquitectura usaron?

Un **ensamble de 18 U-Net más dos modelos LightGBM por píxel**, mezclados y con una corrección de sesgo (reproducible en `train/notebook_final.ipynb`):

1. **18 U-Net a 3 km** (`train/exp/v4/codigo.py`): 6 configuraciones (con y sin SWA, pérdida RMSE por variable o MSE, dos tasas de aprendizaje) × 3 semillas. Predicen la **corrección sobre una base física**: climatología horaria del píxel + anomalía del GFS interpolada. Ven el GFS de t−6, t−3, t−2, t−1, t, t+1, t+2, t+3 y t+6 (el GFS es un pronóstico: las horas siguientes también se conocen), el relieve y la hora. Peso en la mezcla: 75 %.
2. **LightGBM v3** (3 semillas, 10 %): un modelo por variable sobre cada (hora, píxel) con 111 variables: anomalías del GFS en los 9 lags y a ±12/±24 h, media del día, gradientes, anomalía suavizada a ~27 y ~63 km, relieve local y hora.
3. **LightGBM v4** (15 %): lo mismo más el **contexto de gran escala**: 16 componentes principales del campo GFS de todo el dominio (el "tipo de situación" sinóptica), 8 de la media del día y la anomalía a ~30 km al norte, sur, este y oeste.
4. **Corrección de sesgo:** HR + 2.08 y T − 0.15 K, medida en la validación de junio y comprobada en el leaderboard público.

**Validación:** corte temporal, entrenando con feb–may y evaluando en junio completo (nunca aleatorio). El modelo final se reentrena con todo el train. Cada decisión está registrada en `experimentos/LOG.md`.

| | |
|---|---|
| Arquitectura | 18 U-Net (base delta) 75 % + LightGBM v3 10 % + LightGBM v4 15 % + corrección de sesgo |
| Parámetros / tamaño de los pesos | ~38 M parámetros en las 18 U-Net (`models/final/unet18.pt`, 87 MB) + 16 LightGBM de 1500 árboles (`models/final/gbm/`, 230 MB) |
| Score en el leaderboard público | **0.50272** (starter ≈ 0.40) |
| Score en tu validación local | 0.4131 en junio (las 18 U-Net solas: 0.4084) |
| Tiempo de inferencia (48 horas de pronóstico) y hardware | ~40 s en CPU de laptop (Intel, 16 hilos), en segundo plano: la app responde en 10–50 ms con el último pronóstico |

## 2. ¿Para quién es y qué problema le resuelve?

**Usuario principal:** el agricultor de la Cordillera Blanca (Callejón de Huaylas y Conchucos). **Usuario secundario:** el municipio o la oficina de gestión del riesgo, que avisa a las comunidades y prioriza el patrullaje.

En la temporada seca toman dos decisiones todos los días con la información equivocada. La primera: **¿quemo hoy los rastrojos o el pastizal?** La quema agrícola es la principal causa de los incendios forestales en Áncash, que suma 187 incendios en 2026 según el COER Áncash. Hoy se quema a cualquier hora, incluso en las tardes secas y ventosas, cuando el fuego se escapa. La segunda: **¿va a helar esta noche?** El pronóstico nacional, o una app de clima con celdas de 27 km, no distingue el fondo del valle de la ladera de enfrente.

Con WARAY, el agricultor sabe **en qué horas no quemar** y cuál es la ventana de menor riesgo. También sabe **si esta noche hay riesgo de helada en su zona y a qué hora**, para regar en la tarde, cubrir almácigos y abrigar a los animales. El municipio ve qué pueblos están en alerta y manda el aviso por WhatsApp.

## 3. ¿Cuál es la propuesta de valor del producto?

El agricultor abre WARAY en su celular y, sin escribir nada, ve el pronóstico de **su propia parcela** (su celda de 3 km, tomada del GPS) traducido en decisiones: si esta noche hiela y qué hacer, en qué horas no quemar, cuándo fumigar y cuándo regar. Kusi, la vicuña de WARAY, le resume su plan del día en su idioma (español, quechua de Áncash, quechua sureño o aimara) y responde sus preguntas. Con "posible helada" se anticipó el 98 % de las noches con helada en la validación, y la alerta de fuego detecta 3 de cada 4 horas realmente peligrosas.

## 4. ¿Por qué tu producto es diferente a algo usual?

- **Tu parcela, no tu provincia:** una app común usa el GFS de ~27 km. WARAY lo baja a 3 km con IA, y en la Cordillera Blanca eso es la diferencia entre el fondo del valle y la ladera.
- **Decisiones, no datos:** "no quemes de 2 a 6 p. m.", "fumiga de 6 a 9 a. m.", "riega temprano", con color de semáforo y una acción por tarjeta.
- **En la lengua del agricultor:** interfaz, alertas y Kusi en cuatro idiomas además del inglés para turistas.
- **Kusi:** una asistente con 15 expresiones que reacciona al riesgo y responde con los datos reales; con IA entiende preguntas libres.
- **Cierra el ciclo con el campo:** el agricultor reporta en un toque si heló, y el municipio ve cuántos reportes coinciden con el pronóstico, además del historial por distrito. Es la base para validar con datos reales (siguiente paso: estaciones de SENAMHI).
- **Útil para el turista y para el municipio:** plan de caminata (nevado, fotos, lluvia, hora límite de regreso, qué llevar, cuándo comer, emergencia) y, para el municipio, avisos listos para WhatsApp o radio, boletín en PDF y Excel por distrito.
- **Cubre todo el Perú, con honestidad:** en la Cordillera Blanca usa el modelo de IA a 3 km; en el resto del país muestra el pronóstico general (GFS, ~25 km) con un aviso claro de que es menos preciso en valles y punas. Ampliar la IA a 3 km a otras regiones requeriría entrenar con datos WRF de esas zonas.
- **Para todos los que viven la temporada seca:** agricultores (helada, quemas, fumigación, riego), turistas (ruta, frío, fogatas) y municipios (pueblos en alerta y aviso masivo).
- **Honesta con la incertidumbre:** muestra la discrepancia entre las 18 U-Net y explica qué tan confiable es cada alerta.

## 5. ¿Cómo usa el producto la salida de tu modelo?

1. `app/gfs_forecast.py` descarga de Open-Meteo el GFS actual de las últimas 6 horas y las próximas 48, en la grilla 17×13 de la competencia. Sin internet, usa un pronóstico guardado.
2. `app/modelo_final.py` carga `models/final/`, **el mismo modelo de la submission final de Kaggle** (lo comprobamos: sobre el test reproduce el `submission.csv` enviado, con diferencia máxima de 0.013 % de HR por redondeo). Aplica el mismo preprocesamiento y devuelve mapas horarios de 70×35 (3 km) de HR, T, U y V, más las 18 predicciones de las U-Net para la incertidumbre. El pronóstico se calcula al prender la app y luego cada hora en segundo plano, y se guarda en disco: ninguna visita espera al modelo.
3. La app interpola la hora de arranque diario del WRF (00 UTC), que trae valores no físicos, entre la hora anterior y la siguiente.
4. `app/riesgo.py` calcula, en la celda del usuario y en todo el mapa:
   - el índice de Fosberg (fuego);
   - la mínima nocturna (helada, con niveles calibrados contra el WRF);
   - las ventanas para fumigar (viento ≤ 10 km/h, T ≤ 25 °C, HR ≥ 40 %);
   - el déficit de presión de vapor (riego);
   - la sensación térmica y el viento en las rutas turísticas.
5. `app/servidor.py` (FastAPI) entrega cada pantalla ya traducida (`app/vistas.py`) a la app móvil (`app/web/`). La app detecta la ubicación del celular al abrirse y muestra alertas, plan del día, mapa y listas. `app/kusi.py` responde en el chat flotante con esos mismos datos, en el idioma elegido; con una clave de API usa Claude para preguntas libres.

## 6. Limitaciones y próximos pasos

- **Confiabilidad medida (`python app/validacion.py`).** Medida con el primer ensamble de 4 redes (el modelo final es más preciso: 0.50272 contra 0.48876 en el público). Con el ensamble reentrenado sin ver 16–30 jun 2024 y comparado con el WRF en esas fechas: la mínima nocturna tiene un error medio de 0.72 °C; "Posible helada" avisó el 97.7 % de las noches que helaron, pero el 45 % de sus avisos no llegó a helar (preferimos avisar de más: una helada no avisada cuesta la campaña); "Helada probable" acierta el 87.8 %; el nivel "Alto" de fuego detecta el 75 % de las horas peligrosas, con 35 % de falsas alarmas. En las celdas de los 19 centros poblados no hubo heladas reales en esa quincena: las detecciones vienen de las zonas altas.
- **Aprende del WRF, no de la realidad.** El modelo reproduce al WRF (error medio de 0.7 °C en la mínima nocturna), pero el WRF a 3 km puede subestimar el frío de madrugada en el fondo de los valles. Por eso agregamos el nivel "frío intenso" (< 3 °C). Próximo paso: validar con las estaciones de SENAMHI.
- **El viento es la variable más difícil** (error de ~1.1 m/s): el índice de fuego suaviza los picos, y por eso usamos umbrales más bajos.
- **El índice de Fosberg no sabe cuánto pasto seco hay.** Con más tiempo agregaríamos sequedad de la vegetación (NDVI satelital) y focos de calor.
- **Pronóstico:** la calidad depende del GFS de entrada y baja con la anticipación (48 h).
- **Traducciones:** las versiones en quechua de Áncash, quechua sureño y aimara son traducción automática con IA; deben revisarse con hablantes nativos antes de usarse con comunidades.
- **Próximos pasos:** alertas automáticas por WhatsApp a las 5 p. m., revisión de las traducciones con hablantes de Áncash, más centros poblados y despliegue en la nube.
