"""
Pronóstico general (GFS, ~25 km) para UN punto del Perú, para los lugares fuera de la Cordillera Blanca,
donde el modelo de 3 km de WARAY no llega. Usa Open-Meteo (gratis, sin clave), igual que gfs_forecast.py,
pero pide solo un punto, así que es rápido (1 llamada). Se guarda 1 hora para no repetir descargas.
"""
import time

import numpy as np
import requests

import riesgo as R

API = 'https://api.open-meteo.com/v1/forecast'
_CACHE = {}          # (lat, lon redondeados) -> (hora de descarga, tabla, altitud)


def serie_general(lat, lon, horas=48, pasadas=2):
    """Devuelve (tabla horaria como R.serie_punto, altitud en m). Lanza RuntimeError si no hay red."""
    k = (round(lat, 2), round(lon, 2))
    if k in _CACHE and time.time() - _CACHE[k][0] < 3600:
        return _CACHE[k][1], _CACHE[k][2]
    try:
        r = requests.get(API, params={
            'latitude': k[0], 'longitude': k[1], 'models': 'gfs_global', 'timezone': 'GMT', 'wind_speed_unit': 'ms',
            'hourly': 'temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m',
            'past_hours': pasadas, 'forecast_hours': horas}, timeout=20)
        r.raise_for_status()
        js = r.json()
        h = js['hourly']
        ws = np.array(h['wind_speed_10m'], float)
        wd = np.deg2rad(np.array(h['wind_direction_10m'], float))
        y = np.stack([np.array(h['relative_humidity_2m'], float), np.array(h['temperature_2m'], float) + 273.15,
                      -ws * np.sin(wd), -ws * np.cos(wd)], axis=1)
        ok = ~np.isnan(y).any(axis=1)
        tt = np.array([s.replace('-', '').replace('T', '')[:10] for s in h['time']])[ok]
        y = y[ok]
        alt = float(js.get('elevation', 0) or 0)
    except Exception as e:
        raise RuntimeError('sin pronóstico general') from e
    import pandas as pd
    df = pd.DataFrame({'hora': R.hora_local(tt), 'T': y[:, 1] - 273.15, 'HR': np.clip(y[:, 0], 0, 100),
                       'viento': np.hypot(y[:, 2], y[:, 3]) * 3.6})
    df['fuego'] = R.ffwi(y[:, 1], y[:, 0], y[:, 2], y[:, 3])
    df['nivel'] = R.nivel_fuego(df['fuego'].values)
    df['vpd'] = R.vpd(df['T'].values, df['HR'].values)
    df['sens'] = R.sensacion(df['T'].values, df['viento'].values)
    _CACHE[k] = (time.time(), df, alt)
    return df, alt
