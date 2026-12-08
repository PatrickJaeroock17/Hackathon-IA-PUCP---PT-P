# ¿El sesgo hora×píxel de junio (val B) se anticipa con la deriva estacional del desfase WRF−GFS medida SOLO en feb–may?
import sys, io, contextlib, importlib.util, numpy as np, pandas as pd, torch, torch.nn.functional as F
V4 = sys.argv[1]
spec = importlib.util.spec_from_file_location('an', V4 + '/analizar.py'); sys.argv = [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    an = importlib.util.module_from_spec(spec); spec.loader.exec_module(an)
P = np.mean([an.P[f'N8__s{s}'] for s in range(18)], 0)
print('N8x18', round(an.score(P)[0], 4))
tr = np.load(str(an.RAIZ / 'data/train.npz')); st = np.load(str(an.RAIZ / 'data/static.npz'))
X = tr['X']; Y = an.Y; H = an.H; TS = an.TS
glat, glon, wlat, wlon = st['gfs_lats'], st['gfs_lons'], st['wrf_lats'], st['wrf_lons']
LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
g = torch.tensor(np.stack([(LON-glon[0])/(glon[-1]-glon[0])*2-1, (LAT-glat[0])/(glat[-1]-glat[0])*2-1], -1)[None], dtype=torch.float32)
GI = F.grid_sample(torch.tensor(X).permute(0,3,1,2), g.expand(len(X),-1,-1,-1), align_corners=True).permute(0,2,3,1).numpy()
itr, iva = an.itr, an.iva
def off(idx):  # desfase WRF − GFS interp por hora y píxel
    return np.stack([(Y[idx][H[idx]==k] - GI[idx][H[idx]==k]).mean(0) for k in range(24)])
O_all = off(itr)
bias = np.stack([(an.Yva - P)[H[iva]==k].mean(0) for k in range(24)])   # sesgo real en junio (obs − pred)
print('MSE del sesgo hora×píxel / MSE total por var:', ((bias**2).mean((0,1,2)) / ((an.Yva-P)**2).mean((0,1,2))).round(3))
for nd in [15, 30, 45]:
    rec = itr[np.asarray(TS[itr] > TS[itr].max() - pd.Timedelta(days=nd))]
    D = off(rec) - O_all
    c = [np.corrcoef(D[..., v].ravel(), bias[..., v].ravel())[0, 1] for v in range(4)]
    out = []
    for s in [0.25, 0.5, 0.75, 1.0]:
        Q = P + s * D[H[iva]]
        out.append(f's{s}: {an.score(Q)[0]:.4f} {np.round(an.score(Q)[1],3)}')
    print(f'recientes {nd} d · corr(deriva, sesgo) {np.round(c,2)}'); print('   ', '\n    '.join(out))
# solo RH / solo T
rec = itr[np.asarray(TS[itr] > TS[itr].max() - pd.Timedelta(days=30))]
D = off(rec) - O_all
for v in range(4):
    for s in [0.5, 1.0]:
        Q = P.copy(); Q[..., v] += s * D[H[iva]][..., v]; print('solo', an.VARS if hasattr(an,'VARS') else v, v, s, round(an.score(Q)[0], 4))
