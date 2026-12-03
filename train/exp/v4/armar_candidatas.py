"""Arma las candidatas v4 a partir de las salidas de los kernels finales.

    python train/exp/v4/armar_candidatas.py <carpeta_destino> <run> [<run> ...]

Promedia las predicciones de test (fp32) de todos los modelos de los runs dados, escribe submission.csv
(RH ya recortada a [0, 100] dentro del modelo), y junta los .pt en un solo modelo.pt.
"""
import sys, pathlib
import numpy as np, pandas as pd, torch

V4 = pathlib.Path(__file__).resolve().parent
RAIZ = V4.parents[2]
dest = pathlib.Path(sys.argv[1]); runs = sys.argv[2:]
dest.mkdir(parents=True, exist_ok=True)
preds, ck, eval_t = {}, {}, None
for r in runs:
    sal = V4 / r / 'salida'
    d = np.load(sal / 'test_preds.npz')
    eval_t = d['eval_t'] if eval_t is None else eval_t
    assert (d['eval_t'] == eval_t).all()
    for k in d.files:
        if k != 'eval_t':
            assert k not in preds; preds[k] = d[k].astype(np.float32)
    for f in sal.glob('downscaler_*.pt'):
        c = torch.load(f, map_location='cpu', weights_only=False)
        for name in c:
            if name not in ck:
                ck[name] = c[name]
            else:   # misma config en otro run (otras semillas): mismos cfg y buffers → se juntan las semillas
                assert ck[name]['cfg'] == c[name]['cfg']
                assert all(torch.equal(ck[name]['buffers'][k], c[name]['buffers'][k]) for k in ck[name]['buffers'])
                ck[name]['state_dicts'] = ck[name]['state_dicts'] + c[name]['state_dicts']
P = np.mean(list(preds.values()), 0)
print(len(preds), 'modelos:', sorted(preds))
n = len(eval_t)
ti = np.repeat(np.arange(n), 70 * 35); rr = np.tile(np.repeat(np.arange(70), 35), n); cc = np.tile(np.arange(35), 70 * n)
sub = pd.DataFrame({'id': [f'{eval_t[a]}_{b:02d}_{e:02d}' for a, b, e in zip(ti, rr, cc)]})
for k, v in enumerate(['RH', 'T', 'U', 'V']):
    sub[v] = P[ti, rr, cc, k].round(3)
ref = pd.read_csv(RAIZ / 'data' / 'sample_submission.csv')
assert list(sub.columns) == list(ref.columns) and (sub['id'].values == ref['id'].values).all()
assert sub[['RH', 'T', 'U', 'V']].notna().all().all() and len(sub) == 646800
assert sub.RH.between(0, 100).all()
sub.to_csv(dest / 'submission.csv', index=False)
torch.save(ck, dest / 'modelo.pt')
mb = (dest / 'modelo.pt').stat().st_size / 1e6
print(f'{dest}/submission.csv {sub.shape} · modelo.pt {mb:.1f} MB · configs {list(ck)} · '
      f'modelos {sum(len(c["state_dicts"]) for c in ck.values())}')
print(sub[['RH', 'T', 'U', 'V']].describe().loc[['mean', 'std', 'min', 'max']].round(2))
assert mb < 100
