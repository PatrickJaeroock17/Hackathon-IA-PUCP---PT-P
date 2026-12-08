"""
Lógica de las pantallas de WARAY, independiente de la interfaz: toma el pronóstico del modelo y arma,
ya traducido, lo que ve cada usuario (agricultor, turista o municipio).
"""
import io
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

import riesgo as R
import peru
from gfs_punto import serie_general
from types import SimpleNamespace
from textos import t, nivel_txt, hora_txt, tramo_txt, fecha_txt

APP_DIR = Path(__file__).resolve().parent
DEMO = Path(os.environ.get('FYH_DEMO', APP_DIR / 'demo' / 'gfs_demo.npz'))
VERDE, AMBAR, NARANJA, ROJO = '#2e7d32', '#f9a825', '#ef6c00', '#c62828'
COL_HELADA = {'Helada probable': '#1565c0', 'Posible helada': '#42a5f5', 'Frío intenso': '#64b5f6', 'Sin helada': VERDE}
CLAVE_HELADA = {'Helada probable': 'hel_probable', 'Posible helada': 'hel_posible', 'Frío intenso': 'hel_frio', 'Sin helada': 'hel_no'}
COL_FUEGO = {c[1]: c[2] for c in R.FUEGO_CLASES}


# ============================================================================ pronóstico (GFS -> modelo -> 3 km)
class Instantanea:
    """Un pronóstico ya calculado (lo que usan las pantallas). Se reemplaza entero, nunca a medias."""

    def __init__(self, static, Y, tY, M, fuente, creado=None):
        self.static, self.Y, self.tY, self.M, self.fuente = static, Y, np.asarray(tY).astype(str), M, fuente
        self.HL = R.hora_local(self.tY)
        self.creado = creado or time.time()

    def dentro(self, lat, lon):
        la, lo = self.static['wrf_lats'], self.static['wrf_lons']
        return la.min() <= lat <= la.max() and lo.min() <= lon <= lo.max()

    def serie(self, lat, lon):
        i, j = R.celda(self.static, lat, lon)
        return i, j, R.serie_punto(self.Y, self.tY, i, j, members=self.M)

    def guardar(self, ruta):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        tmp = ruta.with_name(ruta.stem + '.tmp.npz')
        np.savez(tmp, Y=self.Y.astype(np.float16), M=self.M.astype(np.float16), tY=self.tY,
                 fuente=self.fuente, creado=self.creado)
        os.replace(tmp, ruta)

    @classmethod
    def leer(cls, static, ruta):
        d = np.load(ruta)
        return cls(static, d['Y'].astype(np.float32), d['tY'], d['M'].astype(np.float32), str(d['fuente']), float(d['creado']))


class Pronostico:
    """Pronóstico en vivo calculado EN SEGUNDO PLANO: ninguna visita espera al modelo.

    - Al prender, muestra al instante el último pronóstico guardado en disco (app/datos/pronostico_vivo.npz).
    - Un hilo descarga el GFS y corre el modelo al prender y luego cada hora; al terminar, cambia el pronóstico de golpe.
    - Las fechas pasadas ("Repetir una fecha") se calculan una vez y quedan guardadas en disco.
    """
    CADA = 3600
    DISCO = APP_DIR / 'datos' / 'pronostico_vivo.npz'

    def __init__(self, downscaler, fondo=True):
        import threading
        self.ds = downscaler
        self.static = downscaler.static
        self.vivo = None
        self._hist = {}                        # fechas pasadas ya calculadas (en memoria, las últimas 4)
        self._listo = threading.Event()
        self._lock = threading.Lock()
        if self.DISCO.exists():
            try:
                self.vivo = Instantanea.leer(self.static, self.DISCO)
                self._listo.set()
                print(f'[pronóstico] guardado de {time.strftime("%d/%m %H:%M", time.localtime(self.vivo.creado))} listo al instante', flush=True)
            except Exception as e:
                print('[pronóstico] no pude leer el guardado:', e, flush=True)
        if fondo:
            threading.Thread(target=self._bucle, daemon=True, name='pronostico').start()

    # ---------------------------------------------------------------- cálculo
    def _calcular(self, X, tt, fuente):
        Y, tY, M = self.ds.predecir(X, np.asarray(tt).astype(str), members=True)
        Y, M = R.corregir_arranque(Y, tY, M)
        return Instantanea(self.static, Y, tY, M, fuente)

    def _refrescar_vivo(self):
        from gfs_forecast import get_gfs_forecast
        from modelo_final import MAX_LAG
        t0 = time.time()
        try:
            X, tt = get_gfs_forecast(forecast_hours=48, past_hours=MAX_LAG, cache_path=str(APP_DIR / 'gfs_cache.npz'))
            fuente = 'vivo'
        except Exception as e:
            print('[pronóstico] sin GFS en vivo:', type(e).__name__, flush=True)
            if self.vivo is not None and self.vivo.fuente == 'vivo':
                return                         # mejor seguir mostrando el último pronóstico real
            d = np.load(DEMO)
            X, tt, fuente = d['X'], d['times'], 'demo'
        nuevo = self._calcular(X, tt, fuente)
        self.vivo = nuevo
        self._listo.set()
        try:
            nuevo.guardar(self.DISCO)
        except Exception as e:
            print('[pronóstico] no pude guardar:', e, flush=True)
        print(f'[pronóstico] {fuente} actualizado en {time.time() - t0:.0f} s', flush=True)

    def _bucle(self):
        while True:
            if self.vivo is None or self.vivo.fuente != 'vivo' or time.time() - self.vivo.creado > self.CADA:
                try:
                    with self._lock:
                        self._refrescar_vivo()
                except Exception as e:
                    print('[pronóstico] error al actualizar:', repr(e), flush=True)
                    time.sleep(240)
            time.sleep(60)

    # ---------------------------------------------------------------- API usada por el servidor
    def actualizar(self, desde=None):
        """Devuelve el pronóstico listo (no recalcula en la petición, salvo una fecha pasada nueva)."""
        if desde:
            return self._historico(desde)
        if self.vivo is None:                  # solo la primera vez que se prende sin nada guardado
            self._listo.wait()
        return self.vivo

    def _historico(self, desde):
        from gfs_forecast import get_gfs_forecast
        if desde in self._hist:
            return self._hist[desde]
        ruta = APP_DIR / 'datos' / 'historico' / f'{desde}.npz'
        if ruta.exists():
            return self._recordar(desde, Instantanea.leer(self.static, ruta))
        hasta = (pd.Timestamp(desde) + pd.Timedelta(days=2)).strftime('%Y-%m-%d')
        X, tt = get_gfs_forecast(start_date=desde, end_date=hasta)
        with self._lock:
            ins = self._calcular(X, tt, 'historico')
        ins.guardar(ruta)
        return self._recordar(desde, ins)

    def _recordar(self, desde, ins):
        self._hist[desde] = ins
        while len(self._hist) > 4:
            self._hist.pop(next(iter(self._hist)))
        return ins

    def dentro(self, lat, lon):
        la, lo = self.static['wrf_lats'], self.static['wrf_lons']
        return la.min() <= lat <= la.max() and lo.min() <= lon <= lo.max()


def mas_cercano(lat, lon, lugares):
    d = {n: (lat - p[0]) ** 2 + ((lon - p[1]) * np.cos(np.radians(lat))) ** 2 for n, p in lugares.items()}
    n = min(d, key=d.get)
    return n, float(np.sqrt(d[n]) * 111)


def _rel(P, f, lang, noche=False):
    dias = (f - P.HL[0].date()).days
    rel = {0: t('esta_noche' if noche else 'hoy', lang), 1: t('manana_noche' if noche else 'manana', lang)}.get(dias)
    return f'{rel} · {fecha_txt(f, lang)}' if rel else fecha_txt(f, lang)


# ============================================================================ pantalla de inicio de cada perfil
def punto(P, lat, lon, perfil, lang, nombre=None):
    """Todo lo que ve el usuario en su punto: ahora, alerta principal, plan de Kusi, tarjetas, próximas horas."""
    general = not P.dentro(lat, lon)          # fuera de la Cordillera Blanca: pronóstico general del GFS (sin el modelo de 3 km)
    if general:
        df, alt = serie_general(lat, lon)
        Q = SimpleNamespace(HL=df['hora'], fuente='general')
        lugar = nombre or peru.mas_cercano(lat, lon)[0]
    else:
        i, j, df = P.serie(lat, lon)
        alt, Q = float(P.static['dem'][i, j]), P
        lugar = nombre or mas_cercano(lat, lon, R.PUEBLOS)[0]
    hel, fue, fum, rie = R.resumen_helada(df), R.resumen_fuego(df), R.resumen_fumigacion(df), R.resumen_riego(df)
    rut, frio = R.resumen_ruta(df), R.resumen_noche_frio(df)
    tarjetas, alertas, plan = [], [], []

    def tarjeta(**kw):
        tarjetas.append(kw)

    if perfil == 'agri':
        if hel:
            h = hel[0]; col = COL_HELADA[h['nivel']]
            acc = {'Sin helada': 'hel_acc_no', 'Frío intenso': 'hel_acc_frio'}.get(h['nivel'], 'hel_acc')
            tarjeta(id='helada', icono='snowflake', titulo=t('t_helada', lang), cuando=_rel(Q, h['noche'], lang, True),
                    veredicto=t(CLAVE_HELADA[h['nivel']], lang), grande=f"{h['tmin']:.0f}°",
                    dato=t('hel_dato', lang, t=f"{h['tmin']:.1f}", h=hora_txt(h['hora_min'], lang)) + (f" (±{h['sd']:.1f})" if h['sd'] else ''),
                    accion=t(acc, lang), color=col)
            g = {'Helada probable': 3, 'Posible helada': 2, 'Frío intenso': 1}.get(h['nivel'], 0)
            if g:
                alertas.append({'g': g, 'icono': 'snowflake', 'color': col, 'texto': t(CLAVE_HELADA[h['nivel']], lang),
                                'detalle': f"{_rel(Q, h['noche'], lang, True)} · {h['tmin']:.1f} °C"})
                plan.append({'icono': 'snowflake', 'texto': t(acc, lang)})
        if fue:
            d = fue[0]; col = COL_FUEGO[d['max_nivel']]
            ver = t('q_no', lang, tramo=', '.join(tramo_txt(x, lang) for x in d['evitar'])) if d['evitar'] else t('q_tranquilo', lang)
            tarjeta(id='quema', icono='flame', titulo=t('t_quema', lang), cuando=_rel(Q, d['fecha'], lang), veredicto=ver,
                    grande=nivel_txt(d['max_nivel'], lang),
                    dato=t('q_mejor', lang, tramo=tramo_txt(d['menor_riesgo'][0], lang)) if d['menor_riesgo'] else '',
                    accion=t('q_acc', lang), color=col)
            g = {'Extremo': 3, 'Muy alto': 2, 'Alto': 1}.get(d['max_nivel'], 0)
            if g:
                alertas.append({'g': g, 'icono': 'flame', 'color': col, 'texto': ver,
                                'detalle': f"{_rel(Q, d['fecha'], lang)} · {nivel_txt(d['max_nivel'], lang)}"})
                plan.append({'icono': 'flame', 'texto': ver})
        if fum:
            d = fum[0]; col = {'ok': VERDE, 'regular': AMBAR, 'no': ROJO}[d['nivel']]
            ver = t('f_ok', lang, tramo=tramo_txt(d['mejor'], lang)) if d['mejor'] else t('f_no', lang)
            tarjeta(id='fumiga', icono='wind', titulo=t('t_fumiga', lang), cuando=_rel(Q, d['fecha'], lang), veredicto=ver,
                    grande=f"{d['viento_max']:.0f} km/h",
                    dato=t('f_evitar', lang, tramo=', '.join(tramo_txt(x, lang) for x in d['evitar'])) if d['evitar'] else '',
                    accion=t('f_acc', lang), color=col)
            if d['mejor']:
                plan.append({'icono': 'wind', 'texto': ver})
        if rie:
            d = rie[0]; col = {'alto': NARANJA, 'moderado': AMBAR, 'bajo': VERDE}[d['nivel']]
            acc = {'alto': 'r_acc_alto', 'moderado': 'r_acc_mod', 'bajo': 'r_acc_bajo'}[d['nivel']]
            tarjeta(id='riego', icono='droplets', titulo=t('t_riego', lang), cuando=_rel(Q, d['fecha'], lang),
                    veredicto=t({'alto': 'r_alto', 'moderado': 'r_moderado', 'bajo': 'r_bajo'}[d['nivel']], lang),
                    grande=f"{d['HR_min']:.0f} %", dato=t('r_dato', lang, hr=f"{d['HR_min']:.0f}"), accion=t(acc, lang), color=col)
            if d['nivel'] != 'bajo':
                plan.append({'icono': 'droplets', 'texto': t(acc, lang)})
    elif perfil == 'tur':
        if rut:
            d = rut[0]; col = {'buena': VERDE, 'precaucion': AMBAR, 'no': ROJO}[d['nivel']]
            ver = t({'buena': 'ru_buena', 'precaucion': 'ru_prec', 'no': 'ru_no'}[d['nivel']], lang)
            tarjeta(id='ruta', icono='footprints', titulo=t('t_ruta', lang), cuando=_rel(Q, d['fecha'], lang), veredicto=ver,
                    grande=tramo_txt(d['mejor'], lang) if d['mejor'] else '—',
                    dato=t('ru_dato', lang, v=f"{d['viento_max']:.0f}", s=f"{d['sens_min']:.0f}"),
                    accion=t('ru_mejor', lang, tramo=tramo_txt(d['mejor'], lang)) if d['mejor'] else '', color=col)
            if d['nivel'] != 'buena':
                alertas.append({'g': 2 if d['nivel'] == 'precaucion' else 3, 'icono': 'footprints', 'color': col, 'texto': ver,
                                'detalle': f"{lugar} · {_rel(Q, d['fecha'], lang)}"})
            plan.append({'icono': 'footprints', 'texto': ver + (f" · {tramo_txt(d['mejor'], lang)}" if d['mejor'] else '')})
        if frio:
            n = frio[0]; s = n['sens_min']
            col = '#1565c0' if s < -10 else ('#42a5f5' if s < -5 else ('#64b5f6' if s < 0 else VERDE))
            tarjeta(id='frio', icono='thermometer-snowflake', titulo=t('t_frio', lang), cuando=_rel(Q, n['noche'], lang, True),
                    veredicto=t('fr_dato', lang, s=f'{s:.0f}'), grande=f'{s:.0f}°',
                    dato=f"{n['tmin']:.1f} °C · {n['viento_max']:.0f} km/h", accion=t('fr_acc', lang), color=col)
            if s < 0:
                plan.append({'icono': 'hand', 'texto': t('fr_acc', lang)})
        if fue:
            d = fue[0]; col = COL_FUEGO[d['max_nivel']]
            alto = d['max_nivel'] in ('Alto', 'Muy alto', 'Extremo')
            tarjeta(id='fogata', icono='tent', titulo=t('t_fogata', lang), cuando=_rel(Q, d['fecha'], lang),
                    veredicto=t('fo_no' if alto else 'fo_cuidado', lang), grande=nivel_txt(d['max_nivel'], lang), dato='',
                    accion=t('fo_acc', lang), color=col)
            if d['max_nivel'] in ('Muy alto', 'Extremo'):
                alertas.append({'g': 2, 'icono': 'tent', 'color': col, 'texto': t('fo_no', lang), 'detalle': lugar})
                plan.append({'icono': 'tent', 'texto': t('fo_no', lang)})

    alertas.sort(key=lambda a: -a['g'])
    if alertas and alertas[0]['g'] >= 2:
        exp = 'empatica' if alertas[0]['icono'] == 'snowflake' and alertas[0]['g'] >= 3 else 'alerta'
    elif alertas:
        exp = 'aviso'
    else:
        exp = 'sin_conexion' if P.fuente == 'demo' else 'celebrando'
    ahora = df.iloc[0]
    horas = []
    for h in R.horas_proximas(df, n=12, paso=2):
        hh = h['hora'].hour
        horas.append({'hora': hora_txt(hh, lang), 'noche': hh < 6 or hh >= 18, 'T': round(h['T']), 'helada': h['helada'],
                      'viento': h['viento'] > 20, 'fuego': R.FUEGO_CLASES[h['nivel']][2] if h['nivel'] >= 2 else None})
    # Texto para WhatsApp SIN emojis: WhatsApp de escritorio (Windows) cambia los emojis por "�" al abrir wa.me.
    # Se usan solo negritas (*así*) y viñetas "•", que se ven bien en celular y en computadora.
    lineas = [f'*WARAY · {lugar}*'] + [f"• *{a['texto']}* ({a['detalle']})" for a in alertas[:3]]
    lineas += [f"• {p['texto']}" for p in plan if p['icono'] in ('snowflake', 'wind', 'droplets')][:2]
    if not alertas:
        lineas.append(t('k_tranquilo', lang, lugar=lugar))
    lineas.append('_' + t('wa_pie_gen' if general else 'wa_pie', lang) + '_')
    ctx = {'lugar': lugar, 'perfil': perfil, 'general': general, 'altitud': alt, 'helada': hel, 'fuego': fue, 'fumiga': fum,
           'riego': rie, 'ruta': rut if perfil == 'tur' else None, 'ruta_nombre': lugar if perfil == 'tur' else None,
           'noche_frio': frio, 'horas': [{'hora': f'{h:%d/%m %H:%M}', 'T': round(a, 1), 'HR': round(b), 'viento_kmh': round(c)}
                                          for h, a, b, c in zip(df['hora'][::2], df['T'][::2], df['HR'][::2], df['viento'][::2])]}
    return {
        'lugar': lugar, 'lat': lat, 'lon': lon, 'general': general, 'altitud': round(alt),
        'ahora': {'T': round(float(ahora['T'])), 'HR': round(float(ahora['HR'])), 'viento': round(float(ahora['viento'])),
                  'hora': hora_txt(ahora['hora'].hour, lang),
                  'noche': bool(ahora['hora'].hour < 6 or ahora['hora'].hour >= 18)},
        'alerta': alertas[0] if alertas and alertas[0]['g'] >= 2 else None, 'alertas': alertas,
        'kusi': {'exp': exp, 'saludo': t('k_hola', lang),
                 'titulo': t('k_plan', lang, lugar=lugar) if plan else t('k_tranquilo', lang, lugar=lugar), 'plan': plan[:4]},
        'tarjetas': tarjetas, 'horas': horas, 'compartir': '\n'.join(lineas), '_ctx': ctx,
    }


def rutas(P, lang, lat=None, lon=None, n=None):
    """Todas las rutas: las de la Cordillera Blanca con el modelo de 3 km; las del resto del Perú con el pronóstico general (GFS)."""
    from concurrent.futures import ThreadPoolExecutor
    import turismo

    def una(r):
        try:
            df = P.serie(r['lat'], r['lon'])[2] if P.dentro(r['lat'], r['lon']) else serie_general(r['lat'], r['lon'])[0]
        except RuntimeError:
            return None
        rr = R.resumen_ruta(df)
        if not rr:
            return None
        d = rr[0]
        return {'nombre': r['nombre'], 'lat': r['lat'], 'lon': r['lon'], 'region': r['region'], 'alt': r['alt'], 'horas': r['horas'],
                'modelo': r['modelo'], 'km': r.get('km'), 'capital': bool(r.get('capital')), 'nivel': d['nivel'],
                'color': {'buena': VERDE, 'precaucion': AMBAR, 'no': ROJO}[d['nivel']],
                'veredicto': t({'buena': 'ru_buena', 'precaucion': 'ru_prec', 'no': 'ru_no'}[d['nivel']], lang),
                'mejor': tramo_txt(d['mejor'], lang) if d['mejor'] else '—', 'sens': round(d['sens_min']),
                'viento': round(d['viento_max']), 'cuando': _rel(P, d['fecha'], lang)}
    lista = turismo.todas()
    if lat is None:
        lista = [r for r in lista if not r.get('capital')]
        lista = lista[:n] if n else lista
    if lat is not None and lon is not None:       # primero las más cercanas a la persona
        for r in lista:
            r['km'] = round(float(np.hypot(lat - r['lat'], (lon - r['lon']) * np.cos(np.radians(lat))) * 111))
        # los lugares turísticos van antes que la plaza de armas de una capital provincial a distancia parecida
        lista.sort(key=lambda r: r['km'] + (40 if r.get('capital') else 0))
        lista = lista[:n] if n else lista
    with ThreadPoolExecutor(6) as ex:
        return [x for x in ex.map(una, lista) if x]


_ULT_HIST = [0]


def _fila_distrito(df, d, lang, alt, **extra):
    hh, ff = R.resumen_helada(df), R.resumen_fuego(df)
    nh = hh[0]['nivel'] if hh else 'Sin helada'
    nf = ff[0]['max_nivel'] if ff else 'Bajo'
    return {'nombre': d['nombre'], 'prov': d['region'].replace('Distrito · ', ''), 'lat': d['lat'], 'lon': d['lon'],
            'alt': round(float(alt)), 'helada': t(CLAVE_HELADA[nh], lang), 'helada_color': COL_HELADA[nh],
            'helada_es': nh, 'fuego_es': nf, 'noche': hh[0]['noche'].isoformat() if hh else None,
            'niv_h': {'Sin helada': 0, 'Frío intenso': 1, 'Posible helada': 2, 'Helada probable': 3}[nh],
            'niv_f': ['Bajo', 'Moderado', 'Alto', 'Muy alto', 'Extremo'].index(nf),
            'tmin': round(hh[0]['tmin'], 1) if hh else None, 'fuego': nivel_txt(nf, lang), 'fuego_color': COL_FUEGO[nf],
            'evitar': ', '.join(tramo_txt(x, lang) for x in ff[0]['evitar']) if ff else '', **extra}


def _cercanos(lat, lon, n):
    """Los n distritos cuyas capitales están más cerca del punto (sin importar si hay modelo de 3 km)."""
    k = np.hypot(lat - np.array([d['lat'] for d in peru.DISTRITOS]), (lon - np.array([d['lon'] for d in peru.DISTRITOS])) * np.cos(np.radians(lat)))
    return [(peru.DISTRITOS[i], round(float(k[i]) * 111)) for i in np.argsort(k)[:n]]


def pueblos(P, lang, lat=None, lon=None, n_cerca=15):
    """
    Tabla del municipio según DÓNDE está la persona.
    - Dentro de la Cordillera Blanca: los distritos del mapa de 3 km (el tuyo primero).
    - En el resto del Perú: los distritos más cercanos a ti, con el pronóstico general (GFS), y así se avisa.
    """
    import campo
    from concurrent.futures import ThreadPoolExecutor
    general = lat is not None and not P.dentro(lat, lon)
    filas = []
    if not general:
        for d in campo.distritos_en(P):
            i, j, df = P.serie(d['lat'], d['lon'])
            filas.append(_fila_distrito(df, d, lang, P.static['dem'][i, j]))
        # el historial se llena solo con pronósticos reales (no con el pronóstico guardado de ejemplo ni con fechas pasadas)
        if (P.fuente == 'vivo' or os.environ.get('WARAY_HIST_ANY')) and time.time() - _ULT_HIST[0] > 1800:
            campo.guardar_historial(filas); _ULT_HIST[0] = time.time()
        filas.sort(key=lambda f: (f['tmin'] if f['tmin'] is not None else 99))
        if lat is not None:
            tu = campo.mas_cercano(lat, lon)
            filas.sort(key=lambda f: f['nombre'] != tu)           # sort estable: tu distrito va primero
            if filas and filas[0]['nombre'] == tu:
                filas[0]['tu'] = True
    else:
        def una(par):
            d, km = par
            try:
                df, alt = serie_general(d['lat'], d['lon'])
            except RuntimeError:
                return None
            return _fila_distrito(df, d, lang, alt or d['altitud'], km=km)
        with ThreadPoolExecutor(6) as ex:
            filas = [f for f in ex.map(una, _cercanos(lat, lon, n_cerca)) if f]
        if not filas:
            raise RuntimeError('sin pronóstico general')
        if filas:
            filas[0]['tu'] = True                                 # el más cercano a tu ubicación
    n_hel = sum(f['niv_h'] >= 2 for f in filas)
    n_fue = sum(f['niv_f'] >= 3 for f in filas)
    crit = [f['nombre'] for f in filas if f['niv_h'] >= 2]
    lista = ', '.join(crit[:8]) + (f' (+{len(crit) - 8})' if len(crit) > 8 else '')
    msg = f"*WARAY · {t('m_mensaje', lang)}*\n• {t('t_helada', lang)}: {lista or '—'}\n• {t('q_acc', lang)}\n_{t('wa_pie_gen' if general else 'wa_pie', lang)}_"
    return {'filas': filas, 'n_helada': int(n_hel), 'n_fuego': int(n_fue), 'n': len(filas), 'general': general,
            'lugar': next((f['nombre'] for f in filas if f.get('tu')), None), 'compartir': msg}


# ============================================================================ mapa (imagen de 3 km para superponer)
def _hex(c):
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5))


def mapa_meta(P, lang):
    lat, lon = P.static['wrf_lats'], P.static['wrf_lons']
    dlat, dlon = float(np.diff(lat).mean() / 2), float(np.diff(lon).mean() / 2)
    noches = list(R.minima_nocturna(P.Y, P.tY))
    return {'bounds': [[float(lat.min()) - dlat, float(lon.min()) - dlon], [float(lat.max()) + dlat, float(lon.max()) + dlon]],
            'horas': [f'{fecha_txt(h.date(), lang)} {hora_txt(h.hour, lang)}' for h in P.HL],
            'noches': [fecha_txt(f, lang) for f in noches],
            'pueblos': [{'nombre': n, 'lat': p[0], 'lon': p[1]} for n, p in R.PUEBLOS.items()]}


def _bloques(A, b=9):
    """Promedia el mapa de 3 km en bloques de 9 x 9 celdas (= 27 km): así se vería el pronóstico del GFS sin nuestro modelo.
    Solo reduce el detalle del mapa que ya calculó el modelo; no vuelve a correr ninguna red."""
    A = np.asarray(A, dtype=float)
    out = np.empty_like(A)
    for i in range(0, A.shape[0], b):
        for j in range(0, A.shape[1], b):
            out[i:i + b, j:j + b] = A[i:i + b, j:j + b].mean(axis=(0, 1))
    return out


def mapa_png(P, capa, k=0, escala=8, gruesa=False):
    """gruesa=True dibuja el mismo mapa en cuadrados de 27 km (el GFS crudo) para mostrar la mejora a 3 km."""
    k = int(np.clip(k, 0, len(P.tY) - 1))
    Yk = _bloques(P.Y[k]) if gruesa else P.Y[k]
    if capa == 'helada':
        noches = R.minima_nocturna(P.Y, P.tY)
        Z = list(noches.values())[min(k, len(noches) - 1)]
        if gruesa:
            Z = _bloques(Z)
        x = np.clip((Z + 10) / 20, 0, 1)                                          # -10 °C ... 10 °C
        stops = [(0, (13, 71, 161)), (0.45, (100, 181, 246)), (0.5, (227, 242, 253)), (1, (255, 243, 224))]
        rgb = np.zeros(Z.shape + (3,))
        for c in range(3):
            rgb[..., c] = np.interp(x, [s[0] for s in stops], [s[1][c] for s in stops])
        alfa = np.where(Z < 3, 185, 70)
    elif capa == 'viento':
        Z = np.hypot(Yk[..., 2], Yk[..., 3]) * 3.6
        x = np.clip(Z / 50, 0, 1)
        stops = [(0, (232, 245, 233)), (0.35, (129, 199, 132)), (0.6, (251, 192, 45)), (1, (216, 67, 21))]
        rgb = np.zeros(Z.shape + (3,))
        for c in range(3):
            rgb[..., c] = np.interp(x, [s[0] for s in stops], [s[1][c] for s in stops])
        alfa = np.full(Z.shape, 165)
    else:
        Z = R.ffwi(Yk[..., 1], Yk[..., 0], Yk[..., 2], Yk[..., 3])
        niv = R.nivel_fuego(Z)
        pal = np.array([_hex(c[2]) for c in R.FUEGO_CLASES])
        rgb = pal[niv]
        alfa = np.where(niv == 0, 90, 175)
    if gruesa:
        alfa = np.maximum(alfa, 170)                                              # que se vea aunque luego se desenfoque
    img = np.dstack([rgb, alfa]).astype(np.uint8)[::-1]                           # fila 0 = norte en la imagen
    im = Image.fromarray(img, 'RGBA').resize((img.shape[1] * escala, img.shape[0] * escala), Image.NEAREST)
    buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
    return buf.getvalue()
