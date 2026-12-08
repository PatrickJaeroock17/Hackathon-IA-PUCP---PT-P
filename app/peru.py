"""
Lugares de todo el Perú para WARAY.

El modelo de 3 km solo cubre la Cordillera Blanca (Áncash). Para el resto del país WARAY usa el pronóstico
general del GFS (~25 km, sin refinar con IA) y lo dice en pantalla. La lista de abajo es solo una guía de
lugares para elegir: la persona también puede usar su ubicación (GPS) en cualquier parte del Perú.
"""
import csv
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np

# Rectángulo aproximado del Perú (para validar el GPS)
PERU_BBOX = (-18.4, -81.4, -0.0, -68.6)       # lat_min, lon_min, lat_max, lon_max

# región -> [(lugar, lat, lon)]
LUGARES = {
    'Amazonas': [('Chachapoyas', -6.231, -77.869)],
    'Áncash': [('Chimbote', -9.085, -78.578), ('Huaylas', -8.874, -77.896)],
    'Apurímac': [('Abancay', -13.636, -72.881), ('Andahuaylas', -13.656, -73.387)],
    'Arequipa': [('Arequipa', -16.409, -71.537), ('Chivay (Colca)', -15.640, -71.601), ('Cotahuasi', -15.214, -72.887)],
    'Ayacucho': [('Ayacucho', -13.158, -74.224), ('Puquio', -14.696, -74.130)],
    'Cajamarca': [('Cajamarca', -7.164, -78.500), ('Jaén', -5.709, -78.808), ('Celendín', -6.869, -78.147)],
    'Cusco': [('Cusco', -13.532, -71.967), ('Pisac', -13.421, -71.847), ('Urubamba', -13.305, -72.116),
              ('Ollantaytambo', -13.258, -72.264), ('Machu Picchu', -13.163, -72.545), ('Espinar', -14.793, -71.411)],
    'Huancavelica': [('Huancavelica', -12.787, -74.976)],
    'Huánuco': [('Huánuco', -9.930, -76.242), ('Tingo María', -9.296, -76.007)],
    'Ica': [('Ica', -14.068, -75.729), ('Nasca', -14.835, -74.939), ('Pisco', -13.710, -76.203)],
    'Junín': [('Huancayo', -12.065, -75.205), ('Jauja', -11.775, -75.497), ('Tarma', -11.419, -75.690), ('Satipo', -11.254, -74.637)],
    'La Libertad': [('Trujillo', -8.112, -79.029), ('Huamachuco', -7.820, -78.049)],
    'Lambayeque': [('Chiclayo', -6.771, -79.837), ('Ferreñafe', -6.640, -79.790)],
    'Lima': [('Lima', -12.046, -77.043), ('Huaral', -11.495, -77.208), ('Cañete', -13.077, -76.386),
             ('Yauyos', -12.490, -75.917), ('Canta', -11.469, -76.624)],
    'Loreto': [('Iquitos', -3.749, -73.254), ('Yurimaguas', -5.894, -76.091)],
    'Madre de Dios': [('Puerto Maldonado', -12.593, -69.189)],
    'Moquegua': [('Moquegua', -17.195, -70.935), ('Ilo', -17.639, -71.337)],
    'Pasco': [('Cerro de Pasco', -10.686, -76.262), ('Oxapampa', -10.573, -75.396)],
    'Piura': [('Piura', -5.195, -80.633), ('Sullana', -4.904, -80.686), ('Huancabamba', -5.240, -79.450)],
    'Puno': [('Puno', -15.840, -70.021), ('Juliaca', -15.500, -70.133), ('Ilave', -16.084, -69.640),
             ('Azángaro', -14.909, -70.194), ('Macusani', -14.067, -70.431)],
    'San Martín': [('Tarapoto', -6.489, -76.360), ('Moyobamba', -6.034, -76.972)],
    'Tacna': [('Tacna', -18.014, -70.253), ('Tarata', -17.476, -70.030)],
    'Tumbes': [('Tumbes', -3.567, -80.451)],
    'Ucayali': [('Pucallpa', -8.379, -74.553)],
}


def lista(pueblos):
    """Lista plana para la app: primero la Cordillera Blanca (con modelo de 3 km), luego el resto del país por región."""
    out = [{'nombre': n, 'lat': a, 'lon': b, 'region': 'Áncash · Cordillera Blanca', 'modelo': True} for n, (a, b) in pueblos.items()]
    for reg, ls in LUGARES.items():
        out += [{'nombre': n, 'lat': a, 'lon': b, 'region': reg, 'modelo': False} for n, a, b in ls]
    return out


def en_peru(lat, lon):
    a, o, A, O = PERU_BBOX
    return a <= lat <= A and o <= lon <= O


def mas_cercano(lat, lon):
    todos = [(n, a, b) for ls in LUGARES.values() for n, a, b in ls]
    d = [(lat - a) ** 2 + ((lon - b) * np.cos(np.radians(lat))) ** 2 for _, a, b in todos]
    k = int(np.argmin(d))
    return todos[k][0], float(np.sqrt(d[k]) * 111)


# ----------------------------------------------------------------------------------------------- distritos (INEI)
# 1 874 distritos con su capital: datos/distritos.csv (ubigeo INEI; ver datos/FUENTES.md)
def _norm(x):
    return ''.join(c for c in unicodedata.normalize('NFD', x) if unicodedata.category(c) != 'Mn').lower().strip()


def _leer_distritos():
    with open(Path(__file__).resolve().parent / 'datos' / 'distritos.csv', encoding='utf-8') as f:
        filas = list(csv.DictReader(f))
    rep = Counter(_norm(r['distrito']) for r in filas)
    out = []
    for r in filas:
        nom = r['distrito'] if rep[_norm(r['distrito'])] == 1 else f"{r['distrito']} ({r['provincia']})"
        out.append({'nombre': nom, 'lat': float(r['lat']), 'lon': float(r['lon']), 'altitud': int(r['altitud']),
                    'region': f"Distrito · {r['provincia']}, {r['departamento']}", 'dep': r['departamento'], 'prov': r['provincia'], '_k': _norm(f"{r['distrito']} {r['provincia']} {r['departamento']}")})
    return out


DISTRITOS = _leer_distritos()


def distrito_cercano(lat, lon):
    """El distrito (capital INEI) más cercano a un punto: sirve para saber departamento y provincia en todo el Perú."""
    k = np.hypot(lat - np.array([d['lat'] for d in DISTRITOS]), (lon - np.array([d['lon'] for d in DISTRITOS])) * np.cos(np.radians(lat)))
    return DISTRITOS[int(np.argmin(k))]


_COSTA = {'Tumbes', 'Piura', 'Lambayeque', 'La Libertad', 'Áncash', 'Lima', 'Callao', 'Ica', 'Arequipa', 'Moquegua', 'Tacna'}
_SELVA = {'Loreto', 'Ucayali', 'Madre de Dios', 'San Martín', 'Amazonas'}


def zonas(lat, lon, alt):
    """
    Zona agroecológica de la parcela: costa, valle (interandino), selva o sierra. Devuelve (principal, conjunto de zonas que aplican).
    Regla simple: altitud + departamento del distrito más cercano (el DEM del pronóstico da la altitud).
    La parte baja de la costa y la de la selva se parecen en altura, por eso se necesita el departamento.
    """
    dep = distrito_cercano(lat, lon)['dep']
    if alt >= 2000:
        return 'sierra', {'sierra'} | ({'valle'} if alt < 2600 else set())
    if dep in _COSTA:
        return ('costa', {'costa'}) if alt < 1000 else ('valle', {'valle'} | ({'costa'} if alt < 1300 else set()))
    if dep in _SELVA or alt < 1500:
        return 'selva', {'selva'} | ({'valle'} if alt >= 1500 else set())
    return 'valle', {'valle', 'selva'}                    # 1 500–2 000 m en Cajamarca, Huánuco, Junín, Cusco…: selva alta y valles


def buscar(q, pueblos, n=40):
    """Busca por nombre de lugar, distrito, provincia o región (sin tildes). Primero la lista guía, luego los distritos."""
    k = _norm(q)
    if len(k) < 2:
        return []
    guia = [{**l, '_k': _norm(l['nombre'] + ' ' + l['region'])} for l in lista(pueblos)]
    nombres = {(_norm(g['nombre']), round(g['lat'], 1), round(g['lon'], 1)) for g in guia}
    res = [g for g in guia if k in g['_k']]
    ya = {_norm(g['nombre']) for g in res}
    for d in DISTRITOS:
        if k in d['_k'] and _norm(d['nombre']) not in ya:
            res.append({**d, 'modelo': False})
    # los que empiezan con lo escrito van primero
    res.sort(key=lambda x: not _norm(x['nombre']).startswith(k))
    return [{a: b for a, b in x.items() if not a.startswith('_')} for x in res[:n]]
