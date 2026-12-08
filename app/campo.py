"""
Herramientas del municipio: historial diario por distrito y reportes de campo anónimos ("sí heló" / "no heló") de los agricultores.
Todo se guarda en una base SQLite local (app/datos/campo.db). Los reportes NO guardan nombre ni teléfono: solo el distrito más cercano.
"""
import os
import sqlite3
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np

import peru

DB = Path(os.environ.get('WARAY_CAMPO_DB', Path(__file__).resolve().parent / 'datos' / 'campo.db'))
HELADA_SI = ('Helada probable', 'Posible helada')


def _con():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript('''
      CREATE TABLE IF NOT EXISTS historial (noche TEXT NOT NULL, distrito TEXT NOT NULL, tmin REAL, helada TEXT, fuego TEXT,
                                            PRIMARY KEY (noche, distrito));
      CREATE TABLE IF NOT EXISTS reportes (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, distrito TEXT NOT NULL,
                                           helo INTEGER NOT NULL, cliente TEXT NOT NULL, creado REAL NOT NULL, UNIQUE (fecha, cliente));
    ''')
    return c


# ---------------------------------------------------------------------------------------------- distritos dentro del mapa de 3 km
_DENTRO = None


def distritos_en(P):
    global _DENTRO
    if _DENTRO is None:
        _DENTRO = [d for d in peru.DISTRITOS if P.dentro(d['lat'], d['lon'])]
    return _DENTRO


def mas_cercano(lat, lon):
    la = np.array([d['lat'] for d in peru.DISTRITOS]); lo = np.array([d['lon'] for d in peru.DISTRITOS])
    k = int(np.argmin((la - lat) ** 2 + ((lo - lon) * np.cos(np.radians(lat))) ** 2))
    return peru.DISTRITOS[k]['nombre']


# ---------------------------------------------------------------------------------------------- historial
def guardar_historial(filas):
    """filas: [{'nombre', 'noche': 'YYYY-MM-DD', 'tmin', 'helada_es', 'fuego_es'}]; una fila por distrito y noche (se actualiza)."""
    with _con() as c:
        c.executemany('INSERT OR REPLACE INTO historial (noche, distrito, tmin, helada, fuego) VALUES (?,?,?,?,?)',
                      [(f['noche'], f['nombre'], f['tmin'], f['helada_es'], f['fuego_es']) for f in filas if f.get('noche')])


def historial(dias=30):
    desde = (date.today() - timedelta(days=dias)).isoformat()
    with _con() as c:
        filas = c.execute('SELECT * FROM historial WHERE noche >= ?', (desde,)).fetchall()
    por = {}
    for r in filas:
        d = por.setdefault(r['distrito'], {'distrito': r['distrito'], 'dias': 0, 'helada': 0, 'fuego': 0, 'tmin_min': None})
        d['dias'] += 1
        d['helada'] += r['helada'] in HELADA_SI
        d['fuego'] += r['fuego'] in ('Alto', 'Muy alto', 'Extremo')
        if r['tmin'] is not None:
            d['tmin_min'] = r['tmin'] if d['tmin_min'] is None else min(d['tmin_min'], r['tmin'])
    nd = len({r['noche'] for r in filas})
    return {'dias': nd, 'filas': sorted(por.values(), key=lambda d: (-d['helada'], -d['fuego'], d['distrito']))}


# ---------------------------------------------------------------------------------------------- reportes de campo
def reportar(lat, lon, helo, cliente):
    """Un reporte por persona (cliente anónimo) y día. Devuelve (ok, distrito)."""
    cliente = str(cliente or '')[:40]
    if len(cliente) < 8:
        return False, ''
    dist = mas_cercano(lat, lon)
    hoy = date.today().isoformat()
    with _con() as c:
        try:
            c.execute('INSERT INTO reportes (fecha, distrito, helo, cliente, creado) VALUES (?,?,?,?,?)', (hoy, dist, 1 if helo else 0, cliente, time.time()))
        except sqlite3.IntegrityError:
            return False, dist
    return True, dist


def resumen_reportes(dias=3):
    """Por distrito y día: cuántos dijeron que heló y cuántos que no, y si el pronóstico de esa noche coincidió."""
    desde = (date.today() - timedelta(days=dias - 1)).isoformat()
    with _con() as c:
        rep = c.execute('SELECT fecha, distrito, SUM(helo) AS si, COUNT(*) - SUM(helo) AS no FROM reportes WHERE fecha >= ? GROUP BY fecha, distrito', (desde,)).fetchall()
        hist = {(r['noche'], r['distrito']): r for r in c.execute('SELECT * FROM historial WHERE noche >= ?', ((date.today() - timedelta(days=dias)).isoformat(),))}
    filas, n, coincide = [], 0, 0
    for r in rep:
        noche = (date.fromisoformat(r['fecha']) - timedelta(days=1)).isoformat()      # el reporte de la mañana de D es sobre la noche D-1
        h = hist.get((noche, r['distrito']))
        pron = None if h is None else (h['helada'] in HELADA_SI)
        real = r['si'] > r['no'] if r['si'] != r['no'] else None
        ok = None if pron is None or real is None else (pron == real)
        n += r['si'] + r['no']
        coincide += (r['si'] + r['no']) if ok else 0
        filas.append({'fecha': r['fecha'], 'distrito': r['distrito'], 'si': r['si'], 'no': r['no'],
                      'pron': None if h is None else h['helada'], 'tmin': None if h is None else h['tmin'], 'coincide': ok})
    filas.sort(key=lambda f: (f['fecha'], f['si'] + f['no']), reverse=True)
    return {'total': int(n), 'coincide': int(coincide), 'filas': filas}
