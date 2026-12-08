"""
Modelo de downscaling del equipo (el MISMO de la submission de Kaggle), listo para el producto.

    from downscaler import Downscaler
    ds = Downscaler()                       # carga models/ensemble.pt
    X, times = get_gfs_forecast(forecast_hours=48, past_hours=6, cache_path="gfs_cache.npz")
    Y, tY = ds.predecir(X, times)           # (H, 70, 35, 4) RH %, T K, U m/s, V m/s · fila 0 = sur

El código de las redes y del preprocesamiento es idéntico al de train/submission_notebook.ipynb.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

RUTA_PESOS = Path(__file__).resolve().parent.parent / "models" / "ensemble.pt"
MAX_LAG = 6   # el ensamble usa hasta t-6: pide past_hours=6 a get_gfs_forecast


# ---------------- preprocesamiento (igual que en el notebook) ----------------
def hour(t):
    return np.array([int(k[-2:]) for k in t])


def windows(X, t, lags):
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(X), len(lags)) + X.shape[1:], np.float32)
    for i, k in enumerate(ts):
        for j, lag in enumerate(lags):
            idx = pos.get(k - pd.Timedelta(hours=lag), None)
            out[i, j] = X[idx] if idx is not None else X[i]
    return out


def interp_matrix(st):
    glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
    fi = np.interp(wlat, glat[::-1], np.arange(len(glat))[::-1])
    fj = np.interp(wlon, glon, np.arange(len(glon)))
    M = np.zeros((len(wlat), len(wlon), len(glat), len(glon)), np.float32)
    for a, x in enumerate(fi):
        i0 = int(np.floor(x)); di = x - i0; i1 = min(i0 + 1, len(glat) - 1)
        for b, y in enumerate(fj):
            j0 = int(np.floor(y)); dj = y - j0; j1 = min(j0 + 1, len(glon) - 1)
            M[a, b, i0, j0] += (1 - di) * (1 - dj); M[a, b, i0, j1] += (1 - di) * dj
            M[a, b, i1, j0] += di * (1 - dj); M[a, b, i1, j1] += di * dj
    return M.reshape(len(wlat) * len(wlon), len(glat) * len(glon))


def interp(X, M):
    sh = X.shape
    out = np.einsum('pg,ngc->npc', M, X.reshape(-1, sh[-3] * sh[-2], sh[-1]), optimize=True)
    return out.reshape(sh[:-3] + (70, 35, sh[-1])).astype(np.float32)


def static_features(st):
    dem = st['dem'].astype(np.float32)
    gy, gx = np.gradient(dem, 3000.0)
    k = 9; p = k // 2; dp = np.pad(dem, p, mode='edge')
    smooth = sum(dp[i:i + 70, j:j + 35] for i in range(k) for j in range(k)) / k ** 2
    LAT, LON = np.meshgrid(st['wrf_lats'], st['wrf_lons'], indexing='ij')
    z = lambda v: (v - v.mean()) / (v.std() + 1e-6)
    S = np.stack([z(dem), z(np.hypot(gx, gy)), np.arctan2(gy, gx) / np.pi, z(dem - smooth), z(LAT), z(LON)], 0)
    glat, glon = st['gfs_lats'], st['gfs_lons']
    GY = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
    GX = (LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
    return torch.tensor(S[None], dtype=torch.float32), torch.tensor(np.stack([GX, GY], -1)[None], dtype=torch.float32)


# ---------------- redes (igual que en el notebook) ----------------
def hour_feats(h):
    ang = 2 * np.pi * h / 24
    return torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None]


class Starter(nn.Module):
    def __init__(self, L, static, grid, climn, w=64, use_clim=True):
        super().__init__()
        self.L = L
        self.register_buffer('grid_', grid); self.register_buffer('dem_', static[:, :1].clone())
        self.enc = nn.Sequential(nn.Conv2d(4 * L + 2, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        self.dec = nn.Sequential(nn.Conv2d(w + 9, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(w, 4, 1))

    def forward(self, x, xi, h):
        B = x.shape[0]; x = x.permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 17, 13)
        f = self.enc(torch.cat([x, hour_feats(h).expand(B, 2, 17, 13)], 1))
        f = F.grid_sample(f, self.grid_.expand(B, -1, -1, -1), align_corners=True)
        f = torch.cat([f, self.dem_.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)], 1)
        return self.dec(f)


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.GroupNorm(8, o), nn.GELU(),
                         nn.Conv2d(o, o, 3, padding=1), nn.GroupNorm(8, o), nn.GELU())


class UNet(nn.Module):
    def __init__(self, L, static, grid, climn, w=32, use_clim=True):
        super().__init__()
        self.L = L; self.use_clim = use_clim
        self.register_buffer('grid_', grid); self.register_buffer('static_', static.clone())
        self.register_buffer('climn_', climn.clone())
        self.enc = nn.Sequential(nn.Conv2d(4 * L + 2, 2 * w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(2 * w, 2 * w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(2 * w, 2 * w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        cin = 2 * w + 4 * L + 6 + 8 + 2 + 4
        self.d1, self.d2, self.d3, self.bott = block(cin, w), block(w, 2 * w), block(2 * w, 4 * w), block(4 * w, 8 * w)
        self.u3 = nn.ConvTranspose2d(8 * w, 4 * w, 2, 2); self.c3 = block(8 * w, 4 * w)
        self.u2 = nn.ConvTranspose2d(4 * w, 2 * w, 2, 2); self.c2 = block(4 * w, 2 * w)
        self.u1 = nn.ConvTranspose2d(2 * w, w, 2, 2); self.c1 = block(2 * w, w)
        self.out = nn.Conv2d(w, 4, 1)

    def forward(self, x, xi, h):
        B = x.shape[0]; x = x.permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 17, 13)
        hh = hour_feats(h)
        f = self.enc(torch.cat([x, hh.expand(B, 2, 17, 13)], 1))
        f = F.grid_sample(f, self.grid_.expand(B, -1, -1, -1), align_corners=True)
        xi = xi.permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 70, 35)
        f = torch.cat([f, xi, self.static_.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1),
                       hh.expand(B, 2, 70, 35), self.climn_[h.long()] * (1.0 if self.use_clim else 0.0)], 1)
        f = F.pad(f, (0, 5, 0, 2), mode='replicate')
        e1 = self.d1(f); e2 = self.d2(F.max_pool2d(e1, 2)); e3 = self.d3(F.max_pool2d(e2, 2))
        b = self.bott(F.max_pool2d(e3, 2))
        d = self.c3(torch.cat([self.u3(b), e3], 1)); d = self.c2(torch.cat([self.u2(d), e2], 1))
        d = self.c1(torch.cat([self.u1(d), e1], 1))
        return self.out(d)[:, :, :70, :35]


ARCHS = {'starter': Starter, 'unet': UNet}


class Downscaler:
    """Ensamble de 4 redes entrenadas en Kaggle. GFS 17x13 -> mapas WRF 70x35 de RH, T, U, V."""

    def __init__(self, ruta=RUTA_PESOS):
        ck = torch.load(ruta, map_location='cpu', weights_only=True)
        self.static = {k: v.numpy() for k, v in ck['static'].items()}
        self.M = interp_matrix(self.static)
        S, G = static_features(self.static)
        self.members = []
        for m in ck['members']:
            cfg = m['cfg']
            net = ARCHS[cfg['arch']](len(cfg['lags']), S, G, torch.zeros(24, 4, 70, 35), w=cfg['width'])
            net.load_state_dict(m['state']); net.eval()
            self.members.append((cfg, net, {k: v.numpy() for k, v in m['norm'].items()}))

    @torch.no_grad()
    def predecir(self, X, times, bs=64, members=False):
        """X: (H, 17, 13, 4) GFS horario en unidades físicas (fila 0 = norte); times 'YYYYMMDDHH' UTC.
        Devuelve (Y, times_Y): solo las horas con al menos MAX_LAG horas previas disponibles.
        Con members=True devuelve además las 4 predicciones (4, N, 70, 35, 4) para medir la incertidumbre."""
        times = np.asarray(times).astype(str)
        ts = pd.to_datetime(times, format='%Y%m%d%H'); have = set(ts)
        ok = np.array([all(k - pd.Timedelta(hours=l) in have for l in range(1, MAX_LAG + 1)) for k in ts])
        if not ok.any():
            ok[:] = True          # muy pocas horas: se usa el relleno (repetir t), igual que en el entrenamiento
        out = []
        for cfg, net, nm in self.members:
            W = ((windows(X, times, tuple(cfg['lags'])) - nm['mu_x']) / nm['sd_x']).astype(np.float32)[ok]
            IW = interp(W, self.M); t = times[ok]
            base = nm['clim'][hour(t)] if cfg['target'] == 'clim' else interp(X[ok], self.M) + nm['bias'][hour(t)]
            P = []
            for s in range(0, len(W), bs):
                o = net(torch.tensor(W[s:s + bs]), torch.tensor(IW[s:s + bs]),
                        torch.tensor(hour(t[s:s + bs]), dtype=torch.float32))
                P.append(o.permute(0, 2, 3, 1).numpy() * nm['osd'] + base[s:s + bs])
            out.append(np.concatenate(P))
        Y = np.mean(out, 0).astype(np.float32)
        Y[..., 0] = np.clip(Y[..., 0], 0, 100)   # humedad relativa físicamente válida (no cambia la métrica)
        if members:
            return Y, times[ok], np.stack(out).astype(np.float32)
        return Y, times[ok]
