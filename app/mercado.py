"""
Venta directa de WARAY: el agricultor publica su cosecha (por tonelada, venta al por mayor) y el comprador lo contacta
directo por WhatsApp. Sin intermediarios y sin contraseñas: el agricultor solo deja su nombre y su WhatsApp, y recibe
una "llave" que se guarda en su celular para poder quitar su oferta.

Guarda las ofertas en SQLite (app/datos/mercado.db, no se sube a GitHub). En un hosting gratuito con disco temporal
las ofertas se borran al reiniciar: para producción, usar una base de datos administrada (p. ej. PostgreSQL).
"""
import base64
import io
import re
import secrets
import sqlite3
import time
import unicodedata
from pathlib import Path

import economia as E

RUTA = Path(__file__).resolve().parent / 'datos' / 'mercado.db'
FOTOS = Path(__file__).resolve().parent / 'datos' / 'fotos'      # una foto por oferta (JPEG reducido, sin datos del celular)
FOTO_MAX_PX, FOTO_MAX_BYTES = 1024, 3_000_000
OTRO = 'otro'                                                    # cultivo escrito a mano por el agricultor
MIN_T, MAX_T = 1.0, 500.0
DIAS_VIGENCIA = 45

EJEMPLOS = [   # se marcan como "Ejemplo" en la app y no tienen teléfono: solo muestran cómo se ve una oferta
    {'cultivo': 'papa', 'toneladas': 8, 'precio_kg': 0.85, 'lugar': 'Marcará', 'lat': -9.323, 'lon': -77.593, 'nombre': 'Ejemplo',
     'nota': 'Papa Yungay, seleccionada, en sacos de 50 kg'},
    {'cultivo': 'olluco', 'toneladas': 3, 'precio_kg': 2.20, 'lugar': 'Yungay', 'lat': -9.139, 'lon': -77.744, 'nombre': 'Ejemplo',
     'nota': 'Olluco limpio, cosecha de esta semana'},
    {'cultivo': 'quinua', 'toneladas': 2, 'precio_kg': 5.40, 'lugar': 'Recuay', 'lat': -9.721, 'lon': -77.456, 'nombre': 'Ejemplo',
     'nota': 'Quinua blanca, venteada y seca'},
]


def _con():
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(RUTA)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS ofertas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, cultivo TEXT NOT NULL, toneladas REAL NOT NULL, precio_kg REAL NOT NULL,
        lugar TEXT, lat REAL, lon REAL, nombre TEXT, whatsapp TEXT, nota TEXT, creado REAL NOT NULL,
        llave TEXT NOT NULL, ejemplo INTEGER DEFAULT 0)""")
    cols = {r['name'] for r in c.execute('PRAGMA table_info(ofertas)')}
    for col, tipo in (('otro', 'TEXT'), ('foto', 'INTEGER DEFAULT 0')):      # bases creadas antes de existir foto y "Otro"
        if col not in cols:
            c.execute(f'ALTER TABLE ofertas ADD COLUMN {col} {tipo}')
    if not c.execute('SELECT 1 FROM ofertas LIMIT 1').fetchone():
        ahora = time.time()
        for k, e in enumerate(EJEMPLOS):
            c.execute('INSERT INTO ofertas (cultivo, toneladas, precio_kg, lugar, lat, lon, nombre, whatsapp, nota, creado, llave, ejemplo)'
                      ' VALUES (?,?,?,?,?,?,?,?,?,?,?,1)',
                      (e['cultivo'], e['toneladas'], e['precio_kg'], e['lugar'], e['lat'], e['lon'], e['nombre'], '', e['nota'],
                       ahora - 86400 * (k + 1), secrets.token_urlsafe(12)))
        c.commit()
    return c


def limpiar_wsp(n):
    """Número de celular peruano: 9 dígitos que empiezan con 9 (acepta +51 o espacios)."""
    d = re.sub(r'\D', '', str(n or ''))
    if d.startswith('51') and len(d) == 11:
        d = d[2:]
    return d if re.fullmatch(r'9\d{8}', d) else None


def _texto_libre(t, n):
    """Texto escrito por el usuario: sin caracteres de control ni saltos, espacios normalizados, máximo n letras."""
    t = ''.join(ch for ch in str(t or '') if unicodedata.category(ch)[0] != 'C' or ch in ' \n')
    return re.sub(r'\s+', ' ', t).strip()[:n]


def guardar_foto(oid, data_url):
    """Recibe la foto como data URL (el celular ya la reduce), la valida de verdad con Pillow y la guarda como JPEG
    sin metadatos (se pierde el EXIF: la ubicación GPS de la foto no se publica). Devuelve True si quedó guardada."""
    from PIL import Image, ImageOps
    m = re.match(r'data:image/[a-zA-Z0-9.+-]+;base64,(.+)$', str(data_url or ''), re.S)
    if not m or len(m.group(1)) > FOTO_MAX_BYTES * 4 // 3 + 8:
        raise ValueError('v_err_foto')
    try:
        raw = base64.b64decode(m.group(1), validate=False)
        Image.MAX_IMAGE_PIXELS = 40_000_000
        im = Image.open(io.BytesIO(raw)); im.load()
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((FOTO_MAX_PX, FOTO_MAX_PX))
        FOTOS.mkdir(parents=True, exist_ok=True)
        im.save(FOTOS / f'{int(oid)}.jpg', 'JPEG', quality=80, optimize=True)
    except Exception:
        raise ValueError('v_err_foto')
    return True


def ruta_foto(oid):
    f = FOTOS / f'{int(oid)}.jpg'
    return f if f.exists() else None


def _fila(r, lang, lat=None, lon=None):
    c = E.POR_ID.get(r['cultivo'])
    otro = r['cultivo'] == OTRO
    km = None
    if lat is not None and r['lat'] is not None:
        import math
        km = round(math.hypot(lat - r['lat'], (lon - r['lon']) * math.cos(math.radians(lat))) * 111)
    dias = int((time.time() - r['creado']) // 86400)
    return {'id': r['id'], 'cultivo': r['cultivo'], 'icono': 'pencil' if otro else E.ICONO.get(r['cultivo'], 'sprout'),
            'nombre_cultivo': (r['otro'] or '—') if otro else E.nombre(r['cultivo'], lang), 'foto': bool(r['foto']),
            'toneladas': r['toneladas'], 'precio_kg': r['precio_kg'], 'precio_t': round(r['precio_kg'] * 1000),
            'total': round(r['precio_kg'] * 1000 * r['toneladas']), 'lugar': r['lugar'], 'km': km, 'dias': dias,
            'nombre': r['nombre'], 'whatsapp': r['whatsapp'] or None, 'nota': r['nota'] or '', 'ejemplo': bool(r['ejemplo']),
            'ref': f"S/ {c['pmin']:.2f}–{c['pmax']:.2f}" if c else None}


def listar(lang='es', cultivo=None, lat=None, lon=None):
    with _con() as c:
        limite = time.time() - DIAS_VIGENCIA * 86400
        q = 'SELECT * FROM ofertas WHERE creado > ?' + (' AND cultivo = ?' if cultivo else '') + ' ORDER BY ejemplo, creado DESC LIMIT 100'
        filas = c.execute(q, (limite, cultivo) if cultivo else (limite,)).fetchall()
    return [_fila(r, lang, lat, lon) for r in filas]


def publicar(d, lang='es'):
    """Valida y guarda una oferta. Devuelve (oferta, llave) o lanza ValueError con la clave del mensaje de error."""
    cultivo = str(d.get('cultivo', ''))
    otro = ''
    if cultivo == OTRO:
        otro = _texto_libre(d.get('otro'), 40)
        if len(otro) < 2:
            raise ValueError('v_err_otro')
    elif cultivo not in E.POR_ID:
        raise ValueError('v_err_cultivo')
    try:
        ton = float(d.get('toneladas')); precio = float(d.get('precio_kg'))
    except (TypeError, ValueError):
        raise ValueError('v_err_numeros')
    if not (MIN_T <= ton <= MAX_T):
        raise ValueError('v_minimo')
    if not (0.05 <= precio <= 100):
        raise ValueError('v_err_numeros')
    wsp = limpiar_wsp(d.get('whatsapp'))
    if not wsp:
        raise ValueError('v_error_wsp')
    nombre = str(d.get('nombre', '')).strip()[:40]
    if not nombre:
        raise ValueError('v_err_nombre')
    nombre = _texto_libre(nombre, 40)
    llave = secrets.token_urlsafe(16)
    foto = d.get('foto')
    with _con() as c:
        cur = c.execute('INSERT INTO ofertas (cultivo, otro, toneladas, precio_kg, lugar, lat, lon, nombre, whatsapp, nota, creado, llave)'
                        ' VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                        (cultivo, otro, round(ton, 2), round(precio, 2), _texto_libre(d.get('lugar'), 40),
                         d.get('lat'), d.get('lon'), nombre, wsp, _texto_libre(d.get('nota'), 140), time.time(), llave))
        oid = cur.lastrowid
        if foto:
            try:
                guardar_foto(oid, foto)
                c.execute('UPDATE ofertas SET foto = 1 WHERE id = ?', (oid,))
            except ValueError:
                c.execute('DELETE FROM ofertas WHERE id = ?', (oid,))      # no se publica a medias: se pide otra foto
                raise
        r = c.execute('SELECT * FROM ofertas WHERE id = ?', (oid,)).fetchone()
    return _fila(r, lang), llave


def quitar(oid, llave):
    with _con() as c:
        n = c.execute('DELETE FROM ofertas WHERE id = ? AND llave = ? AND ejemplo = 0', (int(oid), str(llave))).rowcount
    if n:
        f = ruta_foto(oid)
        if f:
            f.unlink(missing_ok=True)
    return n > 0
