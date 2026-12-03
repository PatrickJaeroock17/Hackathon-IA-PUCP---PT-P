"""Regla fija de ensamble: las k mejores configs por ens (3 semillas) en B; promedio de todas sus semillas.
Ojo: rankear y evaluar en la misma val tiene sesgo optimista; por eso se compara la curva, no un óptimo exacto."""
import sys, importlib.util, pathlib, numpy as np
V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); a = sys.argv; sys.argv = [a[0]]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
excl = a[1].split(',') if len(a) > 1 else []
ens = {c: an.score(np.mean([an.P[k] for k in ks], 0))[0] for c, ks in an.cfgs.items() if c not in excl}
orden = sorted(ens, key=ens.get, reverse=True)
acc = []
for i, c in enumerate(orden[:12]):
    acc += an.cfgs[c]
    s, r = an.score(np.mean([an.P[k] for k in acc], 0))
    print(f'k={i+1:2d} +{c:16s} ({ens[c]:.4f}) → {len(acc):2d} modelos · {s:.4f} · {np.round(r,4)}')
# control: solo semillas de N8 (si hay > 3)
ks = an.cfgs.get('N8', [])
for n in range(1, len(ks) + 1):
    print(f'N8 con {n} semillas: {an.score(np.mean([an.P[k] for k in ks[:n]],0))[0]:.4f}')
