# Candidata v4-A (mejor ens_B): 18 U-Net v3, 6 configs × semillas 0, 1, 2
Configs (todas sobre N8_N1+lags6 de Dylan): N8_swa18, N8_mse_swa18, N8_lr2_swa18, N8_e40_swa20, N8_lr2, N8_mse.
Entrenadas con TODO el train (feb–jun). ens_B (mismos 18 modelos entrenados feb–may, val junio) = 0.4084 (Dylan N8 2 semillas: 0.3946).
- submission.csv: promedio de los 18 (RH ya en [0, 100]); ids = sample_submission.
- modelo.pt (87.5 MB): {config: {cfg, buffers fp32, state_dicts=[params fp16]}}. Cargar con cargar.py (`cargar()` + `predecir()`).
- Entrada: GFS de t + LAGS = t−6, t−3, t−2, t−1, t, t+1, t+2, t+3, t+6 → (B, 9, 17, 13, 4), unidades físicas, fila 0 = norte; hora UTC.
  Si falta una hora, se usa la más cercana hacia t (igual que en el entrenamiento).
