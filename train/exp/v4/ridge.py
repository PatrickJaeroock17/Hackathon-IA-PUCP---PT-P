"""Ridge por píxel y variable (otra familia de modelo) y mezcla con el ensamble de redes, en esquema B.
Entradas por píxel: GFS interpolado bilineal (4 vars × LAGS) menos clim_GFS de la hora + sin/cos de la hora.
Objetivo: Y − clim[h]. Todo se ajusta solo con feb–may.
    python train/exp/v4/ridge.py "N8,N8_e20,N8_w64,N8_mse"
"""
import sys, importlib.util, pathlib
import numpy as np, pandas as pd, torch, torch.nn.functional as F

V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); argv = sys.argv; sys.argv = [argv[0]]
an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an); sys.argv = argv
RAIZ = V4.parents[2]
tr, st = np.load(RAIZ / 'data' / 'train.npz'), np.load(RAIZ / 'data' / 'static.npz')
X, t = tr['X'], tr['times'].astype(str)
LAGS = [-6, -3, -2, -1, 0, 1, 2, 3, 6]

glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
gy = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
gx = (LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
G = torch.tensor(np.stack([gx, gy], -1)[None], dtype=torch.float32)
def interp(Xa):
    x0 = torch.tensor(Xa).permute(0, 3, 1, 2)
    return F.grid_sample(x0, G.expand(len(x0), -1, -1, -1), align_corners=True).permute(0, 2, 3, 1).numpy()
GI = interp(X)                                               # (N,70,35,4)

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

H, itr, iva, Y = an.H, an.itr, an.iva, an.Y
gclim = np.stack([GI[itr][H[itr] == k].mean(0) for k in range(24)])
clim = an.clim
def feats(idx):
    F_ = [GI[lag_idx(L)[idx]] - gclim[H[idx]] for L in LAGS]           # anomalías GFS (n,70,35,4) cada una
    ang = 2 * np.pi * H[idx] / 24
    hh = np.broadcast_to(np.stack([np.sin(ang), np.cos(ang)], -1)[:, None, None, :], (len(idx), 70, 35, 2))
    return np.concatenate(F_ + [hh, np.ones((len(idx), 70, 35, 1), np.float32)], -1).astype(np.float32)  # (n,70,35,39)

Ftr, Fva = feats(itr), feats(iva)
mu, sd = Ftr[..., :-1].mean(0), Ftr[..., :-1].std(0) + 1e-6
Ftr[..., :-1] = (Ftr[..., :-1] - mu) / sd; Fva[..., :-1] = (Fva[..., :-1] - mu) / sd
A = (Y[itr] - clim[H[itr]]).astype(np.float32)                         # (n,70,35,4)
Xp = torch.tensor(Ftr).permute(1, 2, 0, 3).reshape(2450, len(itr), -1)    # (pix,n,f)
XtX = Xp.transpose(1, 2) @ Xp
XtY = Xp.transpose(1, 2) @ torch.tensor(A).permute(1, 2, 0, 3).reshape(2450, len(itr), 4)
Xv = torch.tensor(Fva).permute(1, 2, 0, 3).reshape(2450, len(iva), -1)
I = torch.eye(XtX.shape[-1])
ks = [k for c in argv[1].split(',') for k in an.cfgs[c]]
Pnn = np.mean([an.P[k] for k in ks], 0)
print(f'redes ({len(ks)} modelos): {an.score(Pnn)[0]:.4f}')
for lam in [10, 100, 1000]:
    Wr = torch.linalg.solve(XtX + lam * len(itr) / 1000 * I, XtY)
    pr = (Xv @ Wr).reshape(70, 35, len(iva), 4).permute(2, 0, 1, 3).numpy() + clim[H[iva]]
    pr[..., 0] = pr[..., 0].clip(0, 100)
    s, r = an.score(pr)
    line = f'ridge λ={lam}: {s:.4f} {np.round(r, 3)} · mezcla w_ridge:'
    for w in [0.1, 0.2, 0.3]:
        line += f' {w}→{an.score((1 - w) * Pnn + w * pr)[0]:.4f}'
    print(line, flush=True)
    np.save(V4 / f'ridge_val_l{lam}.npy', pr.astype(np.float16))
