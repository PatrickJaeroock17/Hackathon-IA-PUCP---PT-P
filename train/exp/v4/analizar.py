"""
Evalúa en esquema B (val = junio) las predicciones guardadas por las corridas v4.

    python train/exp/v4/analizar.py                  # tabla por config + ensambles
    python train/exp/v4/analizar.py "N8,N8_w64"      # además: ensamble de esas configs (todas sus semillas)
"""
import glob, sys, itertools
from pathlib import Path
import numpy as np
import pandas as pd

V4 = Path(__file__).resolve().parent
RAIZ = V4.parents[2]
tr = np.load(RAIZ / 'data' / 'train.npz')
Y, t = tr['Y'], tr['times'].astype(str)
TS = pd.to_datetime(t, format='%Y%m%d%H')
H = np.array([int(k[-2:]) for k in t])
itr, iva = np.where(TS.month <= 5)[0], np.where(TS.month == 6)[0]
clim = np.stack([Y[itr][H[itr] == k].mean(0) for k in range(24)])
Yva = Y[iva].astype(np.float32)
DEN = np.sqrt(((clim[H[iva]] - Yva) ** 2).mean(axis=(0, 1, 2)))

def score(p):
    r = np.sqrt(((p - Yva) ** 2).mean(axis=(0, 1, 2))) / DEN
    return 1 - r.mean(), r

P = {}
for f in sorted(glob.glob(str(V4 / '*' / 'salida' / 'preds_B.npz'))):
    d = np.load(f)
    assert (d['idx_va'] == iva).all(), f
    run = Path(f).parents[1].name
    for k in d.files:
        if k != 'idx_va':
            P[k] = d[k].astype(np.float32)        # clave: config__sN (las configs no se repiten entre corridas)
cfgs = {}
for k in P:
    c, s = k.rsplit('__s', 1)
    cfgs.setdefault(c, []).append(k)

rows = []
for c, ks in cfgs.items():
    ind = [score(P[k])[0] for k in ks]
    e2 = score(np.mean([P[k] for k in ks[:2]], 0))[0]
    e, r = score(np.mean([P[k] for k in ks], 0))
    rows.append(dict(cfg=c, n=len(ks), media=np.mean(ind), min=np.min(ind), ens2=e2, ens=e, RH=r[0], T=r[1], U=r[2], V=r[3]))
tab = pd.DataFrame(rows).set_index('cfg').sort_values('ens', ascending=False)
pd.set_option('display.width', 250)
print(tab.round(4).to_string())

for arg in sys.argv[1:]:
    sel = arg.split(',')
    ks = [k for c in sel for k in cfgs[c]]
    e, r = score(np.mean([P[k] for k in ks], 0))
    # promedio por config primero (pesa igual cada config)
    e_c, _ = score(np.mean([np.mean([P[k] for k in cfgs[c]], 0) for c in sel], 0))
    print(f'{arg}: {len(ks)} modelos · ens {e:.4f} · ens por-config {e_c:.4f} · ratios {np.round(r, 4)}')
