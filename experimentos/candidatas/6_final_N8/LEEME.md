# Candidata 6_final_N8 (respaldo para la app): N8_N1+lags6 de Dylan sin cambios, 20 semillas (0–19)
Entrenadas con TODO el train (feb–jun): semillas 0–7 del kernel hiapucp-v4-fB, 8–19 de hiapucp-v4-fn8b.
ens_B estimado ≈ 0.406 (N8 en B: 12 semillas .4064, 18 semillas .4060; saturado).
- submission.csv: promedio de los 20 (RH en [0, 100]); 646800 filas, ids = sample_submission.
- modelo.pt (86.1 MB): {'N8': {cfg, buffers fp32, state_dicts=[20 × params fp16]}}. Cargar con cargar.py.
- Entrada: GFS de t−6, t−3, t−2, t−1, t, t+1, t+2, t+3, t+6 → (B, 9, 17, 13, 4), físico, fila 0 = norte; hora UTC.
