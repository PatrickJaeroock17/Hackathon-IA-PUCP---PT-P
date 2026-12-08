"""
Recalcula las cifras de confiabilidad que muestra WARAY ("¿Cómo funciona y qué tan confiable es?").

Compara lo que predice el modelo con el WRF oficial de la competencia en la ventana de validación
(16-30 jun 2024) y mide lo que le importa al agricultor:

  HELADA · mínima de cada noche (6 p. m. - 8 a. m.) en cada celda de 3 km
           - error medio de la mínima (°C)
           - de las noches que de verdad helaron (WRF < 0 °C), cuántas avisó la app ("Posible helada", < 1.5 °C)
           - de las noches que avisó, cuántas NO helaron (falsas alarmas)
  FUEGO  · índice de Fosberg por hora y celda
           - de las horas realmente peligrosas (WRF >= 20), cuántas marcó la app como "Alto" o más (>= 16)
           - de las horas que marcó, cuántas no eran peligrosas (falsas alarmas)

Uso (desde la carpeta del repo):
    python app/validacion.py            -> validación honesta: modelo reentrenado SIN ver 16-30 jun
                                           (lee app/salidas/validacion_16-30jun.npz)
    python app/validacion.py --rapido   -> usa models/ensemble.pt, que SÍ vio esas fechas (cifras optimistas,
                                           solo para probar que el script corre)

Para generar app/salidas/validacion_16-30jun.npz (CPU: ~1 h; GPU: ~10 min):
    Windows CMD:  set "VALIDATE=1" && python train\\submission_pipeline.py
    Linux/Mac:    VALIDATE=1 python train/submission_pipeline.py
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
from riesgo import (PUEBLOS, HELADA_POSIBLE, HELADA_PROBABLE, corregir_arranque, ffwi,   # noqa: E402
                    minima_nocturna)

RUTA_VAL = AQUI / 'salidas' / 'validacion_16-30jun.npz'
INICIO_VAL = '2024061600'
FUEGO_REAL, FUEGO_APP = 20.0, 16.0        # WRF >= 20 = hora peligrosa; la app marca "Alto" desde 16 (ver riesgo.py)


def cargar_wrf():
    tr = np.load(RAIZ / 'data' / 'train.npz')
    t = tr['times'].astype(str)
    return tr['X'], tr['Y'], t


def prediccion(rapido):
    if not rapido and RUTA_VAL.exists():
        z = np.load(RUTA_VAL)
        if 'Y' in z.files:          # el archivo ya trae el WRF real de 16-30 jun: no hace falta la data de Kaggle
            P, Yv, tP = z['P'], z['Y'], z['times'].astype(str)
            return (corregir_arranque(P, tP), corregir_arranque(Yv, tP), tP,
                    'ensamble reentrenado con 18 feb - 15 jun (no vio 16-30 jun)')
    if not (RAIZ / 'data' / 'train.npz').exists():
        sys.exit('Falta data/train.npz (data de Kaggle). Bájala como dice data/README.md.')
    X, Y, t = cargar_wrf()
    val = t >= INICIO_VAL
    if rapido:
        from downscaler import Downscaler, MAX_LAG
        i0 = int(np.argmax(val)) - MAX_LAG
        print('Modo rápido: models/ensemble.pt (entrenado con todo el train, incluye 16-30 jun) ...', flush=True)
        P, tP = Downscaler().predecir(X[i0:], t[i0:])
        keep = tP >= INICIO_VAL
        P, tP = P[keep], tP[keep]
        fuente = 'models/ensemble.pt (vio estas fechas al entrenar: cifras optimistas)'
    else:
        if not RUTA_VAL.exists():
            sys.exit(f'No encuentro {RUTA_VAL.relative_to(RAIZ)}.\n'
                     'Genéralo primero (reentrena sin 16-30 jun, CPU ~1 h):\n'
                     '  Windows CMD:  set "VALIDATE=1" && python train\\submission_pipeline.py\n'
                     '  Linux/Mac:    VALIDATE=1 python train/submission_pipeline.py\n'
                     'O prueba el script con:  python app/validacion.py --rapido')
        z = np.load(RUTA_VAL)
        P, tP = z['P'], z['times'].astype(str)
        fuente = 'ensamble reentrenado con 18 feb - 15 jun (no vio 16-30 jun)'
    pos = {k: i for i, k in enumerate(t)}
    Yv = Y[[pos[k] for k in tP]]
    # La hora 00 UTC del WRF trae valores de arranque no físicos: se corrige igual en ambos (como en la app).
    P, Yv = corregir_arranque(P, tP), corregir_arranque(Yv, tP)
    return P, Yv, tP, fuente


def celdas_lugares():
    st = dict(np.load(RAIZ / 'data' / 'static.npz'))
    ij = {(int(np.abs(st['wrf_lats'] - la).argmin()), int(np.abs(st['wrf_lons'] - lo).argmin()))
          for la, lo in PUEBLOS.values()}
    m = np.zeros((70, 35), bool)
    for i, j in ij:
        m[i, j] = True
    return m


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def txt(v):
    return 'sin casos' if v is None else f'{v} %'


def metricas_helada(P, Y, t, mascara):
    mp, my = minima_nocturna(P, t), minima_nocturna(Y, t)
    noches = [f for f in mp if f in my]
    p = np.stack([mp[f][mascara] for f in noches]).ravel()
    y = np.stack([my[f][mascara] for f in noches]).ravel()
    helo = y < 0
    aviso = p < HELADA_POSIBLE
    probable = p < HELADA_PROBABLE
    return {
        'noches': len(noches), 'casos': int(p.size),
        'error_medio_C': round(float(np.abs(p - y).mean()), 2),
        'sesgo_C': round(float((p - y).mean()), 2),
        'noches_con_helada_real': int(helo.sum()),
        'detectadas_pct': pct((helo & aviso).sum(), helo.sum()),
        'avisos': int(aviso.sum()),
        'falsas_alarmas_pct': pct((aviso & ~helo).sum(), aviso.sum()),
        'helada_probable_acierta_pct': pct((probable & helo).sum(), probable.sum()),
    }


def metricas_fuego(P, Y, mascara):
    fp = ffwi(P[..., 1], P[..., 0], P[..., 2], P[..., 3])[:, mascara].ravel()
    fy = ffwi(Y[..., 1], Y[..., 0], Y[..., 2], Y[..., 3])[:, mascara].ravel()
    real, marca = fy >= FUEGO_REAL, fp >= FUEGO_APP
    return {
        'casos': int(fp.size), 'error_medio_indice': round(float(np.abs(fp - fy).mean()), 2),
        'horas_peligrosas_reales': int(real.sum()),
        'detectadas_pct': pct((real & marca).sum(), real.sum()),
        'marcadas': int(marca.sum()),
        'falsas_alarmas_pct': pct((marca & ~real).sum(), marca.sum()),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rapido', action='store_true', help='usa models/ensemble.pt (vio 16-30 jun: optimista)')
    a = ap.parse_args()
    P, Y, t, fuente = prediccion(a.rapido)
    zonas = {'todo el dominio (2450 celdas de 3 km)': np.ones((70, 35), bool),
             f'los {len(PUEBLOS)} lugares de la app': celdas_lugares()}
    res = {'ventana': f'{t[0]} - {t[-1]} UTC ({len(t)} horas)', 'modelo': fuente, 'zonas': {}}
    print(f"\nWARAY · validación contra el WRF oficial · {res['ventana']}\nModelo: {fuente}\n")
    for nombre, m in zonas.items():
        h, f = metricas_helada(P, Y, t, m), metricas_fuego(P, Y, m)
        res['zonas'][nombre] = {'helada': h, 'fuego': f}
        print(f'== {nombre} ==')
        print(f"  HELADA  error medio de la mínima nocturna: {h['error_medio_C']} °C (sesgo {h['sesgo_C']:+} °C, "
              f"{h['casos']} noches×celda)")
        print(f"          noches que helaron de verdad: {h['noches_con_helada_real']} -> la app avisó "
              f"{txt(h['detectadas_pct'])}")
        print(f"          de sus {h['avisos']} avisos, {txt(h['falsas_alarmas_pct'])} no heló (falsa alarma); "
              f"'Helada probable' acierta: {txt(h['helada_probable_acierta_pct'])}")
        print(f"  FUEGO   horas peligrosas reales (Fosberg >= {FUEGO_REAL:.0f}): {f['horas_peligrosas_reales']} -> "
              f"la app marcó 'Alto' o más en {txt(f['detectadas_pct'])}")
        print(f"          de sus {f['marcadas']} horas marcadas, {txt(f['falsas_alarmas_pct'])} no era peligrosa; "
              f"error medio del índice: {f['error_medio_indice']}\n")
    sal = AQUI / 'salidas' / ('validacion_rapida.json' if a.rapido else 'validacion.json')
    sal.parent.mkdir(exist_ok=True)
    sal.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Resultados guardados en {sal.relative_to(RAIZ)}')


if __name__ == '__main__':
    main()
