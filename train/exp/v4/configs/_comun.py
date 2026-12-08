BASE_CFG = dict(
    LAGS=[-2, -1, 0], WIDTH=48, EPOCHS=30, BATCH=32, LR=1e-3, WD=1e-4,
    LOSS='rmse', LOSS_W=None, EMA=0.998, BASE='clim', NOISE=0.0, DROPOUT=0.0, TERRAIN=False,
)
N1 = dict(BASE='delta', WD=1e-2, NOISE=0.05, DROPOUT=0.1)
LAGS6 = [-6, -3, -2, -1, 0, 1, 2, 3, 6]
N8 = {**N1, 'LAGS': LAGS6}                      # base de Dylan (ens_B 0.3946)
ALL_EXPS = {
    'N8': N8,
    'N8_e20': {**N8, 'EPOCHS': 20},
    'N8_e24': {**N8, 'EPOCHS': 24},
    'N8_swa18': {**N8, 'SWA_FROM': 18},
    'N8_lags12': {**N8, 'LAGS': [-12, -9, -6, -3, -2, -1, 0, 1, 2, 3, 6, 9, 12]},
    'N8_lagsall': {**N8, 'LAGS': list(range(-6, 7))},
    'N8_w64': {**N8, 'WIDTH': 64},
    'N8_terr': {**N8, 'TERRAIN': True},
    'N8_regf': {**N8, 'WD': 5e-2, 'NOISE': 0.1, 'DROPOUT': 0.2},
    'N8_lossmet': {**N8, 'LOSS_W': 'metric'},
    'N8_mse': {**N8, 'LOSS': 'mse'},
    'N8_lr2': {**N8, 'LR': 2e-3},
    # lote 2: SWA + diversidad
    'N8_w64_swa18': {**N8, 'WIDTH': 64, 'SWA_FROM': 18},
    'N8_e20_swa12': {**N8, 'EPOCHS': 20, 'SWA_FROM': 12},
    'N1_swa18': {**N1, 'SWA_FROM': 18},
    'N8_ema999': {**N8, 'EMA': 0.999},
    'N8_w32_swa18': {**N8, 'WIDTH': 32, 'SWA_FROM': 18},
    'N8_clim_swa18': {**N8, 'BASE': 'clim', 'SWA_FROM': 18},
    'N8_e40_swa20': {**N8, 'EPOCHS': 40, 'SWA_FROM': 20},
    'N8_lags5_swa18': {**N8, 'LAGS': [-2, -1, 0, 1, 2], 'SWA_FROM': 18},
    # lote 3: bagging por días y más semillas de N8
    'N8_bag80': {**N8, 'BAG': 0.8},
    'N8_swa18_bag80': {**N8, 'SWA_FROM': 18, 'BAG': 0.8},
    'N8_mse_swa18': {**N8, 'LOSS': 'mse', 'SWA_FROM': 18},
    'N8_lr2_swa18': {**N8, 'LR': 2e-3, 'SWA_FROM': 18},
    # fase v5: GFS de horas fijas del mismo día (el WRF se reinicia a 00 UTC)
    'N8_d0': {**N8, 'LAGS': LAGS6 + ['d00']},
    'N8_d4': {**N8, 'LAGS': LAGS6 + ['d00', 'd06', 'd12', 'd18']},
    'N8_d8': {**N8, 'LAGS': [-1, 0, 1] + ['d00', 'd03', 'd06', 'd09', 'd12', 'd15', 'd18', 'd21']},
    # idea 4: base lineal ajustada (la red aprende el residuo)
    'N8_lin': {**N8, 'BASE': 'lin'},
    'N8_ridge': {**N8, 'BASE': 'ridge', 'RIDGE_LAM': 0.1},
    'N8_ridge1': {**N8, 'BASE': 'ridge', 'RIDGE_LAM': 1.0},
    # idea 5: sobre-muestreo de días recientes (temporada seca)
    'N8_rec30x2': {**N8, 'RECENT': (30, 2)},
    'N8_rec45x3': {**N8, 'RECENT': (45, 3)},
    'N8_rec30x3': {**N8, 'RECENT': (30, 3)},
    # idea 6: otra arquitectura (convs dilatadas a resolución completa) para diversidad
    'N8_dil': {**N8, 'ARCH': 'dil'},
    # idea 7 (transductiva, pendiente de confirmar con la organización): pseudo-etiquetas sobre el input sin etiqueta
    'N8_pl6': {**N8, 'PSEUDO': 6},
    # idea 8 (opción 3): ConvGRU sobre las horas del día (el WRF se reinicia a 00 UTC)
    'N8_gru': {**N8, 'ARCH': 'gru'},
    'N8_gru_bi': {**N8, 'ARCH': 'gru', 'BIDIR': True},
    'N8_gru2': {**N8, 'ARCH': 'gru', 'GRU_DAYS': 1, 'CLIP': 1.0},
    'N8_gru2_bi': {**N8, 'ARCH': 'gru', 'BIDIR': True, 'GRU_DAYS': 1, 'CLIP': 1.0},
}
SEEDS = [0, 1, 2]
FINAL_MEMBERS = {}
MODE = 'experimentos'
