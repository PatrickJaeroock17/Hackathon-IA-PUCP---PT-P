"""
Modelo final del equipo para el producto: el MISMO del mejor envío de Kaggle (público 0.50272).

    Y = 0.75 · (promedio de 18 U-Net) + 0.10 · (LightGBM v3, promedio de 3 semillas) + 0.15 · (LightGBM v4)
    RH += 2.08 (recortada a [0, 100]) · T −= 0.15        (corrección de sesgo, calibrada en junio y en el público)

Archivos en models/final/ (los arma train/exp/v4/exportar_app.py).
Misma interfaz que el Downscaler anterior de la app:

    ds = DownscalerFinal()
    Y, tY, M = ds.predecir(X, times, members=True)   # X (H, 17, 13, 4) GFS físico, fila 0 = norte; times 'YYYYMMDDHH' UTC
                                                     # M = las 18 U-Net (para la incertidumbre)
El código de las features del GBM es copia de train/exp/v4/gbm.py (feats con V2, V3 y V4).
"""
import gzip, importlib.util, os, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import lightgbm as lgb

RUTA = Path(__file__).resolve().parent.parent / 'models' / 'final'
MAX_LAG = 6                     # el modelo mira hasta t−6 y t+6: la app pide 6 horas pasadas al GFS
PESOS = dict(unet=0.75, v3=0.10, v4=0.15)
SESGO = dict(RH=2.08, T=-0.15)
V = ['RH', 'T', 'U', 'V']
LAGS = [-6, -3, -2, -1, 0, 1, 2, 3, 6]
HILOS = int(os.environ.get('WARAY_HILOS', os.cpu_count() or 4))


def hour(t):
    return np.array([int(k[-2:]) for k in t])


def lag_idx(t, lags=LAGS):
    """(n, L) índice de la hora t+L (si falta, la más cercana hacia t), igual que en el entrenamiento."""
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


def box(a, k):
    p = k // 2
    c = np.pad(np.pad(a, p, mode='edge').cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


class DownscalerFinal:
    def __init__(self, ruta=RUTA):
        t0 = time.time()
        torch.set_num_threads(HILOS)
        aux = np.load(ruta / 'gbm_aux.npz')
        self.static = {k: aux[k] for k in aux.files if k not in ('clim', 'gclim') and not k.startswith('pca_')}   # = static.npz
        self.clim, self.gclim = aux['clim'], aux['gclim']
        self.pca = dict(sd=aux['pca_sd'], mu=aux['pca_mu'], W=aux['pca_W'])
        st = self.static
        glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
        LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
        self.grid = torch.tensor(np.stack([(LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1,
                                           (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1], -1)[None], dtype=torch.float32)
        dem = st['dem'].astype(np.float32)
        dzdy, dzdx = np.gradient(dem)
        self.STATIC = np.stack([dem, dzdy, dzdx, LAT, LON, dem - box(dem, 5), dem - box(dem, 21)], -1).astype(np.float32)

        # 18 U-Net (pesos fp16 → fp32)
        spec = importlib.util.spec_from_file_location('unet_codigo', ruta / 'unet_codigo.py')
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        ck = torch.load(ruta / 'unet18.pt', map_location='cpu', weights_only=False)
        self.unets = []
        for name, c in ck.items():
            bufs = {k: v.float() for k, v in c['buffers'].items()}
            for sd in c['state_dicts']:
                m = mod.Downscaler(c['cfg'], {k: v.numpy() for k, v in bufs.items()})
                m.load_state_dict({**{k: v.float() for k, v in sd.items()}, **bufs})
                self.unets.append((tuple(c['cfg']['LAGS']), m.eval()))

        # 16 LightGBM (se leen en paralelo)
        def leer(nombre):
            with gzip.open(ruta / 'gbm' / f'{nombre}.txt.gz', 'rt') as f:
                return nombre, lgb.Booster(model_str=f.read())
        nombres = [f'gbm_{tag}_{v}' for tag in ['v3', 'v3_s1', 'v3_s2', 'v4'] for v in V]
        with ThreadPoolExecutor(4) as ex:
            self.gbm = dict(ex.map(leer, nombres))
        print(f'[modelo] 18 U-Net + 16 LightGBM cargados en {time.time() - t0:.1f} s', flush=True)

    # ------------------------------------------------------------------ piezas
    def interp(self, X):
        return F.grid_sample(torch.tensor(X).permute(0, 3, 1, 2), self.grid.expand(len(X), -1, -1, -1),
                             align_corners=True).permute(0, 2, 3, 1).numpy()

    def sinop(self, GA):
        a = GA[:, ::5, ::5] / self.pca['sd']
        return a.reshape(len(a), -1)

    def feats(self, X, t, GI, v4):
        """Copia de feats() de gbm.py con V2 = V3 = True y V4 = v4. → (n, 70, 35, nf)"""
        clim, gclim = self.clim, self.gclim
        h = hour(t); n = len(t); li = lag_idx(t)
        parts = []
        for j, L in enumerate(LAGS):
            parts.append(GI[li[:, j]] - gclim[h[li[:, j]]])
        parts.append(clim[h])
        parts.append(np.broadcast_to(self.STATIC, (n, 70, 35, 7)))
        ang = 2 * np.pi * h / 24
        hh = np.stack([np.sin(ang), np.cos(ang), h], -1).astype(np.float32)
        parts.append(np.broadcast_to(hh[:, None, None], (n, 70, 35, 3)))
        ctx = np.concatenate([X.mean((1, 2)), X[:, :5].mean((1, 2)) - X[:, -5:].mean((1, 2)),
                              X[:, :, -4:].mean((1, 2)) - X[:, :, :4].mean((1, 2))], -1).astype(np.float32)
        parts.append(np.broadcast_to(ctx[:, None, None], (n, 70, 35, 12)))
        GA = GI - gclim[h]
        l2 = lag_idx(t, [-24, -12, 12, 24])
        for j in range(4):
            parts.append(GA[l2[:, j]])
        day = np.array([k[:8] for k in t]); ud, inv = np.unique(day, return_inverse=True)
        pos = {k: i for i, k in enumerate(t)}
        i00 = np.array([pos.get(d + '00', i) for i, d in enumerate(day)])
        parts.append(GA[i00])
        dm = np.stack([GA[inv == u].mean(0) for u in range(len(ud))])
        parts.append(dm[inv])
        gy, gx = np.gradient(GA, axis=(1, 2))
        parts += [gy, gx]
        parts.append(np.hypot(GI[..., 2], GI[..., 3])[..., None])
        for k in (9, 21):
            sm = np.stack([np.stack([box(GA[i, ..., c], k) for c in range(4)], -1) for i in range(n)])
            parts += [sm, GA - sm]
        if v4:
            def bc(z): return np.broadcast_to(z[:, None, None], (n, 70, 35, z.shape[1]))
            W, mu = self.pca['W'], self.pca['mu']
            parts += [bc((self.sinop(GA) - mu) @ W[:, :16]), bc((self.sinop(dm[inv]) - mu) @ W[:, :8])]
            P = np.pad(GA, ((0, 0), (10, 10), (10, 10), (0, 0)), mode='edge')
            for dy, dx in [(20, 10), (0, 10), (10, 20), (10, 0)]:
                parts.append(P[:, dy:dy + 70, dx:dx + 35])
        base = clim[h] + GA
        return np.concatenate(parts, -1).astype(np.float32), base.astype(np.float32)

    @torch.no_grad()
    def unet(self, X, t, idx):
        h = torch.tensor(hour(t))[idx]
        W, ps = {}, []
        for lags, m in self.unets:
            if lags not in W:
                W[lags] = torch.tensor(np.stack([X[lag_idx(t, list(lags))[:, j]] for j in range(len(lags))], 1))[idx]
            ps.append(torch.cat([m.predict(W[lags][s:s + 64], h[s:s + 64]) for s in range(0, len(idx), 64)]).numpy())
        return np.stack(ps)                                    # (18, n, 70, 35, 4)

    def gbm_pred(self, X, t, idx, tags, v4):
        GI = self.interp(X)
        Fe, base = self.feats(X, t, GI, v4)
        Fe, base = Fe[idx], base[idx]
        flat = Fe.reshape(-1, Fe.shape[-1])
        out = []
        for tag in tags:
            p = base.copy()
            for k, v in enumerate(V):
                p[..., k] += self.gbm[f'gbm_{tag}_{v}'].predict(flat, num_threads=HILOS).reshape(base.shape[:3]).astype(np.float32)
            p[..., 0] = p[..., 0].clip(0, 100)
            out.append(p)
        return np.mean(out, 0)

    # ------------------------------------------------------------------ API de la app
    def predecir(self, X, times, members=False, sesgo=True):
        """X (H, 17, 13, 4) GFS horario en unidades físicas; times 'YYYYMMDDHH' UTC.
        Devuelve solo las horas con MAX_LAG horas previas (si no hay ninguna, todas)."""
        t0 = time.time()
        X = np.asarray(X, np.float32); times = np.asarray(times).astype(str)
        ts = pd.to_datetime(times, format='%Y%m%d%H'); have = set(ts)
        ok = np.array([all(k - pd.Timedelta(hours=l) in have for l in range(1, MAX_LAG + 1)) for k in ts])
        if not ok.any():
            ok[:] = True
        idx = np.where(ok)[0]
        M = self.unet(X, times, idx)
        t1 = time.time()
        G3 = self.gbm_pred(X, times, idx, ['v3', 'v3_s1', 'v3_s2'], v4=False)
        G4 = self.gbm_pred(X, times, idx, ['v4'], v4=True)
        A = M.mean(0); A[..., 0] = A[..., 0].clip(0, 100)        # como el submission de la candidata A
        Y = PESOS['unet'] * A + PESOS['v3'] * G3 + PESOS['v4'] * G4
        if sesgo:
            Y[..., 0] += SESGO['RH']; Y[..., 1] += SESGO['T']
        Y[..., 0] = Y[..., 0].clip(0, 100)
        Y = Y.astype(np.float32)
        print(f'[modelo] {len(idx)} horas: U-Net {t1 - t0:.1f} s · LightGBM {time.time() - t1:.1f} s', flush=True)
        if members:
            # miembros para la incertidumbre: las 18 U-Net, corridas al mismo nivel que la mezcla final
            M = M - M.mean(0, keepdims=True) + Y[None]
            M[..., 0] = M[..., 0].clip(0, 100)
            return Y, times[ok], M.astype(np.float32)
        return Y, times[ok]
