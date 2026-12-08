# Candidata 7_final_A_gbm — ENVÍO FINAL (público 0.50272)

Mezcla: **0.75 · A** (18 U-Net de `4_v4_mejor_18modelos`) **+ 0.10 · LightGBM v3** (promedio de semillas 0, 1, 2) **+ 0.15 · LightGBM v4**,
luego **RH + 2.08** (recortada a [0, 100]) y **T − 0.15**.

- Validación esquema B (train feb–may, val junio): A 0.4084 → mezcla 0.4131.
- Público: A 0.49658 → A + sesgo 0.49978 → A + GBM v3 + sesgo 0.50191 → **esta mezcla 0.50272**.
- `submission.csv` (local, no se sube a GitHub: *.csv está en .gitignore): el archivo enviado a Kaggle.
- Pesos: U-Net en `../4_v4_mejor_18modelos/modelo.pt`; LightGBM y estadísticas en `models/final/` (los arma `train/exp/v4/exportar_app.py`).
- Reproducir: `train/notebook_final.ipynb` (por defecto con los pesos guardados; con `REENTRENAR_GBM = True` reentrena los GBM).
- La app (`app/modelo_final.py`) usa exactamente este modelo; verificado contra este CSV (dif. máx. 0.013 en RH, por el redondeo a 3 decimales).
- Detalle de cada experimento: `experimentos/LOG.md`, fase v6.
