"""Comparación justa pedida por el auditor: A vs N8 con el mismo número de modelos (esquema B)."""
import sys, importlib.util, pathlib, io, contextlib, numpy as np
V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
sc = lambda ks: an.score(np.mean([an.P[k] for k in ks], 0))[0]
A = ['N8_swa18', 'N8_mse_swa18', 'N8_lr2_swa18', 'N8_e40_swa20', 'N8_lr2', 'N8_mse']
n8 = [f'N8__s{s}' for s in range(12)]
print('N8 semillas 0–11 (12):', round(sc(n8), 4), '| 0–5:', round(sc(n8[:6]), 4), '| 6–11:', round(sc(n8[6:]), 4))
print('A completa (18):', round(sc([f'{c}__s{s}' for c in A for s in range(3)]), 4))
for s1, s2 in [(0, 1), (0, 2), (1, 2)]:
    print(f'A 12 modelos (semillas {s1},{s2}):', round(sc([f'{c}__s{s}' for c in A for s in (s1, s2)]), 4))
for s in range(3):
    print(f'A 6 modelos (semilla {s}):', round(sc([f'{c}__s{s}' for c in A]), 4), '| N8 6 semillas', [round(sc(n8[i:i+6]), 4) for i in (0, 6)])
