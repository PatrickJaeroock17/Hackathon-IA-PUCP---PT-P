import sys, io, contextlib, importlib.util, numpy as np
V4 = sys.argv[1]
spec = importlib.util.spec_from_file_location('an', V4 + '/analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
P = np.mean([an.P[f'N8__s{s}'] for s in range(18)], 0); Yv = an.Yva; Hv = an.H[an.iva]
E = Yv - P
bias = np.stack([E[Hv==k].mean(0) for k in range(24)])
np.set_printoptions(linewidth=200, suppress=True)
print('sesgo por hora (media espacial) RH:', bias[...,0].mean((1,2)).round(1))
print('sesgo por hora T:', bias[...,1].mean((1,2)).round(2))
# descomposición: media temporal (mapa fijo) + hora media + resto
m_map = bias.mean(0); m_h = bias.mean((1,2))
tot = (E**2).mean((0,1,2))
print('frac MSE mapa fijo', ((m_map**2).mean((0,1))/tot).round(3), ' hora (global)', ((m_h**2).mean(0)/tot).round(3),
      ' hora×píxel total', ((bias**2).mean((0,1,2))/tot).round(3))
# amplitud diurna pred vs obs por píxel
cp = np.stack([P[Hv==k].mean(0) for k in range(24)]); co = np.stack([Yv[Hv==k].mean(0) for k in range(24)])
ap = cp - cp.mean(0); ao = co - co.mean(0)
b = (ap*ao).sum((0,1,2))/(ap**2).sum((0,1,2))
print('pendiente diurno obs~pred (1 = amplitud correcta):', b.round(3))
# varianza día a día: amplitud de anomalías respecto del ciclo medio
dp = P - cp[Hv]; do = Yv - co[Hv]
print('pendiente anomalías obs~pred:', ((dp*do).sum((0,1,2))/(dp**2).sum((0,1,2))).round(3), ' sd ratio pred/obs', (dp.std((0,1,2))/do.std((0,1,2))).round(3))
# sesgo dependiente del nivel: obs-pred vs pred (por var) -> ¿pendiente != 1 en niveles?
for v in range(4):
    x = P[...,v].ravel(); y = Yv[...,v].ravel(); A = np.vstack([x, np.ones_like(x)]).T
    print('var', v, 'obs = a*pred + c:', np.linalg.lstsq(A, y, rcond=None)[0].round(3))
