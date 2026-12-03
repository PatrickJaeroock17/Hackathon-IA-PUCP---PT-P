"""Corrección de sesgo reciente, validación honesta en B.
Sesgo b = media de (pred − obs) de modelos N8 entrenados hasta 15-may (s1b15) en 16–31 may, por hora×píxel,
suavizado k×k. Se aplica a las predicciones de junio del ensamble N8 de B (entrenado feb–may): p' = p − s·b.
Pre-registrado antes de ver resultados: hora×píxel, k=5, s=0.5.
    python train/exp/v4/sesgo.py
"""
import sys, importlib.util, io, contextlib, pathlib, numpy as np
V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)

def box(a, k):
    if k == 1: return a
    p = k // 2
    c = np.pad(a, ((0, 0), (p, p), (p, p), (0, 0)), mode='edge').cumsum(1).cumsum(2)
    c = np.pad(c, ((0, 0), (1, 0), (1, 0), (0, 0)))
    return (c[:, k:, k:] - c[:, :-k, k:] - c[:, k:, :-k] + c[:, :-k, :-k]) / (k * k)

def sesgo_reciente(npz, desde, hasta, n_seeds=None):
    """Sesgo por hora×píxel (24,70,35,4) y global por píxel de un preds_<esquema>.npz, en [desde, hasta)."""
    d = np.load(npz); idx = d['idx_va']
    ks = sorted(k for k in d.files if k.startswith('N8__s'))[:n_seeds]
    P = np.mean([d[k].astype(np.float32) for k in ks], 0)
    t = an.t[idx]; m = (t >= desde) & (t < hasta)
    E = P[m] - an.Y[idx][m]; H = an.H[idx][m]
    return np.stack([E[H == h].mean(0) for h in range(24)]), E.mean(0), len(ks), m.sum()

if __name__ == '__main__':
    bh, bp, n, nh = sesgo_reciente(V4 / 's1b15' / 'salida' / 'preds_B15.npz', '2024051600', '2024060100')
    print(f'sesgo de {n} modelos en {nh} horas (16–31 may). Sesgo global: {np.round(bp.mean((0, 1)), 2)}')
    H = an.H[an.iva]
    for nm in [6, 12, 18]:
        P = np.mean([an.P[f'N8__s{s}'] for s in range(nm)], 0)
        s0, r0 = an.score(P)
        print(f'\nN8 {nm} semillas en junio: {s0:.4f} {np.round(r0, 3)}')
        for tipo, b in [('hora×píxel', bh), ('píxel', bp[None])]:
            for k in [1, 5, 11]:
                bs = box(b, k)
                line = f'  {tipo:10s} k={k:2d}:'
                for s in [0.25, 0.5, 0.75, 1.0]:
                    pp = P - s * (bs[H] if tipo == 'hora×píxel' else bs[0])
                    pp[..., 0] = pp[..., 0].clip(0, 100)
                    line += f' s={s}→{an.score(pp)[0]:.4f}'
                print(line)
        bs = box(bh, 5); pp = P - 0.5 * bs[H]; pp[..., 0] = pp[..., 0].clip(0, 100)
        s1, r1 = an.score(pp)
        print(f'  PRE-REGISTRADO (hora×píxel, k=5, s=0.5): {s1:.4f} ({s1 - s0:+.4f}) {np.round(r1, 3)}')
        # por semilla (modelos sueltos): ¿mejoran todos?
        if nm == 6:
            d = [an.score(an.P[f'N8__s{s}'] - 0.5 * bs[H])[0] - an.score(an.P[f'N8__s{s}'])[0] for s in range(18)]
            print(f'  por semilla (18 modelos sueltos): mejora media {np.mean(d):+.4f}, mín {np.min(d):+.4f}, todos > 0: {all(x > 0 for x in d)}')
