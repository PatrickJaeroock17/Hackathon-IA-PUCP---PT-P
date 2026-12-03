"""Diagnóstico del error en B (val junio) del ensamble N8 de 18 semillas."""
import sys, importlib.util, io, contextlib, pathlib, numpy as np, pandas as pd
V4 = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('an', V4 / 'analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
P = np.mean([an.P[f'N8__s{s}'] for s in range(18)], 0)
Y, H, D = an.Yva, an.H[an.iva], an.DEN
ts = an.TS[an.iva]
E = P - Y
V = ['RH', 'T', 'U', 'V']
print('score', round(an.score(P)[0], 4))
tot = (E ** 2).mean((0, 1, 2))
g = E.mean((0, 1, 2))
bh = np.stack([E[H == h].mean(0) for h in range(24)])          # sesgo por hora×píxel
bhp = bh[H]
res = E - bhp
print('\n--- descomposición MSE (fracción) ---')
for k, v in enumerate(V):
    print(f'{v}: RMSE {np.sqrt(tot[k]):.3f} (ratio {np.sqrt(tot[k])/D[k]:.3f}) · sesgo global {g[k]:+.3f} ({g[k]**2/tot[k]:.1%}) · '
          f'sesgo hora×píxel {(bhp[...,k]**2).mean()/tot[k]:.1%} · resto {(res[...,k]**2).mean()/tot[k]:.1%}')
print('\n--- ratio RMSE/denom por hora UTC (cada 3h) ---')
for h in range(0, 24, 3):
    m = H == h
    r = np.sqrt((E[m] ** 2).mean((0, 1, 2))) / D
    b = E[m].mean((0, 1, 2))
    print(f'{h:02d}h ratios {np.round(r, 3)} sesgo {np.round(b, 2)}')
print('\n--- sesgo medio por semana de junio ---')
wk = np.asarray((ts.day - 1) // 7)
for w in range(5):
    m = wk == w
    if m.any(): print(f'sem {w}: sesgo {np.round(E[m].mean((0,1,2)),2)} · ratios {np.round(np.sqrt((E[m]**2).mean((0,1,2)))/D,3)}')
# ¿cuánto ganaríamos si quitáramos el sesgo global de junio? (oráculo, solo diagnóstico)
print('\noráculo: sin sesgo global', round(an.score(P - g)[0], 4), '· sin sesgo hora×píxel', round(an.score(P - bhp)[0], 4))
# zona: error por píxel vs altura
st = np.load(an.RAIZ / 'data' / 'static.npz'); dem = st['dem']
pr = np.sqrt((E ** 2).mean(0))                                   # (70,35,4)
q = np.quantile(dem, [0, .25, .5, .75, 1])
print('\n--- RMSE/denom por cuartil de altura ---')
for i in range(4):
    m = (dem >= q[i]) & (dem <= q[i+1])
    print(f'altura {q[i]:.0f}-{q[i+1]:.0f} m: {np.round(np.sqrt((pr[m]**2).mean(0))/D,3)}')
# varianza: dispersión entre semillas vs error
S = np.stack([an.P[f'N8__s{s}'] for s in range(18)])
sp = S.std(0).mean((0, 1, 2))
print('\ndispersión media entre semillas', np.round(sp, 3), 'vs RMSE', np.round(np.sqrt(tot), 3))
# ¿el modelo tiene poca amplitud? regresión y ~ a + b·pred (anomalía respecto a clim)
c = an.clim[H]
for k, v in enumerate(V):
    pa, ya = (P - c)[..., k].ravel(), (Y - c)[..., k].ravel()
    b = np.cov(pa, ya)[0, 1] / pa.var()
    print(f'{v}: pendiente y_anom ~ pred_anom {b:.3f} · corr {np.corrcoef(pa, ya)[0,1]:.3f} · std pred/obs {pa.std()/ya.std():.3f}')
