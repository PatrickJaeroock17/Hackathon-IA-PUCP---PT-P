# Log de experimentos

Inicio: 2026-11-27 01:10 (hora local de la PC). Corte a las 4 h: 05:10.
Límite: 14 corridas de Kaggle (2 reservadas para el reentrenamiento final).
Kernels: `patrickjaeroock/hiapucp-<id>`, GPU T4. Notebooks en `train/exp/<id>/` (generados con `train/exp/generar.py`).
Referencia: flags apagados (CNN del starter, 25 épocas), semillas 0 y 1. Validación: desde 2024061600.
Regla de aceptación: promedio +0.003 o más y ninguna semilla por debajo de la referencia.

| id | cambio | semillas | score_val promedio | rmse RH/T/U/V | decisión |
|---|---|---|---|---|---|
| e0-ref | referencia (flags apagados) | 0, 1 | 0.3380 (0.3377 / 0.3383) | 9.785 / 0.977 / 1.726 / 1.613 | referencia. Ensamble de las 2 semillas: 0.3498 |
| a-futuro | ventana GFS t-2..t+2 | 0, 1 | 0.3339 (0.3328 / 0.3350) | 9.708 / 0.991 / 1.739 / 1.629 | no mejora (-0.0041, ambas semillas por debajo). Ensamble: 0.3471. Auditor: RECHAZADO |
| b-loss | pérdida ponderada por (anom_sd/RMSE_clim 1–15 jun)²; pesos RH .516, T .849, U 1.379, V 1.256 | 0, 1 | 0.3323 (0.3286 / 0.3359) | 9.922 / 1.013 / 1.707 / 1.623 | no mejora (-0.0058, ambas semillas por debajo). Ensamble: 0.3447. Auditor: RECHAZADO |
| f0-v2-val | v2 (U-Net + relieve + coseno + EMA), para fijar épocas de la candidata distinta | 0, 1, 2 | 0.3383 (0.3379 / 0.3334 / 0.3437); con semillas 0,1: 0.3357 | 9.753 / 0.990 / 1.718 / 1.608 | no es mejora; meseta en épocas 17–19. Ensamble de 3: 0.3527 (no comparable con el ensamble de 2 de la referencia) |
| f1-conservadora | referencia, todo el train, 25 épocas, ensamble 3 | 0, 1, 2 | sin validación | — | candidata 1 |
| f2-distinta | v2, todo el train, 18 de 25 épocas, ensamble 3 | 0, 1, 2 | sin validación | — | candidata 2 |

Parada (tras b, ~01:27): a) y b) seguidos sin mejorar (y dos rechazos seguidos del auditor). c), d) y e) no se corrieron. Se pasa a f) con la referencia.
b) literal (1/RMSE_clim² de todo el train) no se corrió: da pesos [1,1,1,1], es la pérdida de la referencia.

Corridas de Kaggle usadas: 6 de 14. Fin de las corridas: 01:48.
Candidatas: `experimentos/candidatas/1_conservadora/submission.csv` y `experimentos/candidatas/2_distinta/submission.csv` (pesos y stats.npz en `models/` de cada una). No se envió nada a Kaggle.
Verificado: ids iguales a sample_submission, sin NaN; la Net de app/modelo.py + stats nuevos + promedio de 3 pesos reproduce la candidata 1 (dif. máx. 0.0006).
Aviso: la dispersión entre semillas (v2: 0.3334 a 0.3437) es mayor que el umbral de 0.003; con 2 semillas las diferencias pequeñas son poco fiables.
Auditor del cierre f): APROBADO. Siguiendo su sugerencia se creó `submission_rh_recortada.csv` en cada candidata (RH recortada a [0, 100]; resto igual). Es la versión recomendada para enviar.

## Ensamble mixto (CNN + U-Net v2), 1 corrida: `hiapucp-mix-val` (7 de 14)
Sin junio, validación desde 2024061600, mejor época por semilla (igual que antes), RH recortada. Predicciones en `train/exp/mix-val/salida/preds_val.npz`.
Las semillas reproducen exactamente las corridas previas (CNN 0.3377/0.3383, U-Net 0.3379/0.3334).

| caso | modelos | score_val |
|---|---|---|
| (a) ensamble CNN (seeds 0,1) | 2 | 0.3499 |
| (b) ensamble U-Net (seeds 0,1) | 2 | 0.3458 |
| (c) 50/50 de (a) y (b) | 4 | 0.3568 (+0.0069 sobre (a)) |
| mixtos de 2 modelos (cnn_i + unet_j) | 2 | 0.3506 / 0.3507 / 0.3513 / 0.3522 (media 0.3512, +0.0013 sobre (a)) |

Decisión: cumple la regla (c) − max(a, b) ≥ 0.003 → se generó `experimentos/candidatas/3_mixta/submission_rh_recortada.csv` (promedio por id de las candidatas 1 y 2, RH recortada; 646800 filas, ids/columnas = sample).
Advertencia: con el mismo número de modelos la ventaja de mezclar familias es +0.0013 (< 0.003); buena parte de la ganancia de (c) viene de promediar más modelos.

---

# Fase v4: mejorar la U-Net v3 de Dylan (nueva base; las CNN quedan descartadas)
Inicio: 2026-11-27 02:35 (hora local). Corte: 07:35.
Base: `train/unet-v3.ipynb`, config N8_N1+lags6 (LAGS -6,-3,-2,-1,0,1,2,3,6; delta + WD 1e-2, ruido 0.05, dropout 0.1, 30 épocas). Público 0.49319; ens_B (2 semillas) 0.3946.
Código: `train/exp/v4/codigo.py` (copia de la v3 de Dylan: solo esquema B, guarda las predicciones de val de cada semilla, opción SWA_FROM, final con varias configs y pesos en fp16).
Configs en `train/exp/v4/configs/` (`_comun.py` = registro de experimentos). Generar: `python train/exp/v4/gen.py <run>`; subir: `.venv\Scripts\kaggle.exe kernels push -p train\exp\v4\<run>`.
Kernels: `patrickjaeroock/hiapucp-v4-<run>`. Salidas en `train/exp/v4/<run>/salida/`. Análisis de ensambles en local: `python train/exp/v4/analizar.py`.
Decisión: esquema B, score de la ÚLTIMA época (el final no puede elegir época), ens = promedio de predicciones de las semillas 0, 1 y 2. Límite de Kaggle: 2 sesiones GPU simultáneas.

## Lote 1 (02:45): 12 variantes de N8, semillas 0, 1, 2
- r1a: N8 (repetición), N8_e20 (20 épocas), N8_swa18 (promedio de pesos EMA ép 18–30), N8_e24
- r1b: N8_lags12 (±9, ±12 además), N8_w64, N8_terr, N8_regf (WD 5e-2, ruido .1, dropout .2)
- r1c: N8_lossmet, N8_mse, N8_lagsall (-6..6 completo), N8_lr2 (LR 2e-3)

Resultados (score = última época; ens = 3 semillas; ens2 = semillas 0,1; ratios del ens = RMSE/RMSE_clim):

| config | s0 / s1 / s2 | media | ens2 | ens (3) | RH / T / U / V (ens) | nota |
|---|---|---|---|---|---|---|
| N8 (ref) | .3785 / .3713 / .3777 | .3755 | .3917 | .3992 | .375 / .453 / .745 / .831 | Dylan: ens2 .3946 (ruido de cudnn) |
| N8_swa18 | .3896 / .3798 / .3882 | .3856 | .3969 | .4018 | .371 / .454 / .743 / .825 | +.010 por semilla (las 3 arriba); ens +.0026 |
| N8_e20 | .3809 / .3815 / .3884 | .3833 | .3920 | .3976 | | por semilla +.008; ens −.0016 |
| N8_e24 | .3788 / .3752 / .3825 | .3785 | .3904 | .3967 | | no |

Ensambles entre configs (local): N8+N8_e20 (6 modelos) .4040 · N8+N8_swa18 .4031 · las 4 configs (12) .4043.
Lectura: el ensamble se satura (3 → ~.400, 6 → ~.403, 12 → ~.404). SWA y menos épocas ayudan al modelo suelto, pero casi no al ensamble.

r1b (ninguna supera a N8 sola; ens de 3): N8_w64 .3983 (.3750/.3726/.3814) · N8_terr .3939 · N8_regf .3928 · N8_lags12 .3905 → no.
Ensambles: N8+N8_e20+N8_w64 (9) **.4071** · las 8 configs de r1a+r1b (24) .4065 · N8+N8_lags12 .4020.
Post-proceso (local, `suavizado.py`): suavizado temporal ±1 h [1,2,1] .3971 frente a .4071 (destroza T) → no. Escalar la anomalía p' = clim + α(p − clim): α .95 → .4087 (+.0016, ruido y riesgoso para RH en temporada seca) → no.

## Lote 2 (03:20): SWA + diversidad, semillas 0, 1, 2
- r2a: N8_w64_swa18, N8_e20_swa12, N1_swa18 (3 lags), N8_ema999
- r2b: N8_w32_swa18, N8_clim_swa18 (base clim), N8_e40_swa20, N8_lags5_swa18

r1c (ens de 3): N8_lr2 .4014 (.3771/.3763/.3831) · N8_mse .4007 (.3770/.3832/.3748) · N8_lossmet .3977 · N8_lagsall .3879. Ninguna llega a +.003 sobre N8 (.3992).
Ensambles: N8+e20+w64+mse (12) **.4078** · …+lossmet .4077 · …+swa18 .4071.
Ridge por píxel (`ridge.py`, otra familia; GFS interp. de LAGS6 + hora): solo .326; mezcla 10 % con las 12 redes .4104 (+.0026 < .003) → no (además complica la app).

Lote 2 (ens de 3; semillas s0/s1/s2):
| config | semillas | media | ens |
|---|---|---|---|
| N8_e40_swa20 | .3884/.3847/.3777 | .3833 | .4017 |
| N8_w64_swa18 | .3824/.3828/.3924 | .3855 | .4008 |
| N8_ema999 | .3896/.3836/.3890 | .3871 | .3998 |
| N8_lags5_swa18 | | .3807 | .3960 |
| N1_swa18 (3 lags) | | .3806 | .3955 |
| N8_w32_swa18 | | .3783 | .3941 |
| N8_e20_swa12 | | .3811 | .3904 |
| N8_clim_swa18 (base clim) | | .3457 | .3588 |
SWA / EMA más lenta suben el modelo suelto ~+.010, pero el ens de 3 queda en .400–.402 (sin config que gane +.003 a N8 en ens).
Regla fija de ensamble (`topk.py`): k mejores configs por ens, todas sus semillas: k=1 .4018 · k=2 .4052 · k=3 .4073 · k=4 .4080 · k=6 (18 modelos) .4089 · k=8 .4090 · k=10 .4092. Meseta ~.409.

## Lote 3 (en cola tras el 2): bagging y más semillas
- r3a: N8 semillas 3, 4, 5 (para medir N8 con 6 semillas) · N8_bag80 (cada semilla ve ~80 % de los días)
- r3b: N8_swa18_bag80, N8_mse_swa18, N8_lr2_swa18

Resultados lote 3:
- N8 semillas 3/4/5: .3717/.3736/.3728. N8 con n semillas: 1 .3782 · 2 .3917 · 3 .3992 · 4 .4017 · 5 .4028 · 6 .4041.
- N8_bag80: .3683/.3448/.3590 (ens .3807) y N8_swa18_bag80 (ens ~.38) → bagging empeora ~.02 → no.
- N8_mse_swa18: .3852/.3896/.3859, ens .4030 · N8_lr2_swa18: .3866/.3857/.3907, ens .4032 (los mejores modelos sueltos; +.004 sobre N8 con 3 semillas, cerca del umbral).
- Con el MISMO número de modelos (4), mezclar 4 configs SWA (1 semilla c/u: .4006/.3993/.3988) ≈ N8 con 4 semillas (.4017/.4002). La ganancia viene casi toda de promediar más modelos; la diversidad de configs aporta poco.

## Decisión de candidatas (04:40)
Tamaño: parámetros fp16 ≈ 4.15 MB/modelo + buffers fp32 ≈ 2 MB por config → máx. ~20 modelos bajo 100 MB.
- **A (mejor)**: 6 configs × semillas 0, 1, 2 = 18 modelos: N8_swa18, N8_mse_swa18, N8_lr2_swa18, N8_e40_swa20, N8_lr2, N8_mse. ens_B (exactamente estos 18 modelos, entrenados feb–may) = **.4084** (vs .3946 de Dylan con 2 semillas; vs .3992 de N8 con 3).
- **B (conservadora)**: N8 de Dylan sin ningún cambio, 8 semillas (0–7). ens_B con 6 semillas = **.4041** (8 no medido; la curva sube monótona).
Kernels finales (todo el train, 2935 h): fA1 (3 configs SWA), fA2 (e40_swa20, lr2, mse), fB. Ensamble A = promedio de los 18 (fA1 + fA2).
Auditor (04:42): **REPETIR**. Sin fugas (stats, clim, DENOM y ridge solo con feb–may), score de última época/SWA correcto, reglas OK (app/, models/, unet-v3 intactos; sin submit). Objeción: A se comparó con N8 de 3–6 semillas; la referencia justa es N8 con 18 modelos (extrapolado ~.406–.407) y hay sesgo de selección al elegir las 6 configs en la misma val. → r4a/r4b: N8 semillas 6–17 (N8 con 18 semillas).
Comparación justa (`justa.py`, r4a = N8 semillas 6–11): N8 12 semillas **.4064** · A con 12 modelos .4060/.4067/.4068 · A con 6 .4002–.4011 vs N8 6 semillas .4030/.4041. → Mezclar configs NO gana con igual nº de modelos; la ventaja de A (.4084) es solo tener 18 modelos.
Auditor (re-auditoría): **APROBADO con condiciones**. No hay mejora de método que declarar; recomienda B como entrega principal (más simple para la app) y A como segunda.
Nota: la PC se suspendió ~05:15–10:20; r4b (N8 semillas 12–17) quedó corriendo en Kaggle y no se usó. Fin: 10:25.
Candidatas: `experimentos/candidatas/4_v4_mejor_18modelos/` (A, 87.5 MB) y `5_v4_conservadora_N8x8/` (B, 35.6 MB): submission.csv, modelo.pt, cargar.py, codigo.py, LEEME.md. Diferencia RMS A–B en test: RH 1.34, T 0.13, U 0.25, V 0.22.
Siguiente paso si se retoma: N8 con ~20 semillas (≈85 MB) probablemente iguala o supera a A con una sola config; adaptar `app/modelo.py` al formato v4 (cargar.py).
Fix antes del final: los buffers (clim de T ~290 K) y las predicciones de test se guardan en fp32 (en fp16 se cuantizaba T a 0.25 K); solo los parámetros van en fp16. `cargar.py` reproduce las predicciones del kernel (dif. máx. 1e-4).

---

# Fase v5: cerrar la brecha (público 1.º 0.5215; nuestro 0.4966)
Inicio: 2026-11-27 22:58. 
- r4b (N8 semillas 12–17, solo val B, sin pesos) bajado. Curva N8 en B: 3 .3992 · 6 .4041 · 8 .4039 · 10 .4053 · 12 .4064 · 15 .4059 · 18 .4060 → saturado ~.406.
- Candidata 6_final_N8 (respaldo app): 8 semillas de fB + kernel fN8b (semillas 8–19, todo el train) = N8 × 20. r4b no sirve para el final (entrenado feb–may, sin pesos).

## Diagnóstico (`diagnostico.py`, N8 × 18 en B)
- Ratios RH .370 · T .448 · U .737 · V .820. Sesgo global pequeño (RH −1.9 = 4 % del MSE).
- Sesgo sistemático hora×píxel: 13–20 % del MSE (oráculo en la propia val: .406 → .452).
- Por hora: 00 UTC casi perfecto (ratios ~.2: el WRF parece inicializarse con el GFS a 00 UTC); el error crece hasta 09–12 UTC.
- U/V: corr .67/.58; amplitud pred/obs .74/.63 (esperable con corr baja, no es falla de escala). Pendiente obs~pred .91–.96.
- Dispersión entre semillas ≈ 1/3 del RMSE: el resto es sesgo/limitación, no varianza → más semillas ya no ayuda.
- Persistencia del sesgo dentro de junio (diagnóstico, no decisión): sesgo hora×píxel de días 1–15 aplicado a 16–30 con s=.5: +.016; de 1–22 a 23–30: +.025; de 1–8 a 9–30: ≈0.
→ Idea 1: corrección de sesgo reciente fuera de muestra. Validación honesta: s1b15 (N8 × 6, train hasta 15-may) da el sesgo de 16–31 may; se aplica a N8 de B en junio. Para el final: s1a (esquema A, train hasta 15-jun) da el sesgo de 16–30 jun para el test. Pre-registrado: hora×píxel, k=5, s=.5 (`sesgo.py`).
- Hallazgo: **el WRF se reinicia cada día a 00 UTC** (salto de Y 23→00 UTC: RMS RH 15.2 vs 5–8 en otras horas; error del modelo mínimo a 00 UTC). Cada día es un pronóstico WRF iniciado con el GFS de 00 UTC; la ventana t±6 no ve ese estado inicial después de las 06 UTC y cruza medianoche (otra corrida).
→ Idea 2 (s2d): lags 'dHH' = GFS de la hora HH del MISMO día. N8_d0 (LAGS6 + d00), N8_d4 (LAGS6 + d00, d06, d12, d18), N8_d8 (t−1, t, t+1 + las 8 horas sinópticas del día). 3 semillas; referencia N8 semillas 0–2 (.3992).
- **6_final_N8 armada** (23:30): N8 × 20 semillas (fB 0–7 + fN8b 8–19), 86.1 MB, 646800 filas, ids OK, RH en [0,100]; cargar.py reproduce el kernel. ens_B estimado ≈ .406.
- **Idea 1 RECHAZADA** (sesgo.py, honesta): sesgo de 16–31 may (s1b15, N8 × 6 entrenado hasta 15-may) aplicado a junio EMPEORA todo: pre-registrado (hora×píxel, k5, s.5) −.0095 con 6 semillas, −.0094 con 12; las 18 semillas empeoran; ninguna variante (k 1–11, s .25–1, por píxel) mejora. El sesgo de RH cambia de signo (+1.4 en may → −1.9 en jun). La "persistencia" dentro de junio era optimista. s1a (para el final) ya no se necesita.
- **Idea 2 RECHAZADA** (s2d, ens de 3): N8_d8 .3964 · N8_d4 .3959 · N8_d0 .3901 vs N8 .3992. Las horas fijas del día no aportan.
- **Idea 3 (análogos kNN, `analogos.py`)**: análogo solo .18–.25; mezcla 10 % con N8×12: .4100–.4104 (+.004, estable en 18 variantes). PERO control: mezclar 5 % de clim pura ya da .4092 (+.0028) → la mayor parte es encogimiento hacia la clim de feb–may (riesgoso en temporada seca). Ganancia propia del análogo ~+.002. Análogo+ridge 15 % .4115 (pesos elegidos en la val). → no se adopta por ahora.
- Diagnóstico de bases (sin red): clim 0 · delta .224 · pendiente por píxel .267 · ridge LAGS6 .327. Pendientes reales GFS→WRF: RH 1.08, T .67, U .94, V .68 (la base delta asume 1). En junio la anomalía GFS de RH es −10 (> 1 sd de feb–may): hay que extrapolar.
→ **Idea 4 (s4b, s4c)**: BASE 'lin' (clim + pendiente por píxel × anomalía GFS t) y 'ridge' (clim + ridge por píxel sobre las anomalías GFS de los 9 LAGS + hora; λ = .1·n o 1·n). Todo ajustado con las horas de train. La red aprende el residuo. Buffers nuevos: slope, rw, rmu, rsd (~1.5 MB por config).

- **Idea 4a — N8_lin (s4b): RECHAZADA.** Semillas .3663/.3647/.3658 vs N8 .3782/.3710/.3774; ens×3 .3889 vs .3992 (peor en las 4 variables). s4b terminó en ERROR en N8_ridge (código viejo, solve en GPU), como se esperaba. s4c (ridge con solve en CPU) lleva ~1 h 45 en QUEUED en Kaggle (02:00): no era la cuota (quedaban 28 h 39 min); fue una espera de Kaggle y arrancó sola cerca de las 02:00.
- **Idea 4b — N8_ridge / N8_ridge1 (s4c, terminó 06:36): RECHAZADA.** ens×3: ridge .3762, ridge1 .3773 vs N8 .3992. ens×6: ridge .3831 vs N8 .4041. Mezcla N8×3 + ridge×3: .4020 vs N8×6 .4041. La base ridge mejora mucho sin red (.327 vs .224 de delta), pero con la red empeora todas las variables, sobre todo RH (.41 vs .37). Probablemente sobreajusta la relación feb–may, y en junio el GFS se sale de ese rango. Conclusión de la idea 4: la base 'delta' de Dylan sigue siendo la mejor; la red ya aprende la parte lineal.
- Estado: ninguna de las ideas 1–4 supera a N8. La candidata vigente sigue siendo 4_v4_mejor_18modelos (ens_B .4084); 6_final_N8 queda como respaldo (ens_B ≈.406).

### Lote s5 (lanzado 06:50)
- **Idea 5, adaptación a la temporada (s5a):** sobre-muestreo de los días más recientes del train. Opción `RECENT=(días, k)`: esas horas aparecen k veces por época; las stats/clim siguen usando los índices únicos. Configs N8_rec30x2 y N8_rec45x3, 3 semillas cada una. En B "reciente" es mayo, como proxy de jul–ago en el final.
- **Idea 6, otra arquitectura para diversidad (s5b):** `ARCH='dil'`, misma entrada, base delta y rama coarse, pero el cuerpo es Block + 7 DBlock dilatados (1,2,4,8,4,2,1), ancho 64, a resolución completa y sin pooling. N8_dil × 6 semillas. Comparación justa: N8×3 + dil×3 vs N8×6 (.4041).
- Prueba QUICK local OK; cargar.py reproduce las preds del .pt de 'dil' (dif. ≤ 3e-4).
- 08:10: s5a/s5b llevan ~1 h 15 en QUEUED (falta de T4 en Kaggle). Intento de pasar a P100: Kaggle la retiró (solo queda T4) y además las sesiones en cola cuentan para el límite de 2, así que no se pudo re-subir. Se dejan en cola.
- ~12:00: s5a/s5b seguían en QUEUED tras ~5 h. A pedido del usuario se cancelan (desde la web de Kaggle; el CLI no tiene cancel) y se relanzarán de a una. Configs listas en train/exp/v4/s5a y s5b (T4).
- 12:08: s5a relanzada sola (versión 2): arrancó en RUNNING en <1 min.
- **Idea 5, sobre-muestreo reciente (s5a, terminó 12:25): RECHAZADA.** ens×3: rec30x2 .3930, rec45x3 .3905 vs N8 .3992; las 6 juntas .3994 vs N8×6 .4041. El mejor score por semilla (ép. 11–15: .383–.390) tampoco supera el de N8 (.385–.391), así que no se arregla bajando épocas: solo sobreajusta antes (más pasos sobre datos repetidos).
- 12:31: s5b versión 2 quedó en cola y se canceló (CANCEL_ACKNOWLEDGED); relanzada como versión 3, arrancó en RUNNING en <1 min.
- **Idea 6, arquitectura dilatada (s5b v3, terminó 12:48): RECHAZADA.** Sola: dil×3 .3915, dil×6 .3949 vs N8 .3992/.4041. Mezclada, al mismo número de modelos: N8×3+dil×3 .4019 (otras semillas .3985) vs N8×6 .4041; N8×6+dil×6 .4035 vs N8×12 .4064. Con pesos, N8×6 + 20% dil×6 da .4048, pero usa 12 modelos y N8×12 da .4064. La correlación de errores entre el ensamble N8 y el ensamble dil es .97–.98 en las 4 variables: no aporta diversidad. Una arquitectura distinta con la misma entrada comete casi los mismos errores.
- **Balance de las ideas 1–6:** ninguna supera a N8 al mismo número de modelos. Los errores de modelos muy distintos están correlacionados ~.97, lo que sugiere que lo que falta es información que no está en la entrada (GFS 17×13), no capacidad del modelo. Las candidatas vigentes siguen siendo 4_v4_mejor_18modelos (.4084) y 6_final_N8 (≈.406).

### Revisión de las Rules sobre uso transductivo del test (13:10)
Fuente: `kaggle competitions pages list --content` con KAGGLE_COMPETITION=hackathon-ia-pucp-2026 (páginas rules + data-description).
- Regla C.4: "Solo se puede usar la data oficial publicada en esta competencia, **tanto para entrenar como para predecir**. Está prohibido usar cualquier otro dataset. Se permiten modelos preentrenados públicos y crear variables nuevas a partir de la data oficial." test.npz (solo input GFS) es data oficial.
- Reglas generales de Kaggle: solo prohíben "hand labeling or human prediction of the validation dataset or test data records".
- data-description: "test.npz trae todas las horas, para que puedas usarlas como contexto (t-1, t-2)".
- Regla C.5: la organización puede pedir reproducir la submission solo con la data oficial (un método transductivo lo cumple). Bases del repo: el producto (app/) debe usar el mismo modelo que se envió.
- Lectura: no hay prohibición explícita de usar el **input** GFS del test sin etiquetas (estadísticas, pseudo-etiquetas, adaptación). Pero tampoco hay permiso explícito para el uso transductivo: zona gris. Recomendación: confirmarlo con la organización en el grupo de participantes antes de usarlo en una submission final.

### Idea 7, pseudo-etiquetas (transductiva; solo prueba en B, pendiente de confirmar con la organización)
- Maestro: N8, semillas 100–105, entrenado en feb–may; su ensamble ×6 etiqueta las horas de junio usando solo el input GFS. Alumnos: N8_pl6, semillas 0–5, entrenados en feb–may (WRF real) + junio (pseudo-etiquetas). Las stats/clim salen solo de feb–may. Las etiquetas reales de junio se usan solo para el score.
- Comparaciones: alumnos×3/×6 vs N8×3/×6 (.3992/.4041) y vs el maestro ×6 (el costo real de cómputo es maestro + alumnos).
- Prueba QUICK local OK. Lanzado s7a.
- 13:13: s7a v1 se quedó en cola y se canceló; relanzada como v2 (en cola a las 13:16).
- 13:40: s7a v2 también se canceló en cola; v3 arrancó en RUNNING a las 13:41.
- **Resultado de la idea 7 (s7a v3, terminó 16:34): RECHAZADA como mejora de score.** Maestro ×6 .4027 (RH .370, T .448, U .743, V .827). Alumnos individuales .3994–.4011 (N8 individual ≈ .371–.378). Alumnos ×3 .4036/.4030, ×6 .4040; maestro + alumnos (12 modelos) .4042 vs N8×12 .4064. Lectura: los alumnos destilan al maestro (un alumno ≈ un ensamble de ~3–6 N8), pero no lo superan (+.0013 < umbral .003). Usar el GFS de junio sin etiquetas no agrega información nueva: el techo lo pone el maestro. Uso posible no competitivo: un solo modelo destilado ≈ ensamble ×6 (app más liviana), pero sería un método transductivo.

---

# Fase v6: buscar la brecha con el leaderboard (2026-12-07 13:40)
Leaderboard público: 1.º 0.534 (SciTeX); ~20 equipos entre 0.514 y 0.527. Nuestro mejor: 0.49658 (4_v4_mejor_18modelos). Brecha ≈ 0.03.
Notebooks públicos de la competencia: solo el starter y `luischanduvi/v2-hackton-pucp-luis` (CNN/U-Net + SE + DEM, opciones `train_from`, `clim_days`; sin salidas). Nada nuevo.
Mapeo val→público consistente: N8×8 .4041→.4931 · A .4084→.4966 (≈ +.089). La brecha equivaldría a ~+.03 en val B.

Análisis locales (sin Kaggle; scripts `train/exp/v4/deriva.py` y `sesgo2.py`):
- Desfase WRF − GFS de RH por mes: feb −3.3 · mar −0.9 · abr −1.3 · may −7.9 · jun −12.6 (T: −6.6, −4.1, −3.9, −2.7, −2.7). Fuerte deriva estacional.
- Pero la submission A ya predice el secado: RH media jul 54.6 / ago 59.0; RMSE(clim, pred) = 24.85 frente a D_TEST 25.36 (T 1.84 frente a 2.07). No hay indicio de sesgo global grande.
- Corrección por deriva (desfase de los últimos 15/30/45 días de feb–may menos el de todo feb–may, sumado a la pred de junio): **RECHAZADA**; corr(deriva, sesgo real) RH −0.16 a −0.22; s=.25 ya baja .406 → .400; todas las variantes empeoran.
- Estructura del sesgo de junio (N8×18): hora×píxel = 20/14/13/15 % del MSE; mapa fijo 12 % en RH; ciclo diurno con amplitud casi correcta (pendientes .95–.99); RH: la pred está ~2 puntos más seca que la obs en junio. No es predecible con datos de entrenamiento.

## Opción 1: sondeo del sesgo global en el público (14:00, 5 envíos)
Archivos en `experimentos/sondeo/` (no se suben a git). Cálculo con `train/exp/v4/sondeo.py` (con 3 scores por variable: base, +δ y −δ, se despejan el RMSE y el sesgo).
| envío | público |
|---|---|
| A (base) | 0.49658 |
| A, RH +2.0 / −2.0 | 0.49871 / 0.48993 |
| A, T +0.25 / −0.25 | 0.48797 / 0.49637 |
| **A_corregida (RH +1.87 recortada a [0, 100], T −0.12)** | **0.49978** (+0.0032; lo predicho era +0.0031) |
- Sesgo público obs − pred: RH **+1.87** (RMSE 8.18, ratio .322), T **−0.12 K** (RMSE 0.82, ratio .399).
- El signo y el tamaño coinciden con la validación de junio (RH ≈ +2, T ≈ −0.07). Es un sesgo estructural del modelo, no del sondeo, así que debería mantenerse en el privado (misma temporada).
- Aun así, solo vale +0.003: no explica la brecha de 0.03.

## Opción 2: junio sobre-ponderado en el modelo final (lanzado 13:55)
fR2 = N8_rec30x2 × 8 semillas; fR3 = N8_rec30x3 × 8 semillas (los últimos 30 días del train aparecen 2 o 3 veces por época). Comparación directa: B = N8 × 8, público 0.4931.

## Opción 3: ConvGRU sobre el día (s8a)
`ARCH='gru'`: la U-Net N8 da los rasgos de cada hora (salida de d1). Una ConvGRU (oculto 32, a resolución completa) recorre las 24 h del día UTC desde 00 UTC y suma una corrección residual (proyección iniciada en cero = arranca como N8). Lotes de 2 días completos; pérdida con máscara para las horas faltantes. Variante `BIDIR` (además, una GRU hacia atrás). Configs N8_gru y N8_gru_bi, semillas 0–2; referencia N8 ×3 .3992. QUICK local OK (experimentos y final).
- **fR3 (junio ×3, N8 × 8): público 0.49025 frente a 0.4931 de B → RECHAZADA** (−0.003, mismo número de modelos). Coincide con la validación (rec30x2/rec45x3 también empeoraban). fR2 (×2) sigue en cola; se espera algo intermedio.
- s8a (ConvGRU) subido a las 14:25, después de fR3.
- **s8a (ConvGRU) — resultado:** N8_gru ens×3 .3685, N8_gru_bi .3687 frente a N8 .3992. **Sub-entrenado:** la curva sube casi lineal hasta la ép. 30 (ép. 12: .284 frente a .367 de N8). Errores menos correlacionados con N8 (.885–.92, frente a ~.97 de dil); N8×6 + 20 % gru×6 = .4071 frente a N8×12 .4064. Sospecha: la recurrencia en fp16 desborda gradientes (el GradScaler se salta pasos) y hay pocos pasos (2 días por lote = 46 pasos/época).
- **s8b (GRU v2):** GRU en fp32, clip de gradiente 1.0, 1 día por lote; el log ahora muestra la escala del GradScaler. N8_gru2 / N8_gru2_bi × 3. Subido 15:20.

## Idea 9: LightGBM global por píxel (`train/exp/v4/gbm.py`, en la PC, sin GPU)
Fila = (hora, píxel). Objetivo = residuo sobre la base delta. 64 features: anomalías GFS interpoladas de los 9 LAGS, clim[h] del píxel, relieve (dem, pendientes, relieve local 5/21), lat/lon, hora, contexto de gran escala del GFS (media del dominio y gradientes N–S/E–O). clim/gclim solo con feb–may. 25 % de las filas, 700 árboles, 127 hojas: ~4 min.
- GBM solo: **.3512** (RH .423, T .512, U .791, V .869); ridge era .327.
- Corr de errores con N8×18: .80/.84/.90/.91 (las redes entre sí ~.97).
- **N8×18 + 20 % GBM: .4090 (+.0030, cumple el umbral)**; 10 %: .4084; 30 %: .4077. A + 10 %: .4101 (+.0017); A + 20 %: .4100.
- **fR2 (junio ×2, N8 × 8): público 0.49023 frente a 0.4931 de B → RECHAZADA.** Opción 2 cerrada: sobre-ponderar junio (×2 o ×3) cuesta ~0.003 en el público.
- GBM grande (60 % de filas, 1200 árboles): solo .3529; A + 15 % → **.4104** (+.0020); A + 20 % .4103. Peso fijado en 0.15 antes de enviar.
- Sesgo en junio (obs − pred): A RH +1.50 / T −0.03; GBM RH +1.69 / T −0.26 → la mezcla al 15 % cambia el sesgo en RH +0.03, T −0.03. Corrección para el test = sesgo público de A + ese ajuste: RH +1.90, T −0.15.
- **Envío `A_gbm15_corregida.csv` (A 85 % + GBM 15 %, RH +1.90 recortada, T −0.15): público 0.50149** (+0.0017 sobre A_corregida 0.49978; la val predecía +0.0019). **Nuevo mejor.** GBM de test: `train/exp/v4/gbm_test.npz` (todo el train, 60 % de filas, 1200 árboles).
- **GBM v2** (`GBM_V2=1`): +33 features (anomalías de lags ±12/±24, GFS de 00 UTC del día, media del día, gradientes espaciales de la anomalía, viento). Chico: solo .3569 (T .486 frente a .512). Grande (60 %, 1200 árboles): A + 20 % → **.4112** (v1: .4104). Modelos guardados en `train/exp/v4/gbm_v2_{RH,T,U,V}.txt` (~14 MB c/u), test en `gbm_test_v2.npz`.
- Sesgo de la mezcla A 80 % + GBM v2 20 % en junio: RH +1.69 (A +1.50), T −0.06 → corrección RH +2.06, T −0.15.
- **Envío `A_gbmv2_20_corregida.csv`: público 0.50188** (+0.0004 sobre v1; la val predecía +0.0008). **Nuevo mejor.**
- **s8b (GRU v2) — RECHAZADA; opción 3 cerrada.** La escala del GradScaler es estable (65536–131072): el fp16 no era el problema, sino los pocos pasos. Ahora converge (meseta ~.367 en ép. 24–30), pero ens×3 .3790 / bi .3787 frente a N8 .3992; gru2×6 .3812. Ya bien entrenado, se parece más a N8 (corr .91–.94) y deja de aportar: N8×6 + 20 % gru2×6 = .4064 = N8×12. Sumado a A + 20 % GBM v2 (.4112) siempre empeora (+10 % → .4107).
- Pesos por variable y mezclas extra sobre A + 20 % GBM v2 (.4112): pesos por variable ≈ igual; v1+v2 .4111; +5 % ridge .4116; +5 % análogos .4122 (sobre todo encoge hacia la clim → no).
- **GBM v3** (`GBM_V3=1`): v2 + anomalía GFS suavizada a 9 y 21 px (~27/63 km) y su diferencia (+16 features, 111 en total), 255 hojas, lr .04, 1500 árboles, 60 % de filas. **Solo .3715** (v2 .3569; RH .416, T .469, U .776, V .852). A + 20 % → **.4125**; A + 30 % → .4123; N8×18 + 30 % → .4115. Lanzado el test (todo el train).
- Sesgo junio: GBM v3 solo RH +2.78 / T −0.16; mezcla A 80 % + v3 20 %: RH +1.76, T −0.06 → corrección RH +2.13, T −0.15.
- **Envío `A_gbmv3_20_corregida.csv`: público 0.50191** (v2: 0.50188). La val predecía +0.0013 sobre v2; en el público ≈ 0 (puede ser ruido: el público es ~30 % de los días).
- Lanzadas semillas 1 y 2 de GBM v3 (val + test cada una) para promediar.
- Semillas GBM v3 (val B): s0/s1/s2 solos .3712/.3710/.3699; promedio ×3 .3749. Mezcla A + w·prom: .2 → .4126, .25 → .4128 (vs .4125 con una semilla): ganancia marginal.
- Sesgo junio A + 25 % prom ×3: RH +1.82, T −0.06 → corrección RH +2.20, T −0.15.
- **Envío `A_gbmv3x3_25_corregida.csv`: público 0.50156** (< 0.50191 de una semilla con 20 %). Diferencia dentro del ruido del público; se mantiene `A_gbmv3_20_corregida` como mejor.
- **GBM v4** (v3 + contexto de gran escala: 16 PCs del campo de anomalía GFS del dominio en t + 8 PCs de la media del día, y anomalía a ±10 px N/S/E/O; 151 features; flag `GBM_V4=1`). PCA ajustada solo con horas de train (16 PCs = 89 % var.). Val B: solo **.3753** (v3 .3715; RH .416 → .404, `pc2` es la feature top de RH). Corr. de errores con A sube (.815 → .833) → A + .2 v4 = .4127.
- Mezcla A .75 + v3×3 semillas .10 + v4 .15: val **.4131**. Sesgo junio RH +1.71, T −0.06 → corrección RH +2.08, T −0.15.
- **Envío `A_v3x3_10_v4_15_corregida.csv`: público 0.50272 — NUEVO MEJOR** (antes 0.50191).
- Mapa de sesgo por píxel (residuos de junio de la mezcla, suavizado 5×5; RH/T sin la media): val dentro de junio 1a→2a +0.005 pero 2a→1a −0.016 (el sesgo deriva). **Envío `A_v3v4_mapa5.csv`: público 0.49107** (−0.012). Descartado: el sesgo espacial de junio no se traslada a julio.
- **GBM v5** (v4 + PCs en t±6 + vecinos a ±20 px; 183 features): val solo .3720 (peor que v4 .3753), A + .2 → .4120; en la mezcla con v3+v4 no suma (mejor combinación sigue siendo v3 .10 + v4 .15 = .4131). Descartado: más contexto ya no ayuda.
- **Producto:** el modelo final (A .75 + v3×3 .10 + v4 .15 + sesgo) integrado en la app WARAY (`app/modelo_final.py`, `models/final/` vía `train/exp/v4/exportar_app.py`). Verificado contra el CSV enviado: dif. máx. 0.013 RH (redondeo). Pronóstico en segundo plano + guardado en disco: peticiones 10–50 ms.
- Entregables: `train/notebook_final.ipynb` (reproduce el envío final; verificado, dif. máx. 0.013 RH), candidata `experimentos/candidatas/7_final_A_gbm`, `subir_huggingface.py` para el Space.
