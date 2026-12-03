"""Idea 3: análogos (kNN) en esquema B. Para cada hora de junio se buscan las K horas de feb–may más parecidas
(misma hora UTC ±1) según el GFS (ventana LAGS, normalizado, PCA) y se promedia su anomalía WRF − clim (o su WRF).
Se mezcla con el ensamble N8 (mismo número de redes que la referencia).
    python train/exp/v4/analogos.py
"""
import sys, importlib.util, io, contextlib, pathlib
import numpy as np, pandas as pd
V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
tr = np.load(an.RAIZ / 'data' / 'train.npz'); X = tr['X'].astype(np.float32)
ts = an.TS; pos = {k: i for i, k in enumerate(ts)}
def lag_idx(L):
    out = []
    for i, k in enumerate(ts):
        s, idx = int(np.sign(L)), i
        for step in range(abs(L), 0, -1):
            c = pos.get(k + pd.Timedelta(hours=s * step))
            if c is not None: idx = c; break
        out.append(idx)
    return np.array(out)

H, itr, iva, Y, clim = an.H, an.itr, an.iva, an.Y, an.clim
Pnn = {n: np.mean([an.P[f'N8__s{s}'] for s in range(n)], 0) for n in (6, 12)}
for lags in ([0], [-3, 0, 3], [-6, -3, 0, 3, 6]):
    F = np.concatenate([X[lag_idx(L)] for L in lags], -1)                 # (N,17,13,4·L)
    # anomalía del GFS respecto de su clim horaria (feb–may), normalizada por variable
    gcl = np.stack([F[itr][H[itr] == h].mean(0) for h in range(24)])
    A = F - gcl[H]
    A = A / A[itr].std((0, 1, 2))
    Z = A.reshape(len(A), -1)
    mu = Z[itr].mean(0); U, S, Vt = np.linalg.svd(Z[itr] - mu, full_matrices=False)
    for npc in (20, 50):
        C = (Z - mu) @ Vt[:npc].T                                             # (N,npc)
        Ya = Y - clim[H]                                                      # anomalía WRF
        for K in (10, 30, 60):
            pred = np.empty((len(iva), 70, 35, 4), np.float32)
            for j, i in enumerate(iva):
                dh = np.abs(H[itr] - H[i]); dh = np.minimum(dh, 24 - dh)
                cand = itr[dh <= 1]
                d = ((C[cand] - C[i]) ** 2).sum(1)
                nn = cand[np.argsort(d)[:K]]
                pred[j] = clim[H[i]] + Ya[nn].mean(0)
            pred[..., 0] = pred[..., 0].clip(0, 100)
            s, r = an.score(pred)
            line = f'lags {lags} pcs {npc} K {K}: análogo {s:.4f} {np.round(r, 3)} · mezcla con N8×6/×12:'
            for w in (0.1, 0.2, 0.3):
                line += f' w{w}→{an.score((1 - w) * Pnn[6] + w * pred)[0]:.4f}/{an.score((1 - w) * Pnn[12] + w * pred)[0]:.4f}'
            print(line, flush=True)
            np.save(V4 / f'analogo_val_L{len(lags)}_p{npc}_K{K}.npy', pred.astype(np.float16))
