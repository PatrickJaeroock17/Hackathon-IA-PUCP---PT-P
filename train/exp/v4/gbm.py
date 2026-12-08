"""
Idea 9: LightGBM global por píxel (otra familia, para ensamblar con las U-Net).
Fila = (hora, píxel WRF). Objetivo = residuo sobre la base delta (Y − clim[h] − anomalía GFS interpolada en t).
Features: anomalías GFS interpoladas de los 9 LAGS, clim[h] del píxel, relieve, lat/lon, hora,
contexto de gran escala del GFS en t (media del dominio y gradientes N–S / E–O).

    python train/exp/v4/gbm.py val            # esquema B: train feb–may, val junio; guarda gbm_val.npy y mezcla con N8 / A
    python train/exp/v4/gbm.py test           # todo el train → test (horas evaluadas); guarda gbm_test.npz
"""
import sys, io, contextlib, importlib.util, time
from pathlib import Path
import numpy as np, pandas as pd, torch, torch.nn.functional as F
import lightgbm as lgb, os
V5 = os.environ.get('GBM_V5') == '1'          # v4 + PCs en t±6 y vecinos a ±20 px
V4G = os.environ.get('GBM_V4') == '1' or V5        # v3 + patrón sinóptico (PCA del dominio) + vecinos a ±10 px
V3 = os.environ.get('GBM_V3') == '1' or V4G          # v2 + anomalía suavizada a varias escalas + árboles más grandes
V2 = os.environ.get('GBM_V2') == '1' or V3          # features extra: lags ±12/±24, GFS 00 UTC del día, media del día, gradientes, viento
SEED = int(os.environ.get('GBM_SEED', '0'))  # semilla: muestra de filas + LightGBM (0 = la de siempre)
TAG = ('_v5' if V5 else '_v4' if V4G else '_v3' if V3 else ('_v2' if V2 else '')) + (f'_s{SEED}' if SEED else '')

MODO = sys.argv[1] if len(sys.argv) > 1 else 'val'
FRAC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25     # fracción de filas de train usadas
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 700
V4 = Path(__file__).resolve().parent
RAIZ = V4.parents[2]
tr, te, st = (np.load(RAIZ / 'data' / f) for f in ['train.npz', 'test.npz', 'static.npz'])
Xtr, Ytr, ttr = tr['X'], tr['Y'].astype(np.float32), tr['times'].astype(str)
Xte, tte = te['X'], te['times'].astype(str)
LAGS = [-6, -3, -2, -1, 0, 1, 2, 3, 6]
hour = lambda t: np.array([int(k[-2:]) for k in t])

glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
g = torch.tensor(np.stack([(LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1,
                           (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1], -1)[None], dtype=torch.float32)
interp = lambda X: F.grid_sample(torch.tensor(X).permute(0, 3, 1, 2), g.expand(len(X), -1, -1, -1),
                                 align_corners=True).permute(0, 2, 3, 1).numpy()

def lag_idx(t, lags=LAGS):
    """(n, L) índice de la hora t+L (si falta, la más cercana hacia t), igual que windows() de codigo.py."""
    ts = pd.to_datetime(t, format='%Y%m%d%H'); pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(t), len(lags)), np.int64)
    for i, k in enumerate(ts):
        for j, L in enumerate(lags):
            s, idx = int(np.sign(L)), i
            for step in range(abs(L), 0, -1):
                c = pos.get(k + pd.Timedelta(hours=s * step))
                if c is not None:
                    idx = c; break
            out[i, j] = idx
    return out

dem = st['dem'].astype(np.float32)
def box(a, k):
    p = k // 2
    c = np.pad(np.pad(a, p, mode='edge').cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
dzdy, dzdx = np.gradient(dem)
STATIC = np.stack([dem, dzdy, dzdx, LAT, LON, dem - box(dem, 5), dem - box(dem, 21)], -1).astype(np.float32)  # (70,35,7)
SNAMES = ['dem', 'dzdy', 'dzdx', 'lat', 'lon', 'rel5', 'rel21']
V = ['RH', 'T', 'U', 'V']

PCA = {}
def sinop(GA):
    """campo de anomalía submuestreado (n, 14*7*4) normalizado por variable"""
    a = GA[:, ::5, ::5] / PCA['sd']
    return a.reshape(len(a), -1)

def feats(X, t, GI, clim, gclim):
    """→ F (n,70,35,nf) float32, base (n,70,35,4)."""
    h = hour(t); n = len(t); li = lag_idx(t)
    parts, names = [], []
    for j, L in enumerate(LAGS):
        a = GI[li[:, j]] - gclim[h[li[:, j]]]
        parts.append(a); names += [f'ga{L}_{v}' for v in V]
    base = clim[h] + GI - gclim[h]
    parts.append(clim[h]); names += [f'clim_{v}' for v in V]
    parts.append(np.broadcast_to(STATIC, (n, 70, 35, 7))); names += SNAMES
    ang = 2 * np.pi * h / 24
    hh = np.stack([np.sin(ang), np.cos(ang), h], -1).astype(np.float32)
    parts.append(np.broadcast_to(hh[:, None, None], (n, 70, 35, 3))); names += ['hs', 'hc', 'h']
    ctx = np.concatenate([X.mean((1, 2)), X[:, :5].mean((1, 2)) - X[:, -5:].mean((1, 2)),
                          X[:, :, -4:].mean((1, 2)) - X[:, :, :4].mean((1, 2))], -1).astype(np.float32)   # (n,12)
    parts.append(np.broadcast_to(ctx[:, None, None], (n, 70, 35, 12)))
    names += [f'dom_{v}' for v in V] + [f'gNS_{v}' for v in V] + [f'gEO_{v}' for v in V]
    if V2:
        GA = GI - gclim[h]                                           # anomalía en cada hora
        l2 = lag_idx(t, [-24, -12, 12, 24])
        for j, L in enumerate([-24, -12, 12, 24]):
            parts.append(GA[l2[:, j]]); names += [f'ga{L}_{v}' for v in V]
        day = np.array([k[:8] for k in t]); ud, inv = np.unique(day, return_inverse=True)
        pos = {k: i for i, k in enumerate(t)}
        i00 = np.array([pos.get(d + '00', i) for i, d in enumerate(day)])
        parts.append(GA[i00]); names += [f'd00_{v}' for v in V]
        dm = np.stack([GA[inv == u].mean(0) for u in range(len(ud))])
        parts.append(dm[inv]); names += [f'dmean_{v}' for v in V]
        gy, gx = np.gradient(GA, axis=(1, 2))
        parts += [gy, gx]; names += [f'gy_{v}' for v in V] + [f'gx_{v}' for v in V]
        parts.append(np.hypot(GI[..., 2], GI[..., 3])[..., None]); names += ['ws']
    if V3:
        for k in (9, 21):                                            # ~27 km y ~63 km
            sm = np.stack([np.stack([box(GA[i, ..., c], k) for c in range(4)], -1) for i in range(n)])
            parts += [sm, GA - sm]; names += [f'sm{k}_{v}' for v in V] + [f'hp{k}_{v}' for v in V]
    if V4G:
        def bc(z): return np.broadcast_to(z[:, None, None], (n, 70, 35, z.shape[1]))
        zt = (sinop(GA) - PCA['mu']) @ PCA['W'][:, :16]
        zd = (sinop(dm[inv]) - PCA['mu']) @ PCA['W'][:, :8]
        parts += [bc(zt), bc(zd)]; names += [f'pc{i}' for i in range(16)] + [f'pcd{i}' for i in range(8)]
        P = np.pad(GA, ((0, 0), (10, 10), (10, 10), (0, 0)), mode='edge')
        for nm, (dy, dx) in {'N': (20, 10), 'S': (0, 10), 'E': (10, 20), 'O': (10, 0)}.items():
            parts.append(P[:, dy:dy + 70, dx:dx + 35]); names += [f'nb{nm}_{v}' for v in V]
        if V5:
            zs = (sinop(GA) - PCA['mu']) @ PCA['W'][:, :8]
            lp = lag_idx(t, [-6, 6])
            parts += [bc(zs[lp[:, 0]]), bc(zs[lp[:, 1]])]; names += [f'pcm6_{i}' for i in range(8)] + [f'pcp6_{i}' for i in range(8)]
            P = np.pad(GA, ((0, 0), (20, 20), (20, 20), (0, 0)), mode='edge')
            for nm, (dy, dx) in {'N': (40, 20), 'S': (0, 20), 'E': (20, 40), 'O': (20, 0)}.items():
                parts.append(P[:, dy:dy + 70, dx:dx + 35]); names += [f'nb2{nm}_{v}' for v in V]
    return np.concatenate(parts, -1).astype(np.float32), base.astype(np.float32), names

def ajustar(itr, Xev, tev, GIev):
    h = hour(ttr)
    GItr = interp(Xtr)
    clim = np.stack([Ytr[itr][h[itr] == k].mean(0) for k in range(24)]).astype(np.float32)
    gclim = np.stack([GItr[itr][h[itr] == k].mean(0) for k in range(24)]).astype(np.float32)
    if V4G:                                                          # PCA del patrón de gran escala, solo horas de entrenamiento
        GA = (GItr - gclim[h])[itr]
        PCA['sd'] = GA.std((0, 1, 2)) + 1e-6
        Z = sinop(GA); PCA['mu'] = Z.mean(0)
        _, sv, Vt = np.linalg.svd(Z - PCA['mu'], full_matrices=False); PCA['W'] = Vt[:16].T
        print('PCA var expl. 16:', np.round((sv[:16] ** 2).sum() / (sv ** 2).sum(), 3), flush=True); del GA, Z
    # las anomalías de los lags usan GI de todo el train (solo input GFS); la clim/gclim solo las horas de entrenamiento
    Ftr, Btr, names = feats(Xtr, ttr, GItr, clim, gclim)
    Fev, Bev, _ = feats(Xev, tev, GIev, clim, gclim)
    rng = np.random.RandomState(SEED)
    msk = rng.rand(len(itr), 70, 35) < FRAC
    A = Ftr[itr][msk]; R = (Ytr[itr] - Btr[itr])[msk]
    print(f'train filas {len(A):,} × {A.shape[1]} features · eval {Fev.shape[0] * 2450:,}', flush=True)
    del Ftr
    Fe = Fev.reshape(-1, Fev.shape[-1])
    pred = Bev.copy()
    for v in range(4):
        t0 = time.time()
        prm = dict(objective='regression', learning_rate=0.04 if V3 else 0.05, num_leaves=255 if V3 else 127, min_data_in_leaf=200,
                   bagging_fraction=0.8, bagging_freq=1, feature_fraction=0.7, lambda_l2=1.0,
                   num_threads=int(os.environ.get('GBM_THREADS', '16')), verbose=-1, seed=SEED)
        m = lgb.train(prm, lgb.Dataset(A, R[:, v], free_raw_data=True), num_boost_round=ROUNDS)
        pred[..., v] += m.predict(Fe).reshape(Fev.shape[:3]).astype(np.float32)
        if MODO == 'test':
            m.save_model(str(V4 / f'gbm{TAG}_{V[v]}.txt'))
        imp = sorted(zip(m.feature_importance('gain'), names), reverse=True)[:8]
        print(f'  {V[v]}: {time.time() - t0:.0f}s · top {[n for _, n in imp]}', flush=True)
    pred[..., 0] = pred[..., 0].clip(0, 100)
    return pred

if MODO == 'val':
    spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
    with contextlib.redirect_stdout(io.StringIO()):
        an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
    GIva = interp(Xtr)[an.iva]
    p = ajustar(an.itr, Xtr[an.iva], ttr[an.iva], GIva)
    np.save(V4 / f'gbm_val{TAG}_{FRAC}_{ROUNDS}.npy', p.astype(np.float16))
    s, r = an.score(p); print(f'GBM solo: {s:.4f} {np.round(r, 3)}')
    N8 = np.mean([an.P[f'N8__s{s}'] for s in range(18)], 0)
    A = np.mean([an.P[f'{c}__s{s}'] for c in ['N8_swa18', 'N8_mse_swa18', 'N8_lr2_swa18', 'N8_e40_swa20', 'N8_lr2', 'N8_mse']
                 for s in range(3)], 0)
    for nombre, Q in [('N8x18', N8), ('A', A)]:
        e = (Q - an.Yva).reshape(-1, 4); eg = (p - an.Yva).reshape(-1, 4)
        corr = [np.corrcoef(e[::50, v], eg[::50, v])[0, 1] for v in range(4)]
        print(f'{nombre}: {an.score(Q)[0]:.4f} · corr de errores con GBM {np.round(corr, 3)}')
        for w in [0.1, 0.2, 0.3, 0.4]:
            s, r = an.score((1 - w) * Q + w * p)
            print(f'   + {w:.1f} GBM: {s:.4f} {np.round(r, 3)}')
else:
    pos = {k: i for i, k in enumerate(tte)}
    ev = np.array([pos[k] for k in tte if int(k[-2:]) % 3 == 0])
    p = ajustar(np.arange(len(ttr)), Xte, tte, interp(Xte))[ev]
    np.savez_compressed(V4 / f'gbm_test{TAG}.npz', eval_t=tte[ev], pred=p.astype(np.float32))
    print('guardado gbm_test.npz', p.shape)
