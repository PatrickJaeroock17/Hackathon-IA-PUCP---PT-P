"""Promedio de GBM v2 con varias semillas (val B): ¿reduce varianza y mejora la mezcla con A?"""
import sys, io, contextlib, importlib.util, numpy as np
from pathlib import Path
V4 = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
A = np.mean([an.P[f'{c}__s{s}'] for c in ['N8_swa18', 'N8_mse_swa18', 'N8_lr2_swa18', 'N8_e40_swa20', 'N8_lr2', 'N8_mse'] for s in range(3)], 0)
Gs = [np.load(V4 / f).astype(np.float32) for f in ['gbm_val_v3_0.6_1500.npy', 'gbm_val_v3_s1_0.6_1500.npy', 'gbm_val_v3_s2_0.6_1500.npy']]
for i, g in enumerate(Gs):
    print(f'GBM semilla {i}: {an.score(g)[0]:.4f} · A + .2: {an.score(.8 * A + .2 * g)[0]:.4f}')
for k in (2, 3):
    g = np.mean(Gs[:k], 0)
    print(f'GBM ×{k}: {an.score(g)[0]:.4f} · ' + ' '.join(f'A + {w}: {an.score((1 - w) * A + w * g)[0]:.4f}' for w in (.15, .2, .25, .3)))
