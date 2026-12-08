# %% [markdown]
# # Hackathon IA PUCP 2026 · Notebook de la submission final
#
# Downscaling GFS (17×13, ~27 km) → WRF (70×35, 3 km) para RH, T, U y V en la Cordillera Blanca.
#
# **Solución: ensamble de 4 redes** que se promedian:
#
# | # | Modelo | Qué predice | Historia GFS |
# |---|---|---|---|
# | 1 | CNN del starter (rama gruesa + decoder a 3 km) | anomalía respecto de la climatología horaria | t-2, t-1, t |
# | 2 | U-Net 32 canales + rama gruesa con contexto fuera del dominio | anomalía respecto de la climatología horaria | t-6, t-3, t-2, t-1, t |
# | 3 | U-Net 32 canales | corrección sobre el GFS interpolado + sesgo medio (hora, píxel) | t-6, t-3, t-2, t-1, t |
# | 4 | U-Net 16 canales, más regularizada | corrección sobre el GFS interpolado + sesgo medio | t-6, t-3, t-2, t-1, t |
#
# Las U-Net reciben, a 3 km: el GFS interpolado bilinealmente, el relieve (altura, pendiente, orientación,
# relieve local), latitud/longitud, la hora del día y la climatología de esa hora, más un mapa estático aprendido.
#
# Validación con corte temporal (16–30 de junio, nunca aleatorio). Score local (misma métrica del leaderboard):
# starter 0.335 · mejor modelo individual ≈ 0.35 · **ensamble ≈ 0.38**.
#
# Solo usa la data oficial de la competencia. Corre en Kaggle (GPU T4: ~10 min) o en CPU (~45 min).
# Al final genera `submission.csv` y guarda los pesos de los 4 modelos en `models/ensemble.pt`.

# %%
import glob, os, time
import numpy as np
import pandas as pd
import torch, torch.nn as nn, torch.nn.functional as F

SEED = 0
VALIDATE = False          # True: reentrena en feb–15 jun y mide el score en 16–30 jun (no genera submission)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
torch.set_num_threads(os.cpu_count() or 1)
VARS = ['RH', 'T', 'U', 'V']
print('device:', dev, '| torch', torch.__version__)


def find(name):
    hits = (glob.glob(f'/kaggle/input/**/{name}', recursive=True) + glob.glob(f'../data/**/{name}', recursive=True)
            + glob.glob(f'data/**/{name}', recursive=True) + glob.glob(f'**/{name}', recursive=True))
    assert hits, f'No encuentro {name}'
    return hits[0]


tr, te, st = np.load(find('train.npz')), np.load(find('test.npz')), dict(np.load(find('static.npz')))
Xtr, Ytr, ttr = tr['X'], tr['Y'], tr['times'].astype(str)
Xte, tte = te['X'], te['times'].astype(str)
print('train', Xtr.shape, Ytr.shape, ttr[0], '→', ttr[-1], '| test', Xte.shape, tte[0], '→', tte[-1])

# %% [markdown]
# ## Preprocesamiento
# - Ventanas temporales por fecha real (si falta una hora previa por un hueco, se repite la hora t).
# - Interpolación bilineal GFS → grilla WRF con las coordenadas reales (GFS fila 0 = norte; WRF fila 0 = sur).
# - Variables del relieve calculadas del DEM.

# %%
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


def climatology(Y, t):
    h = hour(t)
    return np.stack([Y[h == k].mean(0) for k in range(24)])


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


M = interp_matrix(st)
STATIC, GRID = static_features(st)

# %% [markdown]
# ## Modelos

# %%
def hour_feats(h):
    ang = 2 * np.pi * h / 24
    return torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None]


class Starter(nn.Module):
    """CNN del starter: codifica el GFS a 27 km, lo lleva a 3 km con grid_sample y decodifica con el relieve."""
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
    """Rama gruesa (GFS 17x13 completo, ve la costa y la Amazonía) + U-Net a 3 km con relieve."""
    def __init__(self, L, static, grid, climn, w=32, use_clim=True):
        super().__init__()
        self.L = L; self.use_clim = use_clim
        self.register_buffer('grid_', grid); self.register_buffer('static_', static.clone())
        self.register_buffer('climn_', climn.clone())                       # (24,4,70,35) climatología normalizada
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
        f = F.pad(f, (0, 5, 0, 2), mode='replicate')                       # 70x35 -> 72x40
        e1 = self.d1(f); e2 = self.d2(F.max_pool2d(e1, 2)); e3 = self.d3(F.max_pool2d(e2, 2))
        b = self.bott(F.max_pool2d(e3, 2))
        d = self.c3(torch.cat([self.u3(b), e3], 1)); d = self.c2(torch.cat([self.u2(d), e2], 1))
        d = self.c1(torch.cat([self.u1(d), e1], 1))
        return self.out(d)[:, :, :70, :35]


ARCHS = {'starter': Starter, 'unet': UNet}

# %% [markdown]
# ## Entrenamiento de un miembro del ensamble
# La red predice un residuo normalizado: `Y = base + red(x) · sd`, donde `base` es la climatología de esa hora
# (`target='clim'`) o el GFS interpolado más su sesgo medio por hora y píxel (`target='gfs'`).
# AdamW + OneCycle; se guardan los pesos de la última época (no se elige época con la validación).

# %%
def train_member(cfg, trn_mask, pred_sets):
    torch.manual_seed(cfg['seed']); np.random.seed(cfg['seed'])
    lags, trn = tuple(cfg['lags']), trn_mask
    mu_x = Xtr[trn].mean((0, 1, 2)); sd_x = Xtr[trn].std((0, 1, 2))
    clim = climatology(Ytr[trn], ttr[trn])
    mu_y = Ytr[trn].mean((0, 1, 2)); sd_y = Ytr[trn].std((0, 1, 2))
    Itr = interp(Xtr, M)
    bias = climatology(Ytr[trn] - Itr[trn], ttr[trn]) if cfg['target'] == 'gfs' else None

    def base_of(X, t):
        return clim[hour(t)] if cfg['target'] == 'clim' else interp(X, M) + bias[hour(t)]

    base_tr = base_of(Xtr, ttr)
    osd = (Ytr[trn] - base_tr[trn]).std((0, 1, 2))
    climn = torch.tensor((clim - mu_y) / sd_y, dtype=torch.float32).permute(0, 3, 1, 2)
    model = ARCHS[cfg['arch']](len(lags), STATIC, GRID, climn, w=cfg['width']).to(dev)

    def prep(X, t):
        W = ((windows(X, t, lags) - mu_x) / sd_x).astype(np.float32)
        return W, interp(W, M)

    Wtr, IWtr = prep(Xtr, ttr)
    T = lambda v: torch.tensor(np.ascontiguousarray(v), dtype=torch.float32, device=dev)

    def predict(W, IW, t, base, bs=64):
        model.eval(); out = []
        with torch.no_grad():
            for s in range(0, len(W), bs):
                o = model(T(W[s:s + bs]), T(IW[s:s + bs]), T(hour(t[s:s + bs])))
                out.append(o.permute(0, 2, 3, 1).cpu().numpy() * osd + base[s:s + bs])
        return np.concatenate(out).astype(np.float32)

    itr = np.where(trn)[0]; bs = 32
    opt = torch.optim.AdamW(model.parameters(), lr=cfg['lr'], weight_decay=cfg['wd'])
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=cfg['lr'], pct_start=0.15,
                                                total_steps=cfg['epochs'] * int(np.ceil(len(itr) / bs)))
    for ep in range(cfg['epochs']):
        model.train(); np.random.shuffle(itr); t0 = time.time(); tl = 0
        for s in range(0, len(itr), bs):
            b = itr[s:s + bs]
            y = T((Ytr[b] - base_tr[b]) / osd).permute(0, 3, 1, 2)
            loss = ((model(T(Wtr[b]), T(IWtr[b]), T(hour(ttr[b]))) - y) ** 2).mean()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tl += loss.item() * len(b)
        if (ep + 1) % 5 == 0 or ep + 1 == cfg['epochs']:
            print(f"  [{cfg['name']}] época {ep+1:02d}/{cfg['epochs']} · loss {tl/len(itr):.4f} · {time.time()-t0:.0f}s/época", flush=True)

    preds = {}
    for k, (X, t) in pred_sets.items():
        W, IW = prep(X, t); preds[k] = predict(W, IW, t, base_of(X, t))
    norm = {'mu_x': mu_x, 'sd_x': sd_x, 'osd': osd, 'clim': clim}
    if bias is not None: norm['bias'] = bias
    member = {'cfg': cfg, 'state': {k: v.cpu() for k, v in model.state_dict().items()},
              'norm': {k: torch.tensor(np.asarray(v, np.float32)) for k, v in norm.items()}}
    return member, preds


L5 = [6, 3, 2, 1, 0]
CFGS = [
    dict(name='starter_clim', arch='starter', target='clim', width=64, lags=[2, 1, 0], epochs=25, lr=2e-3, wd=1e-4, seed=SEED),
    dict(name='unet32_clim', arch='unet', target='clim', width=32, lags=L5, epochs=15, lr=2e-3, wd=1e-4, seed=SEED + 1),
    dict(name='unet32_gfs', arch='unet', target='gfs', width=32, lags=L5, epochs=15, lr=2e-3, wd=1e-4, seed=SEED + 2),
    dict(name='unet16_gfs', arch='unet', target='gfs', width=16, lags=L5, epochs=15, lr=2e-3, wd=1e-2, seed=SEED + 3),
]
if os.environ.get('ONLY'):                      # para pruebas rápidas: ONLY=unet16_gfs
    CFGS = [c for c in CFGS if c['name'] in os.environ['ONLY'].split(',')]

# %% [markdown]
# ## Validación local (opcional)
# Con `VALIDATE = True` entrena cada miembro solo con 18 feb – 15 jun y mide la métrica del leaderboard en 16 – 30 jun.

# %%
def score(P, Y, t, clim_ref):
    den = np.sqrt(((clim_ref[hour(t)] - Y) ** 2).mean(axis=(0, 1, 2)))
    rmse = np.sqrt(((P - Y) ** 2).mean(axis=(0, 1, 2)))
    return round(float(1 - (rmse / den).mean()), 4), dict(zip(VARS, (1 - rmse / den).round(4).tolist()))


if VALIDATE or os.environ.get('VALIDATE') == '1':
    val = ttr >= '2024061600'
    clim_ref = climatology(Ytr[~val], ttr[~val]); Pv = []
    for cfg in CFGS:
        _, p = train_member(cfg, ~val, {'val': (Xtr[val], ttr[val])})
        Pv.append(p['val']); print(cfg['name'], score(p['val'], Ytr[val], ttr[val], clim_ref), flush=True)
    print('ENSAMBLE', score(np.mean(Pv, 0), Ytr[val], ttr[val], clim_ref))
    # Guarda la predicción de validación para que app/validacion.py mida las cifras del producto (helada y fuego).
    sal = '../app/salidas' if os.path.isdir('../app/salidas') else 'app/salidas'
    os.makedirs(sal, exist_ok=True)
    np.savez_compressed(os.path.join(sal, 'validacion_16-30jun.npz'), P=np.mean(Pv, 0).astype(np.float32),
                        Y=Ytr[val].astype(np.float32), times=ttr[val])          # predicción y WRF real de 16-30 jun
    print('Predicción de validación guardada en', os.path.join(sal, 'validacion_16-30jun.npz'))

# %% [markdown]
# ## Entrenamiento final (todo el train) y predicción del test

# %%
if not (VALIDATE or os.environ.get('VALIDATE') == '1'):
    members, Pte = [], []
    for cfg in CFGS:
        t0 = time.time()
        m, p = train_member(cfg, np.ones(len(ttr), bool), {'test': (Xte, tte)})
        members.append(m); Pte.append(p['test'])
        print(f"{cfg['name']} listo en {(time.time()-t0)/60:.1f} min", flush=True)
    P = np.mean(Pte, 0)                                                   # (792, 70, 35, 4)
    print('predicción test:', P.shape, {v: round(float(P[..., k].mean()), 2) for k, v in enumerate(VARS)})

# %% [markdown]
# ## Submission
# Kaggle evalúa cada 3 horas. `id = YYYYMMDDHH_fila_columna` (fila 0 = sur, columna 0 = oeste).

# %%
if not (VALIDATE or os.environ.get('VALIDATE') == '1'):
    sample = pd.read_csv(find('sample_submission.csv'))
    pos = {k: i for i, k in enumerate(tte)}
    parts = sample['id'].str.split('_', expand=True)
    ti = parts[0].map(pos).values; r = parts[1].astype(int).values; c = parts[2].astype(int).values
    assert not np.isnan(ti.astype(float)).any()
    sub = pd.DataFrame({'id': sample['id']})
    for k, v in enumerate(VARS):
        sub[v] = P[ti, r, c, k].round(3)
    assert sub.notna().all().all() and len(sub) == len(sample)
    sub.to_csv('submission.csv', index=False)
    print(sub.shape); print(sub.head())

# %% [markdown]
# ## Pesos para el producto
# Un solo archivo con los 4 modelos, su configuración y la normalización (sin estado del optimizador).
# El producto (`app/modelo.py`) lo carga y aplica exactamente el mismo preprocesamiento al GFS de Open-Meteo.

# %%
if not (VALIDATE or os.environ.get('VALIDATE') == '1'):
    out_dir = '../models' if os.path.isdir('../models') else 'models'
    os.makedirs(out_dir, exist_ok=True)
    ckpt = {'members': members,
            'static': {k: torch.tensor(np.asarray(st[k], np.float32)) for k in ['dem', 'wrf_lats', 'wrf_lons', 'gfs_lats', 'gfs_lons']},
            'vars': VARS}
    ruta = os.path.join(out_dir, 'ensemble.pt')
    torch.save(ckpt, ruta)
    print('Pesos guardados en', ruta, f'({os.path.getsize(ruta)/1e6:.1f} MB)')
