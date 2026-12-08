"""
Empaqueta el modelo final (envío público 0.50272) para la app, en models/final/:
    unet18.pt          18 U-Net de la candidata 4_v4_mejor_18modelos (copia)
    unet_codigo.py     clases Block y Downscaler de esas redes (copia de su codigo.py)
    gbm/*.txt.gz       LightGBM v3 (semillas 0, 1, 2) y v4 entrenados con TODO el train (gbm.py test)
    gbm_aux.npz        lo que el GBM necesita del train: clim, gclim, PCA del patrón sinóptico + static

    python train/exp/v4/exportar_app.py

Las estadísticas se calculan igual que ajustar() de gbm.py en modo test (itr = todas las horas del train).
"""
import gzip, shutil
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F

V4 = Path(__file__).resolve().parent
RAIZ = V4.parents[2]
OUT = RAIZ / 'models' / 'final'
(OUT / 'gbm').mkdir(parents=True, exist_ok=True)
CAND = RAIZ / 'experimentos' / 'candidatas' / '4_v4_mejor_18modelos'

shutil.copy(CAND / 'modelo.pt', OUT / 'unet18.pt')
src = (CAND / 'codigo.py').read_text(encoding='utf-8')
(OUT / 'unet_codigo.py').write_text(
    '"""Clases de las 18 U-Net (copiadas de experimentos/candidatas/4_v4_mejor_18modelos/codigo.py)."""\n'
    'import numpy as np, torch, torch.nn as nn, torch.nn.functional as F\n\n'
    + src[src.index('class Block'):src.index('Y_all = ')], encoding='utf-8')

for tag in ['v3', 'v3_s1', 'v3_s2', 'v4']:
    for v in ['RH', 'T', 'U', 'V']:
        txt = V4 / f'gbm_{tag}_{v}.txt'
        if not txt.exists():            # clon limpio sin reentrenar el GBM: se quedan los .gz que ya están en models/final
            assert (OUT / 'gbm' / f'gbm_{tag}_{v}.txt.gz').exists(), f'falta {txt.name}: corre gbm.py test'
            continue
        with open(txt, 'rb') as f, gzip.open(OUT / 'gbm' / f'gbm_{tag}_{v}.txt.gz', 'wb', 6) as g:
            shutil.copyfileobj(f, g)

tr, st = np.load(RAIZ / 'data' / 'train.npz'), np.load(RAIZ / 'data' / 'static.npz')
Xtr, Ytr, ttr = tr['X'], tr['Y'].astype(np.float32), tr['times'].astype(str)
glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
g = torch.tensor(np.stack([(LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1,
                           (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1], -1)[None], dtype=torch.float32)
GI = F.grid_sample(torch.tensor(Xtr).permute(0, 3, 1, 2), g.expand(len(Xtr), -1, -1, -1),
                   align_corners=True).permute(0, 2, 3, 1).numpy()
h = np.array([int(k[-2:]) for k in ttr])
clim = np.stack([Ytr[h == k].mean(0) for k in range(24)]).astype(np.float32)
gclim = np.stack([GI[h == k].mean(0) for k in range(24)]).astype(np.float32)
GA = GI - gclim[h]
sd = GA.std((0, 1, 2)) + 1e-6
Z = (GA[:, ::5, ::5] / sd).reshape(len(GA), -1)
mu = Z.mean(0)
_, sv, Vt = np.linalg.svd(Z - mu, full_matrices=False)
np.savez_compressed(OUT / 'gbm_aux.npz', clim=clim, gclim=gclim, pca_sd=sd, pca_mu=mu, pca_W=Vt[:16].T,
                    **{k: st[k] for k in st.files})
tam = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1e6
print(f'listo: {OUT} ({tam:.0f} MB)')
