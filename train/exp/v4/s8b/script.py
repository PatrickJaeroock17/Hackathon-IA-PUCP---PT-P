# U-Net v4 (sobre la v3 de Dylan) · experimentos en esquema B + modelo final ensamblado
# Cambios frente a train/unet-v3.ipynb (todo lo demás es idéntico):
#   - Solo esquema B (feb–may → junio). Semillas por experimento configurables.
#   - Guarda las predicciones de validación de cada (experimento, semilla) en preds_B.npz (float16),
#     para evaluar ensambles fuera de Kaggle. Guarda el score por época en curvas.json.
#   - SWA_FROM: promedio de los pesos EMA desde esa época hasta el final (un solo modelo).
#   - Final: FINAL_MEMBERS = {exp: [semillas]} mezcla varias configuraciones; pesos guardados en fp16.
import glob, os, time, copy, json
import numpy as np
import pandas as pd
import torch, torch.nn as nn, torch.nn.functional as F

RUN_ID = 's8b'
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

EXPERIMENTS = {k: ALL_EXPS[k] for k in ['N8_gru2', 'N8_gru2_bi']}


D_TEST = np.array([25.360, 2.0652, 2.6776, 2.0876], np.float32)
VARS = ['RH', 'T', 'U', 'V']
QUICK = os.environ.get('QUICK') == '1'
if QUICK:
    BASE_CFG.update(EPOCHS=2)
    EXPERIMENTS = dict(list(EXPERIMENTS.items())[:2]); SEEDS = SEEDS[:2]
    FINAL_MEMBERS = {k: v[:1] for k, v in list(FINAL_MEMBERS.items())[:2]}

dev = 'cuda' if torch.cuda.is_available() else 'cpu'
AMP = dev == 'cuda'
torch.backends.cudnn.benchmark = True
print('device:', dev, '| MODE:', MODE, '| RUN:', RUN_ID)
if not QUICK:
    assert dev == 'cuda', 'necesita GPU'

def find(name):
    for pat in [f'/kaggle/input/**/{name}', f'data/{name}', f'**/{name}', f'../{name}', f'../*/{name}']:
        hits = glob.glob(pat, recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(name)

tr, te, st = np.load(find('train.npz')), np.load(find('test.npz')), np.load(find('static.npz'))
Xtr, Ytr, ttr = tr['X'], tr['Y'], tr['times'].astype(str)
Xte, tte = te['X'], te['times'].astype(str)
dem = st['dem']
hour = lambda t: np.array([int(k[-2:]) for k in t])
HTR, HTE = hour(ttr), hour(tte)
TS = pd.to_datetime(ttr, format='%Y%m%d%H')
N = len(ttr)
print('train', Xtr.shape, Ytr.shape, '| test', Xte.shape)

def climatology(Y, h):
    return np.stack([Y[h == k].mean(0) for k in range(24)]).astype(np.float32)

# Esquema B (por defecto). Otros, para la corrección de sesgo reciente:
#   'B15': train hasta 15-may, "val" 16-may..30-jun (residuos fuera de muestra del 16–31 may)
#   'A'  : train hasta 15-jun, val 16–30 jun (residuos fuera de muestra para el final)
SCHEME = globals().get('SCHEME', 'B')
if SCHEME == 'B':
    m_tr, m_va = np.asarray(TS.month <= 5), np.asarray(TS.month == 6)
else:
    corte = {'B15': '2024051600', 'A': '2024061600'}[SCHEME]
    m_tr, m_va = ttr < corte, ttr >= corte
if QUICK:
    m_tr = m_tr & (np.arange(N) % 7 == 0); m_va = m_va & (np.arange(N) % 5 == 0)
I_TR, I_VA = np.where(m_tr)[0], np.where(m_va)[0]
_clim_b = climatology(Ytr[I_TR], HTR[I_TR])
DENOM = np.sqrt(((_clim_b[HTR[I_VA]] - Ytr[I_VA]) ** 2).mean(axis=(0, 1, 2)))
print('B: train', len(I_TR), 'val', len(I_VA), 'denom', DENOM.round(3))

def local_score(pred, true, denom):
    rmse = np.sqrt(((pred - true) ** 2).mean(axis=(0, 1, 2)))
    return float(1 - (rmse / denom).mean()), rmse / denom

def windows(X, t, lags):
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(X), len(lags)) + X.shape[1:], np.float32)
    for i, k in enumerate(ts):
        for j, L in enumerate(lags):
            if isinstance(L, str):          # 'dHH': GFS de la hora HH UTC del MISMO día (el WRF se reinicia a 00 UTC)
                L = int(L[1:]) - k.hour     # se traduce a un desfase relativo y se rellena igual que los demás
            s = int(np.sign(L)); idx = i
            for step in range(abs(L), 0, -1):
                cand = pos.get(k + pd.Timedelta(hours=s * step))
                if cand is not None:
                    idx = cand; break
            out[i, j] = X[idx]
    return out

_WCACHE = {}
def get_windows(lags):
    key = tuple(lags)
    if key not in _WCACHE:
        _WCACHE.clear()
        _WCACHE[key] = (torch.tensor(windows(Xtr, ttr, lags), device=dev), windows(Xte, tte, lags))
    return _WCACHE[key]

glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
gy = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
gx = (LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
GRID_NP = np.stack([gx, gy], -1)[None].astype(np.float32)
GRID_T = torch.tensor(GRID_NP, device=dev)

def interp_np(X, bs=256):
    out = []
    for s in range(0, len(X), bs):
        x0 = torch.tensor(X[s:s + bs], device=dev).permute(0, 3, 1, 2)
        g = F.grid_sample(x0, GRID_T.expand(x0.shape[0], -1, -1, -1), align_corners=True)
        out.append(g.permute(0, 2, 3, 1).cpu().numpy())
    return np.concatenate(out)

GI_TR = interp_np(Xtr)

def box(a, k):
    p = k // 2
    c = np.pad(np.pad(a, p, mode='edge').cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

z = lambda a: (a - a.mean()) / a.std()
dzdy, dzdx = np.gradient(dem)
STATIC_BASE = np.stack([z(dem), z(dzdy), z(dzdx), z(LAT), z(LON)])[None].astype(np.float32)
TERR = [z(dem - box(dem, 5)), z(dem - box(dem, 11)), z(dem - box(dem, 21)), z(np.hypot(dzdx, dzdy))]
STATIC_TERR = np.concatenate([STATIC_BASE, np.stack(TERR)[None].astype(np.float32)], 1)

_GIW = {}
def gi_windows(lags):
    """GFS interpolado a la grilla WRF para cada lag: (N, L, 70, 35, 4) (solo train; se calcula una vez)."""
    key = tuple(lags)
    if key not in _GIW:
        _GIW.clear(); _GIW[key] = windows(GI_TR, ttr, lags)
    return _GIW[key]

def ridge_feats(giw, gclim_h, hh, rmu=None, rsd=None):
    """giw (n,L,70,35,4) · gclim_h (n,70,35,4) · hh (n,) → features (n,70,35,4L+3) [anomalías normalizadas, sin, cos, 1]."""
    n, L = giw.shape[:2]
    f = (giw - gclim_h[:, None]).transpose(0, 2, 3, 1, 4).reshape(n, 70, 35, 4 * L)
    if rmu is None:
        rmu, rsd = f.mean(0), f.std(0) + 1e-6
    f = (f - rmu) / rsd
    ang = 2 * np.pi * hh / 24
    ex = np.broadcast_to(np.stack([np.sin(ang), np.cos(ang), np.ones_like(ang)], -1)[:, None, None, :], (n, 70, 35, 3))
    return np.concatenate([f, ex], -1).astype(np.float32), rmu, rsd

def make_stats(idx, cfg):
    h, Y, GI = HTR[idx], Ytr[idx], GI_TR[idx]
    clim, gclim = climatology(Y, h), climatology(GI, h)
    L = len(cfg['LAGS'])
    slope = np.ones((70, 35, 4), np.float32)
    rw = np.zeros((1, 1, 1, 4), np.float32); rmu = np.zeros((1, 1, 1), np.float32); rsd = np.ones((1, 1, 1), np.float32)
    if cfg['BASE'] == 'clim':
        base = clim[h]
    elif cfg['BASE'] == 'delta':
        base = clim[h] + GI - gclim[h]
    elif cfg['BASE'] == 'lin':          # pendiente por píxel y variable (mínimos cuadrados, con shrink hacia 1)
        ga, ya = GI - gclim[h], Y - clim[h]
        b = (ga * ya).sum(0) / ((ga ** 2).sum(0) + 1e-6)
        slope = (1 + cfg.get('LIN_SHRINK', 1.0) * (b - 1)).astype(np.float32)
        base = clim[h] + slope * ga
    elif cfg['BASE'] == 'ridge':        # ridge por píxel sobre las anomalías del GFS de todos los LAGS + hora
        Fe, rmu, rsd = ridge_feats(gi_windows(cfg['LAGS'])[idx], gclim[h], h)
        A = torch.tensor(Fe, device=dev).permute(1, 2, 0, 3).reshape(2450, len(idx), -1)
        T = torch.tensor(Y - clim[h], device=dev).permute(1, 2, 0, 3).reshape(2450, len(idx), 4)
        XtX = (A.transpose(1, 2) @ A).double().cpu()       # el solve por lotes en GPU falla (cuSOLVER): se hace en CPU
        XtT = (A.transpose(1, 2) @ T).double().cpu()
        I = torch.eye(XtX.shape[-1], dtype=torch.float64) * cfg.get('RIDGE_LAM', 0.1) * len(idx)
        W = torch.linalg.solve(XtX + I, XtT).float()                        # (2450, 4L+3, 4)
        rw = W.reshape(70, 35, -1, 4).cpu().numpy().astype(np.float32)
        base = clim[h] + np.einsum('nijf,ijfv->nijv', Fe, rw)
        del A, T, XtX
    X0 = Xtr[idx]
    return dict(mu_x=X0.mean(axis=(0, 1, 2)), sd_x=X0.std(axis=(0, 1, 2)), clim=clim, gclim=gclim,
                asd=(Y - base).std(axis=(0, 1, 2)), mu_y=Y.mean(axis=(0, 1, 2)), sd_y=Y.std(axis=(0, 1, 2)),
                static=STATIC_TERR if cfg['TERRAIN'] else STATIC_BASE, grid=GRID_NP,
                slope=slope, rw=rw, rmu=rmu, rsd=rsd)

class Block(nn.Module):
    def __init__(self, cin, cout, drop=0.0):
        super().__init__()
        self.c1, self.n1 = nn.Conv2d(cin, cout, 3, padding=1), nn.GroupNorm(8, cout)
        self.c2, self.n2 = nn.Conv2d(cout, cout, 3, padding=1), nn.GroupNorm(8, cout)
        self.drop = nn.Dropout2d(drop) if drop > 0 else nn.Identity()
        self.skip = nn.Conv2d(cin, cout, 1) if cin != cout else nn.Identity()
    def forward(self, x):
        h = self.drop(F.gelu(self.n1(self.c1(x))))
        return F.gelu(self.n2(self.c2(h)) + self.skip(x))

class DBlock(nn.Module):        # bloque residual con dilatación (arquitectura 'dil', sin pooling)
    def __init__(self, w, d, drop=0.0):
        super().__init__()
        self.c1, self.n1 = nn.Conv2d(w, w, 3, padding=d, dilation=d), nn.GroupNorm(8, w)
        self.c2, self.n2 = nn.Conv2d(w, w, 3, padding=1), nn.GroupNorm(8, w)
        self.drop = nn.Dropout2d(drop) if drop > 0 else nn.Identity()
    def forward(self, x):
        h = self.drop(F.gelu(self.n1(self.c1(x))))
        return F.gelu(self.n2(self.c2(h)) + x)

class ConvGRU(nn.Module):       # recorre las horas de un día (el WRF se reinicia a 00 UTC e integra hacia adelante)
    def __init__(self, w, hid):
        super().__init__()
        self.hid = hid
        self.zr = nn.Conv2d(w + hid, 2 * hid, 3, padding=1)
        self.c = nn.Conv2d(w + hid, hid, 3, padding=1)
        self.proj = nn.Conv2d(hid, w, 1)
        nn.init.zeros_(self.proj.weight); nn.init.zeros_(self.proj.bias)     # al inicio = U-Net sola
    def forward(self, x, mask, reverse=False):
        """x (B,T,C,H,W) · mask (B,T) 1 = hora real; en las horas faltantes el estado no cambia."""
        B, T = x.shape[:2]
        with torch.autocast(x.device.type, enabled=False):     # la recurrencia en fp16 desborda gradientes
            return self._run(x.float(), mask.float(), reverse)
    def _run(self, x, mask, reverse):
        B, T = x.shape[:2]
        h = x.new_zeros(B, self.hid, *x.shape[3:])
        outs = [None] * T
        for t in (reversed(range(T)) if reverse else range(T)):
            xt = x[:, t]
            z, r = torch.sigmoid(self.zr(torch.cat([xt, h], 1))).chunk(2, 1)
            hn = torch.tanh(self.c(torch.cat([xt, r * h], 1)))
            m = mask[:, t].view(B, 1, 1, 1).to(h.dtype)
            h = m * ((1 - z) * h + z * hn) + (1 - m) * h
            outs[t] = h
        return self.proj(torch.stack(outs, 1).flatten(0, 1))

def day_groups(t):
    """Agrupa horas por día UTC: G (días, 24) con posiciones en t (faltantes = hora válida más cercana) y M (máscara)."""
    d = {}
    for i, k in enumerate(t):
        d.setdefault(k[:8], [-1] * 24)[int(k[-2:])] = i
    G = np.array(list(d.values())); M = G >= 0
    for r in range(len(G)):
        v = np.where(M[r])[0]
        for j in np.where(~M[r])[0]:
            G[r, j] = G[r, v[np.abs(v - j).argmin()]]
    return G, M.astype(np.float32)

class Downscaler(nn.Module):
    BUFFERS = ['mu_x', 'sd_x', 'clim', 'gclim', 'asd', 'mu_y', 'sd_y', 'static', 'grid', 'slope', 'rw', 'rmu', 'rsd']

    def __init__(self, cfg, stats, n_learned=8):
        super().__init__()
        for k in self.BUFFERS:
            if k in stats:              # los .pt anteriores (base delta) no traen slope/rw/rmu/rsd
                self.register_buffer(k, torch.tensor(np.asarray(stats[k]), dtype=torch.float32))
        self.L, self.i0 = len(cfg['LAGS']), cfg['LAGS'].index(0)
        self.kind, self.noise = cfg['BASE'], cfg['NOISE']
        w, cx, dr = cfg['WIDTH'], 4 * len(cfg['LAGS']), cfg['DROPOUT']
        self.coarse = nn.Sequential(nn.Conv2d(cx + 2, w, 3, padding=1), nn.GELU(), Block(w, w))
        self.learned = nn.Parameter(torch.zeros(1, n_learned, 70, 35))
        cin = w + cx + self.static.shape[1] + n_learned + 2 + 4
        self.arch = cfg.get('ARCH', 'unet')
        if self.arch == 'dil':
            wd = cfg.get('DWIDTH', 64)
            self.body = nn.Sequential(Block(cin, wd), *[DBlock(wd, d, dr if i >= 3 else 0.0)
                                                        for i, d in enumerate(cfg.get('DILS', [1, 2, 4, 8, 4, 2, 1]))])
            w = wd
        else:
            self.e1, self.e2, self.e3 = Block(cin, w), Block(w, 2 * w), Block(2 * w, 4 * w)
            self.mid = Block(4 * w, 4 * w, dr)
            self.d3, self.d2, self.d1 = Block(8 * w, 2 * w, dr), Block(4 * w, w, dr), Block(2 * w, w, dr)
            if self.arch == 'gru':
                self.bidir = cfg.get('BIDIR', False)
                self.gru = ConvGRU(w, cfg.get('GRU_HID', 32))
                if self.bidir:
                    self.gru_b = ConvGRU(w, cfg.get('GRU_HID', 32))
        self.out = nn.Conv2d(w, 4, 1)
        nn.init.zeros_(self.out.weight); nn.init.zeros_(self.out.bias)

    def base(self, x_raw, h):
        b = self.clim[h]
        B = x_raw.shape[0]
        if self.kind in ('delta', 'lin'):
            x0 = x_raw[:, self.i0].float().permute(0, 3, 1, 2)
            gi = F.grid_sample(x0, self.grid.expand(B, -1, -1, -1), align_corners=True)
            ga = gi.permute(0, 2, 3, 1) - self.gclim[h]
            b = b + (ga if self.kind == 'delta' else self.slope * ga)
        elif self.kind == 'ridge':
            xa = x_raw.float().permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 17, 13)
            gi = F.grid_sample(xa, self.grid.expand(B, -1, -1, -1), align_corners=True)     # (B,4L,70,35) lag-mayor
            gi = gi.reshape(B, self.L, 4, 70, 35).permute(0, 3, 4, 1, 2)                     # (B,70,35,L,4)
            f = (gi - self.gclim[h][:, :, :, None, :]).reshape(B, 70, 35, 4 * self.L)
            f = (f - self.rmu) / self.rsd
            ang = 2 * np.pi * h.float() / 24
            ex = torch.stack([torch.sin(ang), torch.cos(ang), torch.ones_like(ang)], -1)[:, None, None, :].expand(B, 70, 35, 3)
            b = b + torch.einsum('bijf,ijfv->bijv', torch.cat([f, ex], -1), self.rw)
        return b

    def forward(self, x_raw, h, mask=None):
        if self.arch == 'gru':          # x_raw (B,T,L,17,13,4) · h (B,T) · mask (B,T): un día por fila
            B, T = x_raw.shape[:2]
            base, d = self.feats(x_raw.flatten(0, 1), h.flatten(0, 1))
            dd = d.view(B, T, *d.shape[1:])
            c = self.gru(dd, mask)
            if self.bidir:
                c = c + self.gru_b(dd, mask, reverse=True)
            return base, self.out(d + c)[:, :, :70, :35].permute(0, 2, 3, 1)
        return self.feats(x_raw, h, head=True)

    def feats(self, x_raw, h, head=False):
        B = x_raw.shape[0]
        base = self.base(x_raw, h)
        x = (x_raw - self.mu_x) / self.sd_x
        if self.training and self.noise > 0:
            x = x + self.noise * torch.randn_like(x)
        xc = x.permute(0, 1, 4, 2, 3).reshape(B, 4 * self.L, 17, 13)
        ang = 2 * np.pi * h.float() / 24
        hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None]
        f = self.coarse(torch.cat([xc, hh.expand(B, 2, 17, 13)], 1))
        g = self.grid.expand(B, -1, -1, -1)
        basen = ((base - self.mu_y) / self.sd_y).permute(0, 3, 1, 2)
        zz = torch.cat([F.grid_sample(f, g, align_corners=True), F.grid_sample(xc, g, align_corners=True),
                        self.static.expand(B, -1, -1, -1), self.learned.expand(B, -1, -1, -1),
                        hh.expand(B, 2, 70, 35), basen], 1)
        if self.arch == 'dil':
            return base, self.out(self.body(zz)).permute(0, 2, 3, 1)
        zz = F.pad(zz, (0, 5, 0, 2), mode='replicate')
        up = lambda a: F.interpolate(a, scale_factor=2, mode='bilinear', align_corners=False)
        e1 = self.e1(zz)
        e2 = self.e2(F.max_pool2d(e1, 2))
        e3 = self.e3(F.max_pool2d(e2, 2))
        m = self.mid(F.max_pool2d(e3, 2))
        d = self.d3(torch.cat([up(m), e3], 1))
        d = self.d2(torch.cat([up(d), e2], 1))
        d = self.d1(torch.cat([up(d), e1], 1))
        if not head:
            return base, d
        return base, self.out(d)[:, :, :70, :35].permute(0, 2, 3, 1)

    @torch.no_grad()
    def predict(self, x_raw, h, mask=None):
        base, out = self.forward(x_raw, h, mask)
        y = base.float() + out.float() * self.asd
        return torch.cat([y[..., :1].clamp(0, 100), y[..., 1:]], -1)

Y_all = torch.tensor(Ytr, device=dev)
H_all = torch.tensor(HTR, device=dev)

def predict(model, W, h, t=None, bs=128):
    if model.arch == 'gru':         # por días completos; t = tiempos de las filas de W
        model.eval()
        G, M = day_groups(t)
        res = np.zeros((len(W), 70, 35, 4), np.float32)
        for s in range(0, len(G), 4):
            g, m = G[s:s + 4], M[s:s + 4]
            gi = torch.as_tensor(g, device=W.device) if torch.is_tensor(W) else g
            xb = torch.as_tensor(W[gi], device=dev)
            hb = torch.as_tensor(h[g], device=dev)
            with torch.autocast(dev, enabled=AMP):
                p = model.predict(xb, hb, torch.as_tensor(m, device=dev)).float().cpu().numpy()
            p = p.reshape(len(g), 24, 70, 35, 4)
            res[g[m > 0]] = p[m > 0]
        return res
    model.eval(); out = []
    for s in range(0, len(W), bs):
        xb = torch.as_tensor(W[s:s + bs], device=dev)
        hb = torch.as_tensor(h[s:s + bs], device=dev)
        with torch.autocast(dev, enabled=AMP):
            out.append(model.predict(xb, hb).float().cpu().numpy())
    return np.concatenate(out)

def train_model(cfg, idx_tr, idx_va=None, seed=0, denom=None, log_every=5, pseudo=None):
    torch.manual_seed(seed); np.random.seed(seed)
    if cfg.get('BAG'):          # bagging por días: cada semilla ve una fracción BAG de los días de entrenamiento
        days = np.asarray(TS[idx_tr].normalize())
        ud = np.unique(days)
        keep = np.random.RandomState(1000 + seed).rand(len(ud)) < cfg['BAG']
        idx_tr = idx_tr[np.isin(days, ud[keep])]
        print(f'    bagging: {keep.sum()}/{len(ud)} días, {len(idx_tr)} horas', flush=True)
    Wt, _ = get_windows(cfg['LAGS'])
    model = Downscaler(cfg, make_stats(idx_tr, cfg)).to(dev)
    Yt = Y_all
    if pseudo is not None:      # pseudo-etiquetas: horas sin etiqueta (val en B / test en final) con la pred. del maestro
        idx_ps, Yps = pseudo
        Yt = Y_all.clone(); Yt[torch.as_tensor(idx_ps, device=dev)] = torch.as_tensor(Yps, device=dev, dtype=Yt.dtype)
        idx_tr = np.concatenate([idx_tr] + [idx_ps] * cfg.get('PL_K', 1))
        print(f'    pseudo-etiquetas: {len(idx_ps)} horas ×{cfg.get("PL_K", 1)} → {len(idx_tr)}', flush=True)
    if cfg.get('RECENT'):       # sobre-muestreo de los días más recientes del train (adaptación a la temporada)
        nd, k = cfg['RECENT']
        rec = idx_tr[np.asarray(TS[idx_tr] > TS[idx_tr].max() - pd.Timedelta(days=nd))]
        idx_tr = np.concatenate([idx_tr] + [rec] * (k - 1))
        print(f'    recientes: {len(rec)} horas ×{k} → {len(idx_tr)}', flush=True)
    ema = copy.deepcopy(model).requires_grad_(False) if cfg['EMA'] else model
    E, bsz = cfg['EPOCHS'], cfg['BATCH']
    GRU = cfg.get('ARCH') == 'gru'
    if GRU:                     # unidades = días completos (GRU_DAYS días por lote)
        GD, MD = day_groups(ttr[idx_tr]); GD = idx_tr[GD]; MD_t = torch.tensor(MD, device=dev)
        units, bsz = np.arange(len(GD)), cfg.get('GRU_DAYS', 2)
    else:
        units = idx_tr
    opt = torch.optim.AdamW(model.parameters(), lr=cfg['LR'], weight_decay=cfg['WD'])
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg['LR'], total_steps=E * int(np.ceil(len(units) / bsz)),
                                                pct_start=cfg.get('PCT', 0.15))
    scaler = torch.amp.GradScaler('cuda', enabled=AMP)
    lw = model.asd / torch.tensor(D_TEST, device=dev) if cfg['LOSS_W'] == 'metric' else torch.ones(4, device=dev)
    lw = lw / lw.mean()
    swa_from, swa, n_swa = cfg.get('SWA_FROM'), None, 0
    if idx_va is not None:
        iva_t, Yva = torch.as_tensor(idx_va, device=dev), Ytr[idx_va]
    res = dict(best=-9e9, best_ep=0, last=None, ratios=None, pred=None, curve=[])
    for ep in range(E):
        model.train(); t0 = time.time(); tot = 0.0
        perm = np.random.permutation(units)
        for s in range(0, len(perm), bsz):
            if GRU:
                sel = perm[s:s + bsz]
                b = torch.as_tensor(GD[sel], device=dev); mk = MD_t[sel]
                with torch.autocast(dev, enabled=AMP):
                    base, out = model(Wt[b], H_all[b], mk)
                yt, wts = Yt[b].flatten(0, 1), mk.flatten()
            else:
                b = torch.as_tensor(perm[s:s + bsz], device=dev)
                with torch.autocast(dev, enabled=AMP):
                    base, out = model(Wt[b], H_all[b])
                yt, wts = Yt[b], None
            y = (yt - base.float()) / model.asd
            e2 = ((out.float() - y) ** 2).mean(dim=(1, 2))
            mse = e2.mean(0) if wts is None else (e2 * wts[:, None]).sum(0) / wts.sum()
            loss = (lw * (mse + 1e-8).sqrt()).mean() if cfg['LOSS'] == 'rmse' else (lw * mse).mean()
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            if cfg.get('CLIP'):
                scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(model.parameters(), cfg['CLIP'])
            scaler.step(opt); scaler.update(); sched.step()
            if cfg['EMA']:
                with torch.no_grad():
                    for pe, pm in zip(ema.parameters(), model.parameters()):
                        pe.lerp_(pm, 1 - cfg['EMA'])
            tot += loss.item() * len(b)
        if swa_from and ep + 1 >= swa_from:
            with torch.no_grad():
                cur = {k: v.detach().float().clone() for k, v in ema.state_dict().items()}
                if swa is None:
                    swa = cur
                else:
                    for k in swa:
                        swa[k].mul_(n_swa / (n_swa + 1)).add_(cur[k] / (n_swa + 1))
                n_swa += 1
        msg = f'    época {ep + 1:02d} · loss {tot / len(perm):.4f} · escala {scaler.get_scale():.0f} · {time.time() - t0:.0f}s'
        if idx_va is not None:
            p = predict(ema, Wt[iva_t], HTR[idx_va], ttr[idx_va])
            sc, ratios = local_score(p, Yva, denom)
            res['curve'].append(sc)
            res['last'], res['ratios'], res['pred'] = sc, ratios, p
            if sc > res['best']:
                res['best'], res['best_ep'] = sc, ep + 1
            msg += f' · score {sc:.4f}'
        if (ep + 1) % log_every == 0 or ep == E - 1:
            print(msg, flush=True)
    final = ema
    if swa is not None:
        final = copy.deepcopy(ema); final.load_state_dict(swa)
        if idx_va is not None:
            p = predict(final, Wt[iva_t], HTR[idx_va], ttr[idx_va])
            sc, ratios = local_score(p, Yva, denom)
            res['last_ema'] = res['last']
            res['last'], res['ratios'], res['pred'] = sc, ratios, p
            print(f'    SWA ({n_swa} épocas desde {swa_from}): {sc:.4f} (EMA última {res["last_ema"]:.4f})', flush=True)
    return final, res

# ---------------- Experimentos (esquema B) ----------------
if MODE in ('experimentos', 'ambos'):
    rows, ens_rows, curves, t_all = [], [], {}, time.time()
    PRED_STORE, TEACH = {}, {}
    for name, over in EXPERIMENTS.items():
        cfg = {**BASE_CFG, **over}
        seeds = over.get('SEEDS', SEEDS)
        preds, pseudo = [], None
        if cfg.get('PSEUDO'):       # maestro: N8 con semillas 100.. entrenado en feb–may; su ensamble etiqueta junio
            nT = cfg['PSEUDO']
            if nT not in TEACH:
                tcfg = {k: v for k, v in cfg.items() if k not in ('PSEUDO', 'PL_K', 'SEEDS')}
                tp = []
                for ts_ in range(100, 100 + nT):
                    print(f'[maestro · semilla {ts_}]', flush=True)
                    _, r = train_model(tcfg, I_TR, I_VA, ts_, DENOM)
                    tp.append(r['pred']); PRED_STORE[f'N8T__s{ts_}'] = r['pred'].astype(np.float16)
                TEACH[nT] = np.mean(tp, 0)
                print(f'  maestro ×{nT}: {local_score(TEACH[nT], Ytr[I_VA], DENOM)[0]:.4f}', flush=True)
            pseudo = (I_VA, TEACH[nT])
        for seed in seeds:
            t0 = time.time()
            print(f'[{name} · B · semilla {seed}]', flush=True)
            _, r = train_model(cfg, I_TR, I_VA, seed, DENOM, pseudo=pseudo)
            preds.append(r['pred'])
            PRED_STORE[f'{name}__s{seed}'] = r['pred'].astype(np.float16)
            curves[f'{name}__s{seed}'] = r['curve']
            rows.append(dict(exp=name, seed=seed, last=r['last'], best=r['best'], best_ep=r['best_ep'],
                             **{v: float(x) for v, x in zip(VARS, r['ratios'])}, seg=time.time() - t0))
            print(f'  → última {r["last"]:.4f} · mejor {r["best"]:.4f} (ép {r["best_ep"]}) · ' +
                  ' '.join(f'{v} {x:.3f}' for v, x in zip(VARS, r['ratios'])) + f' · {time.time() - t0:.0f}s', flush=True)
        sc, rat = local_score(np.mean(preds, axis=0), Ytr[I_VA], DENOM)
        sc2, _ = local_score(np.mean(preds[:2], axis=0), Ytr[I_VA], DENOM)
        ens_rows.append(dict(exp=name, ens=sc, ens2=sc2, n=len(preds)))
        print(f'  ⇒ ensamble de {len(preds)} semillas: {sc:.4f} (2 semillas: {sc2:.4f})', flush=True)
        np.savez_compressed(f'preds_{SCHEME}.npz', idx_va=I_VA, **PRED_STORE)
        json.dump(curves, open('curvas.json', 'w'))
        pd.DataFrame(rows).to_csv('experimentos.csv', index=False)
    df = pd.DataFrame(rows)
    agg = df.groupby('exp').agg(score=('last', 'mean'), sd=('last', 'std'), best=('best', 'mean'), best_ep=('best_ep', 'mean'),
                                RH=('RH', 'mean'), T=('T', 'mean'), U=('U', 'mean'), V=('V', 'mean'))
    tab = agg.join(pd.DataFrame(ens_rows).set_index('exp')).sort_values('ens', ascending=False)
    tab.to_csv('resumen.csv')
    pd.set_option('display.width', 250)
    print('\n=== Resumen B (score = última época, media de semillas; ens = promedio de predicciones) ===')
    print(tab.round(4).to_string())
    print(f'Tiempo: {(time.time() - t_all) / 60:.1f} min')

# ---------------- Final: todo el train, varias configuraciones ----------------
if MODE in ('final', 'ambos'):
    idx_all = np.arange(N) if not QUICK else np.arange(N)[::7]
    eval_t = [k for k in tte if int(k[-2:]) % 3 == 0]
    pos = {k: i for i, k in enumerate(tte)}
    ev = np.array([pos[k] for k in eval_t])
    TEST_STORE, ckpts, t_fin = {}, {}, time.time()
    for name, seeds in FINAL_MEMBERS.items():
        cfg = {**BASE_CFG, **ALL_EXPS[name]}
        cfg = {k: v for k, v in cfg.items() if k != 'SEEDS'}
        print('FINAL', name, cfg, seeds, flush=True)
        sds = []
        for s in seeds:
            m, _ = train_model(cfg, idx_all, None, seed=s, log_every=10)
            _, Wte = get_windows(cfg['LAGS'])
            TEST_STORE[f'{name}__s{s}'] = predict(m, Wte, HTE, tte)[ev].astype(np.float32)
            # parámetros en fp16 (pesan la mitad); buffers (clim, gclim, stats) en fp32 y UNA vez por config
            # (son iguales entre semillas: dependen solo de las horas de entrenamiento y de la cfg)
            sd = m.state_dict()
            bufs = {k: sd[k].detach().cpu() for k in Downscaler.BUFFERS}
            sds.append({k: v.detach().cpu().half() for k, v in sd.items() if k not in Downscaler.BUFFERS})
        ckpts[name] = dict(cfg=cfg, exp=name, buffers=bufs, state_dicts=sds, dtype='params float16, buffers float32')
        np.savez_compressed('test_preds.npz', eval_t=np.array(eval_t), **TEST_STORE)
    print(f'final: {(time.time() - t_fin) / 60:.1f} min')
    P = np.mean([TEST_STORE[k] for k in TEST_STORE], axis=0)
    ti = np.repeat(np.arange(len(eval_t)), 70 * 35)
    r = np.tile(np.repeat(np.arange(70), 35), len(eval_t))
    c = np.tile(np.arange(35), 70 * len(eval_t))
    sub = pd.DataFrame({'id': [f'{eval_t[a]}_{b:02d}_{d:02d}' for a, b, d in zip(ti, r, c)]})
    for k, v in enumerate(VARS):
        sub[v] = P[ti, r, c, k].round(3)
    try:
        ref = pd.read_csv(find('sample_submission.csv'), usecols=['id'])['id']
        assert (ref.values == sub['id'].values).all()
        print('ids verificados contra sample_submission.csv')
    except FileNotFoundError:
        print('sample_submission.csv no encontrado')
    assert (QUICK or len(sub) == 646800) and sub[VARS].notna().all().all()
    sub.to_csv('submission.csv', index=False)
    torch.save(ckpts, f'downscaler_{RUN_ID}.pt')
    print(f'downscaler_{RUN_ID}.pt · {os.path.getsize(f"downscaler_{RUN_ID}.pt") / 1e6:.1f} MB')
