"""
Arma train/exp/mix-val/: UNA corrida de Kaggle que entrena, sin junio-2 (validación desde 2024061600),
la CNN de referencia y la U-Net v2 con semillas 0 y 1, guarda las predicciones de validación
y calcula con local_score: (a) ensamble CNN, (b) ensamble U-Net, (c) promedio 50/50 de (a) y (b).

    python train/exp/construir_mixto.py
"""
import json
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
FAMILIAS = {
    "mv-cnn": {"SEEDS": [0, 1]},
    "mv-unet": {"SEEDS": [0, 1], "USE_TERRAIN": True, "USE_UNET": True, "USE_COSINE": True, "USE_EMA": True},
}

celdas = {}
for nombre, cfg in FAMILIAS.items():
    subprocess.run([sys.executable, str(EXP / "generar.py"), nombre, json.dumps(cfg)], check=True)
    nb = json.loads((EXP / nombre / "notebook.ipynb").read_text(encoding="utf-8"))
    celdas[nombre] = ["".join(c["source"]) for c in nb["cells"]
                      if c["cell_type"] == "code" and "sample_submission" not in "".join(c["source"])
                      and "if FULL_TRAIN:" not in "".join(c["source"])[:20]]

codigo = f'''import json, os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
CELDAS = json.loads({json.dumps(json.dumps(celdas))})
R = {{}}
for nombre, cs in CELDAS.items():
    g = {{'__name__': '__main__'}}
    for s in cs:
        exec(s, g)
    os.rename('resultados_v2.csv', f'resultados_{{nombre}}.csv')
    R[nombre] = dict(P=np.stack(g['preds_val']), Y=g['Ytr'][g['val']], t=g['ttr'][g['val']], score=g['local_score'])
assert (R['mv-cnn']['t'] == R['mv-unet']['t']).all() and np.array_equal(R['mv-cnn']['Y'], R['mv-unet']['Y'])
np.savez_compressed('preds_val.npz', cnn=R['mv-cnn']['P'].astype(np.float32), unet=R['mv-unet']['P'].astype(np.float32),
                    times=R['mv-cnn']['t'])
local_score, Y = R['mv-cnn']['score'], R['mv-cnn']['Y']
A, B = R['mv-cnn']['P'].mean(0), R['mv-unet']['P'].mean(0)
filas = []
for etiqueta, P in [('cnn_seed0', R['mv-cnn']['P'][0]), ('cnn_seed1', R['mv-cnn']['P'][1]),
                    ('unet_seed0', R['mv-unet']['P'][0]), ('unet_seed1', R['mv-unet']['P'][1]),
                    ('a_ens_cnn', A), ('b_ens_unet', B), ('c_mixto_50_50', (A + B) / 2)]:
    for recorte in (False, True):
        Q = P.copy()
        if recorte:
            Q[..., 0] = Q[..., 0].clip(0, 100)
        sc, rm = local_score(Q, Y)
        filas.append(dict(caso=etiqueta, rh_recortada=recorte, score_val=round(float(sc), 4),
                          **{{f'rmse_{{k}}': float(v) for k, v in rm.items()}}))
res = pd.DataFrame(filas); res.to_csv('resultados_mixto.csv', index=False); print(res.to_string())'''

nb = {"cells": [{"cell_type": "code", "execution_count": None, "id": "mix-01", "metadata": {}, "outputs": [],
                 "source": codigo.splitlines(keepends=True)}],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
carpeta = EXP / "mix-val"
carpeta.mkdir(exist_ok=True)
(carpeta / "notebook.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
meta = json.loads((EXP / "mv-cnn" / "kernel-metadata.json").read_text(encoding="utf-8"))
meta.update(id="patrickjaeroock/hiapucp-mix-val", title="hiapucp-mix-val")
(carpeta / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(carpeta, meta["id"])
