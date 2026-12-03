# Guía para mejorar el modelo sin sorpresas en el score privado

Hackathon IA PUCP 2026 · equipo Prompt, Token & Pray. Este archivo es la **base de reglas** para cualquier experimento de mejora (humano o agente). Va en `docs/GUIA_MEJORA_MODELO.md`.

## Contexto rápido
- El modelo hace downscaling: GFS 27 km (17×13×4, horas t-2, t-1, t) → WRF 3 km (70×35×4, hora t). No pronostica el futuro; el futuro lo trae el GFS.
- Métrica: skill = 1 − promedio en las 4 variables de (RMSE / RMSE de climatología). 0 = climatología, 1 = perfecto.
- Test: 2 jul – 4 ago 2024 (792 horas, evaluado cada 3 h: 00, 03, …, 21 UTC). Leaderboard público ≈ 30 % de los días; **privado ≈ 70 % restante, se revela al cierre y es el que cuenta**.
- Hasta 5 envíos por día; se eligen 2 finales.

## Lo ya probado (actualizar al terminar cada lote)
| Configuración | score_val | Nota |
|---|---|---|
| Starter (CNN plana, 25 épocas, CPU) | 0.3377 | público 0.42782 |
| v2: relieve + U-Net + coseno + EMA (seed 0, T4) | 0.3379 | mejor época 16/25. Sin mejora real: es ruido |

Conclusión: arquitectura y relieve no son el cuello de botella. Probar cambios de **información de entrada**, de **pérdida** y de **varianza** (ensamble).

## Los 6 puntos

### 1. Tener un "privado" local
- Validación = últimas dos semanas de junio (desde `2024061600`). Nunca entrenar con ellas durante los experimentos. Nunca usar split aleatorio.
- Decidir solo por la validación local. El público es un chequeo extra: si el local sube pero el público baja mucho, buscar un error.
- Una mejora menor a ~0.003 es ruido. Solo cuenta si se mantiene con 2–3 semillas.

### 2. Variables y trucos que más pesan
- **Ventana de entrada**: probar horas futuras del GFS (t+1, t+2) y/o más pasado (6 horas). El test trae el GFS de todas las horas, y la app también tiene el GFS futuro, así que es coherente con el producto.
- **Pérdida alineada con la métrica**: ponderar cada variable por 1 / RMSE_climatología² (el score divide por ese RMSE).
- **U y V (viento)**: donde menos se gana. Probar `USE_UV_WEIGHT` solo, sin mezclar con otros cambios.
- Seguir prediciendo la **anomalía** respecto de la climatología horaria.
- Relieve (pendiente, aspecto, DEM suavizado) y U-Net ya están probados: no aportaron en validación. No insistir.
- Modelo chico (< 5 M de parámetros): hay solo 2,935 horas de entrenamiento.

### 3. Evitar el sobreajuste
- Weight decay, early stopping por validación, EMA.
- **Ensamble de varias semillas** (3–5): reduce varianza, que es lo que más daña en datos nuevos. Opcional: segundo tipo de modelo (boosting) con data oficial.
- No ajustar muchos hiperparámetros mirando una sola validación pequeña.

### 4. Cambio de régimen (el mayor riesgo)
Se entrena con febrero–junio (con lluvias) y se evalúa en julio–agosto (seco). Para el modelo final: **reentrenar con todo el train, incluyendo junio**, con el número de épocas fijado según la validación. No entrenar a ciegas.

### 5. Elegir las 2 submissions finales
- **Conservadora**: mejor validación local, estable entre semillas.
- **Distinta**: ensamble o variante de otra familia. Si una falla en el privado, la otra cubre.
- No elegir las dos por mejor público.

### 6. Qué estudiar (por utilidad)
1. Validación temporal vs aleatoria (fuga de datos en series de tiempo).
2. U-Net para regresión de imágenes.
3. Anomalía vs climatología.
4. Ensamblado.
5. Física básica del relieve (viento y temperatura en valles).

## Protocolo de experimentos
1. Un cambio por experimento (excepto el ensamble final).
2. Cada configuración se corre con al menos 2 semillas (0 y 1). El resultado es el promedio.
3. Referencia de comparación: el mismo notebook con los flags apagados y las mismas semillas.
4. Se acepta una mejora solo si el promedio sube ≥ 0.003 **y** ninguna semilla queda por debajo de la referencia.
5. Todo experimento se registra en `experimentos/LOG.md` (configuración, semillas, score_val, rmse por variable, decisión).
6. Calendario: cierre 8 dic 2026, 23:59 (Lima). Reservar los últimos 2 días para repositorio, app y video.

## Reglas del reto (no negociables)
- Solo datos oficiales (train/test/static). Sin datos externos.
- Sin API keys ni tokens en el repositorio. Pesos < 100 MB.
- El producto (`app/`) debe usar el mismo modelo que se envió a Kaggle.
- Los envíos a Kaggle los hace el equipo, no los agentes.
- No editar `app/gfs_forecast.py`.
