"""Carga un ensamble v4 (.pt) y predice; sirve de referencia para la app y para verificar las candidatas.

    python train/exp/v4/cargar.py <modelo.pt> [test_preds.npz]    # verifica contra las predicciones del kernel

Formato del .pt: {config: dict(cfg, buffers={nombre: tensor fp32}, state_dicts=[params fp16, ...])}.
Entrada del modelo: GFS físico de las horas t + cfg['LAGS'] → (B, L, 17, 13, 4), fila 0 = norte; hora UTC (B,).
"""
import sys, re, pathlib
import numpy as np, pandas as pd, torch

src = (pathlib.Path(__file__).with_name('codigo.py')).read_text(encoding='utf-8')
# Trae solo las clases Block y Downscaler (sin datos ni entrenamiento)
ns = {}
exec('import numpy as np, torch, torch.nn as nn, torch.nn.functional as F\n' +
     src[src.index('class Block'):src.index('Y_all = ')], ns)
Downscaler = ns['Downscaler']

def cargar(ruta):
    ck = torch.load(ruta, map_location='cpu', weights_only=False)
    modelos = []
    for name, c in ck.items():
        bufs = {k: v.float() for k, v in c['buffers'].items()}
        for sd in c['state_dicts']:
            m = Downscaler(c['cfg'], {k: v.numpy() for k, v in bufs.items()})
            m.load_state_dict({**{k: v.float() for k, v in sd.items()}, **bufs})
            modelos.append((name, c['cfg']['LAGS'], m.eval()))
    return modelos

def windows(X, t, lags):
    ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(X), len(lags)) + X.shape[1:], np.float32)
    for i, k in enumerate(ts):
        for j, L in enumerate(lags):
            if isinstance(L, str):          # 'dHH': hora HH UTC del mismo día
                L = int(L[1:]) - k.hour
            s, idx = int(np.sign(L)), i
            for step in range(abs(L), 0, -1):
                c = pos.get(k + pd.Timedelta(hours=s * step))
                if c is not None: idx = c; break
            out[i, j] = X[idx]
    return out

@torch.no_grad()
def predecir(modelos, X, t, idx):
    h = torch.tensor([int(k[-2:]) for k in t])[idx]
    W = {}
    ps = []
    for name, lags, m in modelos:
        if tuple(lags) not in W:
            W[tuple(lags)] = torch.tensor(windows(X, t, lags))[idx]
        ps.append(torch.cat([m.predict(W[tuple(lags)][s:s + 64], h[s:s + 64]) for s in range(0, len(idx), 64)]).numpy())
    return np.mean(ps, 0), ps

if __name__ == '__main__':
    raiz = pathlib.Path(__file__).resolve().parents[3]
    te = np.load(raiz / 'data' / 'test.npz'); X, t = te['X'], te['times'].astype(str)
    modelos = cargar(sys.argv[1])
    print(len(modelos), 'modelos:', sorted({n for n, _, _ in modelos}))
    if len(sys.argv) > 2:
        ref = np.load(sys.argv[2])
        ev = np.array([i for i, k in enumerate(t) if int(k[-2:]) % 3 == 0])
        sel = ev[:24]                                     # primeras 24 horas evaluadas (rápido)
        _, ps = predecir(modelos, X, t, sel)
        keys = [k for k in ref.files if k != 'eval_t']
        for k, p in zip(keys, ps):
            d = np.abs(p - ref[k][:24]).max(axis=(0, 1, 2))
            print(f'{k}: dif. máx. por variable {np.round(d, 4)}')
