"""
Datos extra del pronóstico general (GFS vía Open-Meteo) para UN punto: nubes, lluvia, radiación UV, viento, temperatura
y la hora de amanecer y atardecer, para 7 días. Alimenta el plan del turista (¿se verá el nevado?, lluvia, hora de regreso).
El modelo de IA de 3 km de WARAY NO predice nubes ni lluvia: estos datos son del pronóstico general y así se dice en la app.
"""
import time
from datetime import datetime

import requests

API = 'https://api.open-meteo.com/v1/forecast'
_CACHE = {}


def pronostico(lat, lon, dias=7):
    """{'hora': [datetime local], 'T', 'nubes', 'lluvia', 'uv', 'viento': listas, 'sale': {fecha: datetime}, 'pone': {...}, 'alt': m}.
    Lanza RuntimeError si no hay red."""
    k = (round(lat, 2), round(lon, 2))
    if k in _CACHE and time.time() - _CACHE[k][0] < 3600:
        return _CACHE[k][1]
    try:
        r = requests.get(API, params={
            'latitude': k[0], 'longitude': k[1], 'timezone': 'America/Lima', 'forecast_days': dias, 'wind_speed_unit': 'kmh',
            'hourly': 'temperature_2m,cloud_cover,precipitation,uv_index,wind_speed_10m', 'daily': 'sunrise,sunset'}, timeout=20)
        r.raise_for_status()
        js = r.json()
        h, d = js['hourly'], js['daily']
        num = lambda v: [None if x is None else float(x) for x in v]
        out = {'hora': [datetime.fromisoformat(s) for s in h['time']], 'T': num(h['temperature_2m']), 'nubes': num(h['cloud_cover']),
               'lluvia': num(h['precipitation']), 'uv': num(h.get('uv_index') or [None] * len(h['time'])),
               'viento': num(h['wind_speed_10m']),
               'sale': {datetime.fromisoformat(s).date(): datetime.fromisoformat(s) for s in d['sunrise']},
               'pone': {datetime.fromisoformat(s).date(): datetime.fromisoformat(s) for s in d['sunset']},
               'alt': float(js.get('elevation', 0) or 0)}
    except Exception as e:
        raise RuntimeError('sin pronóstico general') from e
    _CACHE[k] = (time.time(), out)
    return out
