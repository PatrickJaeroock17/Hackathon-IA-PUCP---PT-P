"""
Genera train/exp/<id>/{notebook.ipynb, kernel-metadata.json} a partir de train/experimento_v2.ipynb.

Los valores van escritos directamente en la celda de flags (Kaggle no tiene variables de entorno).

    python train/exp/generar.py <id> '<json con los flags que cambian>'
"""
import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
BASE = EXP.parent / "experimento_v2.ipynb"
USUARIO = "patrickjaeroock"
COMPETENCIA = "hackathon-ia-pucp-2026"

# Referencia: todos los flags apagados (CNN del starter), semillas 0 y 1
DEFECTO = dict(
    USE_TERRAIN=False, USE_UNET=False, USE_UV_WEIGHT=False, USE_COSINE=False, USE_EMA=False,
    OFFSETS=[-2, -1, 0],     # horas del GFS respecto de t
    LOSS_R_DESDE=None,       # None: pérdida original. 'YYYYMMDDHH': pondera con RMSE_clim de [desde, INICIO_VAL) de train
    EPOCHS=25, UV_WEIGHT=1.5, LR=2e-3, EMA_DECAY=0.995, UNET_WIDTH=48, DROPOUT=0.1,
    SEEDS=[0, 1],
    FULL_TRAIN=False,        # True: entrena con todo el train y genera submission.csv
    STOP_EPOCHS=None,        # FULL_TRAIN: época final de cada semilla (misma agenda de EPOCHS épocas)
)

CELDA_FLAGS = '''# ---------------- CONFIGURACIÓN DEL EXPERIMENTO {exp_id} ----------------
{asignaciones}
BATCH = 32
SEED = SEEDS[0]
INICIO_VAL = '2024061600'
EXP_ID = '{exp_id}'
CONFIG = dict({config})
print(EXP_ID, CONFIG)'''

CELDA_VENTANAS = '''def windows(X, t):
    ts = pd.to_datetime(t, format='%Y%m%d%H')
    pos = {k: i for i, k in enumerate(ts)}
    out = np.empty((len(X), len(OFFSETS)) + X.shape[1:], np.float32)
    for i, k in enumerate(ts):
        for j, off in enumerate(OFFSETS):
            idx = pos.get(k + pd.Timedelta(hours=off), None)
            if idx is None and off > 0:            # hora futura ausente: la más cercana disponible
                for o in range(off - 1, 0, -1):
                    idx = pos.get(k + pd.Timedelta(hours=o), None)
                    if idx is not None:
                        break
            out[i, j] = X[idx] if idx is not None else X[i]
    return out   # (n, len(OFFSETS), 17, 13, 4)

Wtr, Wte = windows(Xtr, ttr), windows(Xte, tte)
print(Wtr.shape, Wte.shape)'''

CELDA_ENTRENAR = '''assert dev == 'cuda', 'Esta corrida necesita GPU'
print(torch.cuda.get_device_name(0))

# Pesos por variable de la pérdida alineada: (anom_sd / RMSE_clim)^2, con data de train solamente
if LOSS_R_DESDE is None:
    W_VAR = None
else:
    sel = trn & (ttr >= LOSS_R_DESDE) & (ttr < INICIO_VAL)
    R = np.sqrt(((clim_all[hour(ttr[sel])] - Ytr[sel]) ** 2).mean(axis=(0, 1, 2)))
    w = (anom_sd / R) ** 2
    W_VAR = to_t(w / w.mean())
    print('RMSE_clim', dict(zip(VARS, R.round(3))), 'pesos', dict(zip(VARS, W_VAR.cpu().numpy().round(3))))

PESOS = to_t([1.0, 1.0, UV_WEIGHT, UV_WEIGHT])      # RH, T, U, V
def perdida(pred, y):
    w = torch.ones(4, device=dev)
    if USE_UV_WEIGHT:
        w = w * PESOS
    if W_VAR is not None:
        w = w * W_VAR
    if not USE_UV_WEIGHT and W_VAR is None:
        return F.mse_loss(pred, y)
    return ((pred - y) ** 2 * w).mean() / w.mean()

def entrenar(seed, parar_en):
    torch.manual_seed(seed); np.random.seed(seed)
    model = (UNet(UNET_WIDTH, DROPOUT) if USE_UNET else Net()).to(dev)
    n_params = sum(p.numel() for p in model.parameters())
    assert n_params < 5e6, 'El modelo pasa de 5 M de parámetros'
    itr = np.where(trn)[0]
    total_steps = EPOCHS * int(np.ceil(len(itr) / BATCH))
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    if USE_COSINE:
        warm = max(1, int(0.05 * total_steps))
        def factor(s):
            if s < warm:
                return (s + 1) / warm
            p = min(1.0, (s - warm) / max(1, total_steps - warm))
            return 0.01 + 0.99 * 0.5 * (1 + np.cos(np.pi * p))
        sched = torch.optim.lr_scheduler.LambdaLR(opt, factor)
    else:
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=total_steps)
    ema = copy.deepcopy(model).eval() if USE_EMA else None
    step = 0
    best, best_state, best_ep, best_rmse = -9e9, None, 0, None
    for ep in range(parar_en):
        model.train(); np.random.shuffle(itr); t0 = time.time(); suma = 0.0
        for s in range(0, len(itr), BATCH):
            b = itr[s:s+BATCH]
            x, h = prep(Wtr[b], ttr[b])
            y = (to_t(Ytr[b]) - CLIM[h]) / ASD
            loss = perdida(model(x, h.float()), y)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            step += 1
            if USE_EMA:
                d = min(EMA_DECAY, (1 + step) / (10 + step))
                with torch.no_grad():
                    for e, p in zip(ema.parameters(), model.parameters()):
                        e.lerp_(p, 1 - d)
            suma += loss.item() * len(b)
        evaluado = ema if USE_EMA else model
        msg = f'seed {seed} · época {ep+1:02d} · loss {suma/len(itr):.3f}'
        if not FULL_TRAIN:
            sc, per_var = local_score(predict(evaluado, Wtr[val], ttr[val]), Ytr[val])
            msg += f' · score val {sc:.4f}'
            if sc > best:
                best, best_ep, best_rmse = sc, ep + 1, per_var
                best_state = {k: v.clone() for k, v in evaluado.state_dict().items()}
        print(msg + f' · {time.time()-t0:.0f}s')
    final = ema if USE_EMA else model
    if not FULL_TRAIN:
        final.load_state_dict(best_state)
    return final.eval(), n_params, best, best_ep, best_rmse

filas, preds_val, preds_test = [], [], []
os.makedirs('models', exist_ok=True)
for i, seed in enumerate(SEEDS):
    parar_en = STOP_EPOCHS[i] if FULL_TRAIN else EPOCHS
    model, n_params, best, best_ep, best_rmse = entrenar(seed, parar_en)
    fila = dict(id=EXP_ID, tipo='semilla', seed=seed, params_M=round(n_params / 1e6, 3))
    if FULL_TRAIN:
        preds_test.append(predict(model, Wte, tte))
        torch.save(model.state_dict(), f'models/{EXP_ID}_seed{seed}.pt')
        fila.update(mejor_epoca=parar_en)
    else:
        preds_val.append(predict(model, Wtr[val], ttr[val]))
        fila.update(mejor_epoca=best_ep, score_val=round(float(best), 4),
                    **{f'rmse_{k}': float(v) for k, v in best_rmse.items()})
    filas.append(fila)
    pd.DataFrame(filas).to_csv('resultados_v2.csv', index=False)

if not FULL_TRAIN and len(preds_val) > 1:
    sc, per_var = local_score(np.mean(preds_val, axis=0), Ytr[val])
    filas.append(dict(id=EXP_ID, tipo=f'ensamble_{len(preds_val)}', score_val=round(float(sc), 4),
                      **{f'rmse_{k}': float(v) for k, v in per_var.items()}))
    pd.DataFrame(filas).to_csv('resultados_v2.csv', index=False)
resultados = pd.DataFrame(filas)
print(resultados.to_string())'''

CELDA_SUBMISSION = '''if FULL_TRAIN:
    sample = pd.read_csv(find('sample_submission.csv'))
    P = np.mean(preds_test, axis=0)                              # ensamble de semillas
    assert np.isfinite(P).all()
    pos = {k: i for i, k in enumerate(tte)}
    parts = sample['id'].str.split('_', expand=True)
    ti = parts[0].map(pos).values; r = parts[1].astype(int).values; c = parts[2].astype(int).values
    sub = pd.DataFrame({'id': sample['id']})
    for k, v in enumerate(VARS):
        sub[v] = P[ti, r, c, k].round(3)
    assert not sub.isna().any().any()
    sub.to_csv('submission.csv', index=False)
    np.savez_compressed('models/stats.npz', mu_x=mu_x, sd_x=sd_x, clim=clim_all, anom_sd=anom_sd)
    with open(f'models/{EXP_ID}.json', 'w') as f:
        json.dump(CONFIG, f, indent=2)
    print(sub.shape); print(sub.describe().round(2))'''


def reemplazar(texto, viejo, nuevo, veces=1):
    assert texto.count(viejo) == veces, f"{viejo!r}: {texto.count(viejo)} apariciones, esperaba {veces}"
    return texto.replace(viejo, nuevo)


def generar(exp_id, cambios):
    desconocidos = set(cambios) - set(DEFECTO)
    assert not desconocidos, f"flags desconocidos: {desconocidos}"
    cfg = {**DEFECTO, **cambios}
    if cfg["FULL_TRAIN"]:
        assert cfg["STOP_EPOCHS"] and len(cfg["STOP_EPOCHS"]) == len(cfg["SEEDS"])

    nb = json.loads(BASE.read_text(encoding="utf-8"))
    celdas = {c["id"]: c for c in nb["cells"]}
    src = {k: "".join(c["source"]) for k, c in celdas.items()}

    src["v2-01"] = "import os\n\n" + CELDA_FLAGS.format(
        exp_id=exp_id,
        asignaciones="\n".join(f"{k} = {v!r}" for k, v in cfg.items()),
        config=", ".join(f"{k}={k}" for k in cfg))
    src["v2-09"] = reemplazar(src["v2-09"], "val = ttr >= '2024061600'\ntrn = ~val",
                              "val = ttr >= INICIO_VAL\ntrn = np.ones(len(ttr), bool) if FULL_TRAIN else ~val")
    src["v2-11"] = CELDA_VENTANAS
    s = src["v2-15"]
    s = reemplazar(s, "x.permute(0, 1, 4, 2, 3).reshape(B, 12, 17, 13)",
                   "x.permute(0, 1, 4, 2, 3).reshape(B, 4 * len(OFFSETS), 17, 13)")
    s = reemplazar(s, "nn.Conv2d(14, w,", "nn.Conv2d(NCH, w,", 2)
    s = reemplazar(s, "w + 14 + STATIC", "w + NCH + STATIC")
    s = reemplazar(s, "def a_3km(f):", "NCH = 4 * len(OFFSETS) + 2\n\ndef a_3km(f):")
    src["v2-15"] = s
    src["v2-16"] = CELDA_ENTRENAR
    src["v2-18"] = CELDA_SUBMISSION

    # se quitan los gráficos de ejemplo y el guardado antiguo: no aportan al experimento
    quitar = {"v2-06", "v2-07", "v2-19", "v2-20"}
    nb["cells"] = [c for c in nb["cells"] if c["id"] not in quitar]
    for c in nb["cells"]:
        c["source"] = src[c["id"]].splitlines(keepends=True)
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None

    carpeta = EXP / exp_id
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "notebook.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    slug = f"hiapucp-{exp_id}".lower().replace("_", "-")
    meta = dict(id=f"{USUARIO}/{slug}", title=slug, code_file="notebook.ipynb", language="python",
                kernel_type="notebook", is_private=True, enable_gpu=True, enable_internet=False,
                machine_shape="NvidiaTeslaT4", dataset_sources=[], competition_sources=[COMPETENCIA],
                kernel_sources=[], model_sources=[])
    (carpeta / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(carpeta, meta["id"])


if __name__ == "__main__":
    generar(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
