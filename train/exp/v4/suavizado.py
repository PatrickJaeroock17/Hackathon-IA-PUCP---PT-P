"""Post-proceso: suavizado temporal de las predicciones (vecinos ±k horas) evaluado en B.
    python train/exp/v4/suavizado.py "N8,N8_e20,N8_w64"
"""
import sys
import numpy as np
import pandas as pd
sys.argv += [] if len(sys.argv) > 1 else ['N8']
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location('an', pathlib.Path(__file__).with_name('analizar.py'))
argv = sys.argv; sys.argv = [argv[0]]
an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
sys.argv = argv

ts = an.TS[an.iva]
pos = {k: i for i, k in enumerate(ts)}
def vecino(off):
    """índice del vecino a off horas (si falta, la propia hora)."""
    return np.array([pos.get(k + pd.Timedelta(hours=off), i) for i, k in enumerate(ts)])
print('horas val', len(ts), 'faltan vecinos ±1:', (vecino(1) == np.arange(len(ts))).sum(), (vecino(-1) == np.arange(len(ts))).sum())

def suav(p, w):
    """w: pesos para offsets -K..K (simétrico)."""
    K = len(w) // 2
    out = np.zeros_like(p)
    for j, o in enumerate(range(-K, K + 1)):
        out += w[j] * p[vecino(o)]
    return out / sum(w)

for sel in sys.argv[1].split(';'):
    ks = [k for c in sel.split(',') for k in an.cfgs[c]]
    p = np.mean([an.P[k] for k in ks], 0)
    print(f'\n{sel} ({len(ks)} modelos): sin suavizar {an.score(p)[0]:.4f}')
    for w in [[1, 2, 1], [1, 1, 1], [1, 4, 1], [1, 2, 3, 2, 1], [1, 1, 1, 1, 1]]:
        s, r = an.score(suav(p, w))
        print(f'  pesos {w}: {s:.4f} · ratios {np.round(r, 4)}')
    # por variable: el mejor de [1,2,1]
    ind = [an.score(an.P[k])[0] for k in ks]
    ind_s = [an.score(suav(an.P[k], [1, 2, 1]))[0] for k in ks]
    print(f'  modelos sueltos: {np.mean(ind):.4f} → suavizados [1,2,1] {np.mean(ind_s):.4f} · todos mejoran: {all(b > a for a, b in zip(ind, ind_s))}')
