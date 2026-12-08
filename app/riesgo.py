"""
Lógica de decisión del producto: convierte los mapas del modelo (RH, T, U, V a 3 km, por hora)
en dos respuestas para el agricultor y el municipio:

  1. FUEGO  · ¿en qué horas una quema puede salirse de control?  (índice de Fosberg)
  2. HELADA · ¿va a helar esta noche y a qué hora hará más frío?  (mínima nocturna)

Umbrales calibrados contra el WRF en la validación (16-30 jun 2024, datos oficiales; se recalculan con app/validacion.py):
  - Helada: la mínima nocturna predicha tiene un error medio de 0.7 °C. "Posible helada" (< 1.5 °C)
    detecta el 98 % de las noches con helada real; "Helada probable" (< 0 °C) acierta el 88 % de las veces.
    "Frío intenso" (< 3 °C): en noches despejadas las hojas se enfrían por debajo del aire, riesgo para cultivos sensibles.
  - Fuego: el modelo suaviza un poco los picos del índice, por eso las clases se cortan en 8 / 16 / 24 / 40
    (equivalen a ~10 / 20 / 30 / 50 en el WRF; "alto" detecta 3 de cada 4 horas realmente peligrosas;
    "extremo" corresponde al umbral de 50 con el que se suele considerar peligroso el índice de Fosberg).
"""
import numpy as np
import pandas as pd

LIMA = pd.Timedelta(hours=-5)

# Pueblos del dominio (lat, lon). La celda de 3 km promedia la ladera: en valles estrechos
# la altitud de la celda puede ser mayor que la del pueblo.
PUEBLOS = {
    'Huaraz': (-9.527, -77.528), 'Independencia': (-9.515, -77.535), 'Carhuaz': (-9.282, -77.646),
    'Marcará': (-9.322, -77.598), 'Jangas': (-9.400, -77.580), 'Yungay': (-9.139, -77.745),
    'Mancos': (-9.190, -77.716), 'Caraz': (-9.048, -77.810), 'Pueblo Libre': (-9.104, -77.786),
    'Recuay': (-9.722, -77.456), 'Ticapampa': (-9.761, -77.441), 'Catac': (-9.803, -77.430),
    'Aija': (-9.783, -77.610), 'Chavín de Huántar': (-9.587, -77.177), 'Huari': (-9.347, -77.171),
    'Pomabamba': (-8.820, -77.460), 'Piscobamba': (-8.862, -77.358), 'Chiquián': (-10.152, -77.157),
    'Pariacoto': (-9.557, -77.887),
}

FUEGO_CLASES = [  # (límite inferior del índice predicho, nombre, color)
    (0, 'Bajo', '#2e7d32'), (8, 'Moderado', '#f9a825'), (16, 'Alto', '#ef6c00'), (24, 'Muy alto', '#c62828'),
    (40, 'Extremo', '#6a1b9a')]
HELADA_PROBABLE, HELADA_POSIBLE, FRIO_CULTIVOS = 0.0, 1.5, 3.0   # °C, sobre la mínima nocturna predicha


def corregir_arranque(Y, times, *otros):
    """El WRF de entrenamiento se reinicia cada día a las 00 UTC (7 p. m. en Lima): esa hora trae valores de arranque
    no físicos (p. ej. una caída brusca de temperatura en los valles) que el modelo aprendió a reproducir.
    Para el producto (no para Kaggle) la reemplazamos por el promedio de la hora anterior y la siguiente."""
    ts = pd.to_datetime(np.asarray(times).astype(str), format='%Y%m%d%H')
    pos = {k: i for i, k in enumerate(ts)}
    arrs = [np.array(Y, copy=True)] + [np.array(o, copy=True) for o in otros]
    for i, k in enumerate(ts):
        if k.hour != 0:
            continue
        a, b = pos.get(k - pd.Timedelta(hours=1)), pos.get(k + pd.Timedelta(hours=1))
        for arr in arrs:
            ax = arr if arr.shape[0] == len(ts) else None
            if ax is not None:
                if a is not None and b is not None:
                    ax[i] = (ax[a] + ax[b]) / 2
                elif a is not None or b is not None:
                    ax[i] = ax[a if a is not None else b]
            else:                                    # miembros: (n_miembros, H, ...)
                if a is not None and b is not None:
                    arr[:, i] = (arr[:, a] + arr[:, b]) / 2
                elif a is not None or b is not None:
                    arr[:, i] = arr[:, a if a is not None else b]
    return arrs if otros else arrs[0]


def ffwi(T_K, RH, U, V):
    """Índice meteorológico de incendios de Fosberg (1978), 0-100. T en K, RH en %, U y V en m/s."""
    T = (np.asarray(T_K) - 273.15) * 9 / 5 + 32
    h = np.clip(RH, 0, 100)
    w = np.hypot(U, V) * 2.23694                                   # m/s -> mph
    m = np.where(h < 10, 0.03229 + 0.281073 * h - 0.000578 * h * T,
                 np.where(h <= 50, 2.22749 + 0.160107 * h - 0.01478 * T,
                          21.0606 + 0.005565 * h ** 2 - 0.00035 * h * T - 0.483199 * h))
    r = np.clip(m, 0, 30) / 30
    eta = 1 - 2 * r + 1.5 * r ** 2 - 0.5 * r ** 3
    return np.clip(eta * np.sqrt(1 + w ** 2) / 0.3002, 0, 100)


def clase_fuego(f):
    """Índice -> (nombre, color)."""
    out = FUEGO_CLASES[0]
    for c in FUEGO_CLASES:
        if f >= c[0]:
            out = c
    return out[1], out[2]


def nivel_fuego(F):
    """Arreglo de índices -> arreglo de niveles 0..3."""
    return np.digitize(F, [c[0] for c in FUEGO_CLASES[1:]])


def hora_local(times):
    return pd.to_datetime(np.asarray(times).astype(str), format='%Y%m%d%H') + LIMA


def celda(static, lat, lon):
    return int(np.abs(static['wrf_lats'] - lat).argmin()), int(np.abs(static['wrf_lons'] - lon).argmin())


def serie_punto(Y, times, i, j, members=None):
    """Tabla horaria en una celda: hora local, T °C, HR %, viento km/h, índice de fuego y nivel."""
    y = Y[:, i, j]
    df = pd.DataFrame({'hora': hora_local(times), 'T': y[:, 1] - 273.15, 'HR': np.clip(y[:, 0], 0, 100),
                       'viento': np.hypot(y[:, 2], y[:, 3]) * 3.6})
    df['fuego'] = ffwi(y[:, 1], y[:, 0], y[:, 2], y[:, 3])
    df['nivel'] = nivel_fuego(df['fuego'].values)
    df['vpd'] = vpd(df['T'].values, df['HR'].values)
    df['sens'] = sensacion(df['T'].values, df['viento'].values)
    if members is not None:
        df['T_sd'] = (members[:, :, i, j, 1]).std(0)
    return df


def _tramos(horas, hueco=1):
    """Lista de horas (int) -> tramos [(ini, fin_exclusivo)], uniendo huecos de hasta `hueco` horas."""
    out = []
    for h in sorted(horas):
        if out and h <= out[-1][1] + hueco:
            out[-1][1] = h + 1
        else:
            out.append([h, h + 1])
    return [tuple(t) for t in out]


def fmt_h(h):
    h = h % 24
    suf = 'a. m.' if h < 12 else 'p. m.'
    return f'{(h % 12) or 12} {suf}'


def fmt_tramo(t):
    return f'{fmt_h(t[0])} a {fmt_h(t[1])}'


def _punto(s):
    return s if s.endswith('.') else s + '.'


def resumen_fuego(df):
    """Por día (hora local, 6 a. m.-6 p. m.): tramos de menor riesgo y tramos a evitar."""
    out = []
    dia = df[(df['hora'].dt.hour >= 6) & (df['hora'].dt.hour < 18)]
    for fecha, g in dia.groupby(dia['hora'].dt.date):
        if len(g) < 6:
            continue
        h = g['hora'].dt.hour.values
        bajo = sorted(_tramos(h[g['nivel'].values == 0], hueco=0), key=lambda x: x[0] - x[1])[:1]   # el tramo más largo
        evitar = _tramos(h[g['nivel'].values >= 2], hueco=1)
        peor = g.loc[g['fuego'].idxmax()]
        out.append({'fecha': fecha, 'menor_riesgo': bajo, 'evitar': evitar, 'max_indice': float(peor['fuego']),
                    'max_nivel': clase_fuego(peor['fuego'])[0], 'hora_peor': int(peor['hora'].hour),
                    'HR_min': float(g['HR'].min()), 'viento_max': float(g['viento'].max())})
    return out


def resumen_helada(df):
    """Por noche (6 p. m.-8 a. m. local): mínima, hora, incertidumbre y nivel."""
    out = []
    noche = df[(df['hora'].dt.hour >= 18) | (df['hora'].dt.hour <= 8)].copy()
    noche['noche'] = (noche['hora'] - pd.Timedelta(hours=12)).dt.date      # la noche lleva la fecha de la tarde
    for fecha, g in noche.groupby('noche'):
        if len(g) < 8:
            continue
        k = g['T'].idxmin(); tmin = float(g.loc[k, 'T'])
        nivel = ('Helada probable' if tmin < HELADA_PROBABLE else 'Posible helada' if tmin < HELADA_POSIBLE
                 else 'Frío intenso' if tmin < FRIO_CULTIVOS else 'Sin helada')
        out.append({'noche': fecha, 'tmin': tmin, 'hora_min': int(g.loc[k, 'hora'].hour), 'nivel': nivel,
                    'sd': float(g.loc[k, 'T_sd']) if 'T_sd' in g else None, 'completa': len(g) >= 14})
    return out


def minima_nocturna(Y, times):
    """Mapa de mínima nocturna (°C) por noche: {fecha: (70, 35)}."""
    t = hora_local(times)
    m = (t.hour >= 18) | (t.hour <= 8)
    noche = (t - pd.Timedelta(hours=12)).date
    out = {}
    for f in sorted(set(np.array(noche)[m])):
        ix = np.where(m & (np.array(noche) == f))[0]
        if len(ix) >= 8:
            out[f] = Y[ix, :, :, 1].min(0) - 273.15
    return out


DIAS = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']


def fmt_fecha(f):
    return f'{DIAS[f.weekday()]} {f.day:02d}/{f.month:02d}'


def mensaje_whatsapp(pueblo, hel, fue):
    """Texto corto para compartir por WhatsApp con la comunidad."""
    L = [f'*{pueblo}* · *WARAY*, pronóstico a 3 km (GFS + IA)']
    for h in hel[:2]:
        sd = f' ±{h["sd"]:.1f}' if h.get('sd') else ''
        if h['nivel'] == 'Sin helada':
            L.append(f'Noche del {fmt_fecha(h["noche"])}: sin helada (mínima {h["tmin"]:.1f}{sd} °C).')
        else:
            L.append(f'Noche del {fmt_fecha(h["noche"])}: *{h["nivel"].lower()}*, mínima {h["tmin"]:.1f}{sd} °C '
                     f'cerca de las {fmt_h(h["hora_min"])} → riega en la tarde, cubre almácigos y abriga a los animales.')
    for d in fue[:2]:
        txt = f'{fmt_fecha(d["fecha"])}: '
        if d['evitar']:
            txt += 'NO quemes de ' + ', '.join(fmt_tramo(t) for t in d['evitar']) + f' (riesgo {d["max_nivel"].lower()}).'
        else:
            txt += f'riesgo máximo {d["max_nivel"].lower()}.'
        if d['menor_riesgo']:
            txt += ' Menor riesgo: ' + _punto(fmt_tramo(d['menor_riesgo'][0]))
        L.append(txt)
    L.append('Si vas a quemar: avisa a tus vecinos, haz cortafuego, ten agua a la mano y nunca dejes el fuego solo.')
    return '\n'.join(L)


# ============================================================================ más alertas (todas salen del modelo)
# Rutas turísticas (lat, lon). La celda de 3 km promedia el terreno alrededor del punto.
RUTAS = {
    'Laguna 69': (-9.011, -77.611), 'Lagunas de Llanganuco': (-9.072, -77.643), 'Laguna Parón': (-8.999, -77.684),
    'Laguna Churup': (-9.483, -77.425), 'Glaciar Pastoruri': (-9.917, -77.185), 'Chavín de Huántar': (-9.593, -77.177),
}
FUMIGA_VIENTO_OK, FUMIGA_VIENTO_NO, FUMIGA_TMAX, FUMIGA_HRMIN = 10, 15, 25, 40      # km/h, km/h, °C, %
VPD_MODERADO, VPD_ALTO = 0.8, 1.6                                                    # kPa
RUTA_VIENTO_OK, RUTA_VIENTO_NO, RUTA_SENS_OK, RUTA_SENS_NO = 25, 40, -5, -10        # km/h, km/h, °C, °C


def vpd(T_C, RH):
    """Déficit de presión de vapor (kPa): cuánto 'chupa' agua el aire a las plantas."""
    es = 0.6108 * np.exp(17.27 * T_C / (T_C + 237.3))
    return es * (1 - np.clip(RH, 0, 100) / 100)


def sensacion(T_C, v_kmh):
    """Sensación térmica por viento (fórmula de Environment Canada; solo con frío y viento)."""
    T_C, v = np.asarray(T_C, float), np.asarray(v_kmh, float)
    wc = 13.12 + 0.6215 * T_C - 11.37 * np.power(np.maximum(v, 0.1), 0.16) + 0.3965 * T_C * np.power(np.maximum(v, 0.1), 0.16)
    return np.where((T_C <= 10) & (v > 4.8), np.minimum(wc, T_C), T_C)


def _dias(df, h0=6, h1=18, minimo=6):
    d = df[(df['hora'].dt.hour >= h0) & (df['hora'].dt.hour < h1)]
    for fecha, g in d.groupby(d['hora'].dt.date):
        if len(g) >= minimo:
            yield fecha, g


def _mas_largo(horas):
    t = _tramos(horas, hueco=0)
    return sorted(t, key=lambda x: x[0] - x[1])[0] if t else None


def resumen_fumigacion(df):
    """Por día: la ventana más larga para fumigar (poco viento, sin calor, aire no tan seco) y las horas a evitar."""
    out = []
    for fecha, g in _dias(df):
        h = g['hora'].dt.hour.values
        ok = (g['viento'] <= FUMIGA_VIENTO_OK) & (g['T'] <= FUMIGA_TMAX) & (g['HR'] >= FUMIGA_HRMIN)
        mejor = _mas_largo(h[ok.values])
        evitar = _tramos(h[(g['viento'] > FUMIGA_VIENTO_NO).values], hueco=1)
        nivel = 'ok' if mejor and mejor[1] - mejor[0] >= 2 else ('regular' if (g['viento'] <= FUMIGA_VIENTO_NO).any() else 'no')
        out.append({'fecha': fecha, 'mejor': mejor, 'evitar': evitar, 'nivel': nivel, 'viento_max': float(g['viento'].max())})
    return out


def resumen_riego(df):
    """Por día: qué tan seco está el aire (déficit de presión de vapor) y a qué hora es peor."""
    out = []
    for fecha, g in _dias(df):
        k = g['vpd'].idxmax(); v = float(g.loc[k, 'vpd'])
        nivel = 'alto' if v >= VPD_ALTO else ('moderado' if v >= VPD_MODERADO else 'bajo')
        out.append({'fecha': fecha, 'vpd_max': v, 'hora_max': int(g.loc[k, 'hora'].hour), 'nivel': nivel,
                    'HR_min': float(g['HR'].min()), 'T_max': float(g['T'].max())})
    return out


def resumen_ruta(df):
    """Por día (6 a. m.-4 p. m.): viento y sensación térmica en la ruta; veredicto y mejor horario para caminar."""
    out = []
    for fecha, g in _dias(df, 6, 16, 5):
        vmax, smin = float(g['viento'].max()), float(g['sens'].min())
        if vmax <= RUTA_VIENTO_OK and smin >= RUTA_SENS_OK:
            nivel = 'buena'
        elif vmax <= RUTA_VIENTO_NO and smin >= RUTA_SENS_NO:
            nivel = 'precaucion'
        else:
            nivel = 'no'
        h = g['hora'].dt.hour.values
        mejor = _mas_largo(h[(g['viento'] <= 20).values])
        out.append({'fecha': fecha, 'nivel': nivel, 'viento_max': vmax, 'sens_min': smin, 'mejor': mejor,
                    'T_max': float(g['T'].max())})
    return out


def resumen_noche_frio(df):
    """Por noche: mínima y sensación térmica mínima (para campamento y animales)."""
    out = []
    noche = df[(df['hora'].dt.hour >= 18) | (df['hora'].dt.hour <= 8)].copy()
    noche['noche'] = (noche['hora'] - pd.Timedelta(hours=12)).dt.date
    for fecha, g in noche.groupby('noche'):
        if len(g) >= 8:
            out.append({'noche': fecha, 'tmin': float(g['T'].min()), 'sens_min': float(g['sens'].min()),
                        'viento_max': float(g['viento'].max())})
    return out


def horas_proximas(df, n=8, paso=3):
    """Resumen cada `paso` horas para la tira de 'próximas horas'."""
    filas = df.iloc[::paso].head(n)
    return [{'hora': r['hora'], 'T': float(r['T']), 'nivel': int(r['nivel']), 'viento': float(r['viento']),
             'helada': bool(r['T'] < HELADA_POSIBLE)} for _, r in filas.iterrows()]
