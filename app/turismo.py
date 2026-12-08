"""
Plan de caminata para el turista: ¿se verá el nevado?, mejor hora para fotos, lluvia, hora límite de regreso, qué llevar y cuándo comer.
Nubes, lluvia, UV y atardecer vienen del pronóstico general (extras.py); el modelo de IA de 3 km no los predice.
"""
import numpy as np

import extras
import riesgo as R
from textos import t, hora_txt, fecha_txt

# nombre -> (región, lat, lon, altitud m aprox., horas de caminata ida y vuelta aprox.)
# Las 6 rutas de la Cordillera Blanca usan el modelo de 3 km; las demás, el pronóstico general.
ANCASH = {'Laguna 69': (4600, 7), 'Lagunas de Llanganuco': (3850, 2), 'Laguna Parón': (4200, 3),
          'Laguna Churup': (4450, 6), 'Glaciar Pastoruri': (5000, 3), 'Chavín de Huántar': (3180, 3)}
OTRAS = {
    'Machu Picchu': ('Cusco', -13.163, -72.545, 2430, 4), 'Laguna Humantay': ('Cusco', -13.370, -72.588, 4200, 4),
    'Montaña de Colores (Vinicunca)': ('Cusco', -13.870, -71.303, 5000, 5), 'Paso Salkantay': ('Cusco', -13.340, -72.560, 4630, 8),
    'Cruz del Cóndor (Colca)': ('Arequipa', -15.610, -71.975, 3700, 2), 'Isla Taquile (Titicaca)': ('Puno', -15.767, -69.683, 3950, 4),
    'Fortaleza de Kuélap': ('Amazonas', -6.418, -77.924, 3000, 3), 'Catarata de Gocta': ('Amazonas', -6.015, -77.892, 2200, 5),
    'Cumbemayo': ('Cajamarca', -7.190, -78.570, 3500, 3),
    # --- Lima y Callao (región · provincia): lo más cercano para quien está en Lima
    'Cerro San Cristóbal': ('Lima · Lima', -12.032, -77.030, 400, 2), 'Centro Histórico de Lima': ('Lima · Lima', -12.046, -77.030, 155, 3),
    'Circuito Mágico del Agua': ('Lima · Lima', -12.070, -77.034, 130, 2), 'Malecón de Miraflores': ('Lima · Lima', -12.125, -77.037, 50, 2),
    'Fortaleza Real Felipe (Callao)': ('Callao', -12.064, -77.150, 10, 2), 'Lomas de Carabayllo': ('Lima · Lima', -11.855, -77.045, 450, 3),
    'Lomas de Ancón': ('Lima · Lima', -11.770, -77.165, 150, 3), 'Lomas de Paraíso': ('Lima · Lima', -12.170, -76.930, 450, 3),
    'Santuario de Pachacámac': ('Lima · Lima', -12.255, -76.900, 60, 2), 'Castillo de Chancay': ('Lima · Huaral', -11.563, -77.265, 40, 2),
    'Lomas de Lachay': ('Lima · Huaura', -11.368, -77.373, 400, 3), 'Ciudad Sagrada de Caral': ('Lima · Barranca', -10.893, -77.521, 370, 3),
    'Obrajillo (Canta)': ('Lima · Canta', -11.480, -76.625, 2800, 3), 'Bosque de Zárate': ('Lima · Huarochirí', -11.915, -76.570, 3000, 5),
    'Marcahuasi': ('Lima · Huarochirí', -11.775, -76.575, 4000, 6), 'Lunahuaná': ('Lima · Cañete', -12.960, -76.140, 480, 3),
    'Lagunas de Huancaya (Nor Yauyos)': ('Lima · Yauyos', -12.200, -75.980, 3550, 4),
    # --- resto del Perú
    'Sechín (Casma)': ('Áncash', -9.468, -78.280, 100, 2), 'Cañón del Pato': ('Áncash', -8.830, -77.880, 1400, 3),
    'Huacachina': ('Ica', -14.088, -75.763, 400, 2), 'Reserva Nacional de Paracas': ('Ica', -13.900, -76.250, 20, 3),
    'Líneas de Nasca (mirador)': ('Ica', -14.700, -75.125, 600, 2),
    'Nevado Huaytapallana': ('Junín', -11.925, -75.060, 4600, 6), 'Bosque de Piedras de Huayllay': ('Pasco', -10.985, -76.370, 4300, 4),
    'Cueva de las Lechuzas (Tingo María)': ('Huánuco', -9.340, -76.000, 650, 3), 'Pampa de la Quinua (Ayacucho)': ('Ayacucho', -13.050, -74.140, 3300, 2),
    'Islas de los Uros (Titicaca)': ('Puno', -15.825, -69.970, 3810, 3), 'Sillustani': ('Puno', -15.730, -70.160, 3850, 3),
    'Volcán Misti': ('Arequipa', -16.294, -71.409, 5800, 12),
    'Chan Chan': ('La Libertad', -8.108, -79.075, 25, 3), 'Túcume (Valle de las Pirámides)': ('Lambayeque', -6.505, -79.855, 40, 3),
    'Huaca Rajada (Sipán)': ('Lambayeque', -6.790, -79.600, 60, 2), 'Máncora': ('Piura', -4.103, -81.045, 10, 3),
    'Manglares de Tumbes': ('Tumbes', -3.490, -80.390, 5, 3), 'Lago Sandoval': ('Madre de Dios', -12.770, -69.070, 200, 5),
    'Río Nanay (Iquitos)': ('Loreto', -3.745, -73.255, 110, 3),
    'Santuario de Choquequirao': ('Apurímac', -13.393, -72.866, 3000, 8), 'Laguna de Choclococha': ('Huancavelica', -13.100, -75.070, 4500, 2),
    'Lagunas de Suches': ('Tacna', -17.380, -69.970, 4400, 4), 'Paseo Cívico de Tacna': ('Tacna', -18.014, -70.253, 560, 2),
    'Laguna Azul (Sauce)': ('San Martín', -6.700, -76.220, 600, 3), 'Lamas (San Martín)': ('San Martín', -6.420, -76.520, 800, 3),
    'Laguna Yarinacocha (Pucallpa)': ('Ucayali', -8.330, -74.590, 150, 3),
}


def _capitales():
    """Una parada por cada una de las 196 provincias del Perú: la plaza de armas de su capital (INEI, datos/distritos.csv).
    Así, estés donde estés, tu provincia siempre tiene un lugar con su plan; los lugares turísticos van primero (ver vistas.rutas)."""
    import csv
    from collections import Counter
    from pathlib import Path
    with open(Path(__file__).resolve().parent / 'datos' / 'distritos.csv', encoding='utf-8') as f:
        cap = [r for r in csv.DictReader(f) if r['ubigeo'][4:] == '01']
    rep = Counter(r['distrito'] for r in cap)
    out = []
    for r in cap:
        nom = f"Plaza de Armas de {r['distrito']}" + (f" ({r['provincia']}, {r['departamento']})" if rep[r['distrito']] > 1 else '')
        la, lo = float(r['lat']), float(r['lon'])
        out.append({'nombre': nom, 'lat': la, 'lon': lo, 'region': f"{r['departamento']} · {r['provincia']}", 'alt': int(r['altitud']), 'horas': 2,
                    'modelo': -10.264 <= la <= -8.403 and -78.033 <= lo <= -77.104, 'capital': True})
    return out


CAPITALES = _capitales()


def todas():
    """Lista de rutas: primero las de la Cordillera Blanca, luego el resto del Perú."""
    out = [{'nombre': n, 'lat': R.RUTAS[n][0], 'lon': R.RUTAS[n][1], 'region': 'Cordillera Blanca', 'alt': a, 'horas': h, 'modelo': True}
           for n, (a, h) in ANCASH.items() if n in R.RUTAS]
    out += [{'nombre': n, 'lat': la, 'lon': lo, 'region': r, 'alt': a, 'horas': h, 'modelo': False} for n, (r, la, lo, a, h) in OTRAS.items()]
    return out + CAPITALES


def info(nombre):
    return next((r for r in todas() if r['nombre'] == nombre), None)


def _hm(minutos, lang):
    m = int(minutos) % 1440
    h, mm = divmod(m, 60)
    if lang == 'en':
        return f'{(h % 12) or 12}:{mm:02d} {"am" if h < 12 else "pm"}'
    return f'{(h % 12) or 12}:{mm:02d} {"a. m." if h < 12 else "p. m."}'


def _prom(v):
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def plan(P, nombre, lang, lat=None, lon=None):
    """Plan de caminata de una ruta conocida o, si no hay ruta, del lugar donde está la persona (lat, lon)."""
    r = info(nombre)
    if not r and lat is not None and lon is not None:
        r = {'nombre': nombre or 'Mi ubicación', 'lat': lat, 'lon': lon, 'region': '', 'alt': None, 'horas': 4, 'modelo': bool(P.dentro(lat, lon))}
    if not r:
        return None
    base = {'ruta': r['nombre'], 'alt': r['alt'], 'horas': r['horas'], 'lat': r['lat'], 'lon': r['lon'], 'modelo': r['modelo'], 'altura': None,
            'comer': {'resumen': t('tu_com_resumen', lang), 'antes': t('tu_com_antes', lang), 'durante': t('tu_com_durante', lang),
                      'despues': t('tu_com_despues', lang), 'med': t('tu_com_med', lang)},
            'emergencia': {'numeros': t('tu_emerg_nums', lang), 'lista': [{'n': n, 't': (en if lang == 'en' else es)} for n, es, en in
                           (('105', 'Policía', 'Police'), ('106', 'Ambulancia (SAMU)', 'Ambulance (SAMU)'), ('116', 'Bomberos', 'Fire'), ('115', 'Defensa Civil', 'Civil Defense'))]},
            'nota': t('tu_nota_gen', lang), 'dias': []}
    try:
        X = extras.pronostico(r['lat'], r['lon'])
    except RuntimeError:
        base['sin_red'] = t('tu_sin_red', lang)
        return base
    if r['alt'] is None:                      # lugar sin ruta: la altitud sale del pronóstico
        r = {**r, 'alt': int(round(X['alt']))}
        base['alt'] = r['alt']
    if r['alt'] >= 3000:
        base['altura'] = t('tu_altura', lang, alt=f"{r['alt']:,}".replace(',', ' '))
    HL = X['hora']
    ahora = P.HL[0]
    fechas = sorted({h.date() for h in HL})
    fechas = [f for f in fechas if f > ahora.date() or (f == ahora.date() and ahora.hour < 13)][:5]
    dias = []
    for f in fechas:
        ix = [i for i, h in enumerate(HL) if h.date() == f]
        por_h = {HL[i].hour: i for i in ix}

        def horas(a, b):
            return [por_h[h] for h in range(a, b + 1) if h in por_h]

        nub = X['nubes']
        man = _prom([nub[i] for i in horas(6, 10)])
        # --- ¿se verá el nevado? (nubes de la mañana)
        nev = None
        if man is not None:
            nivel = 'bien' if man < 30 else ('parcial' if man < 60 else 'nublado')
            h_sol = -(-(X['sale'][f].hour * 60 + X['sale'][f].minute) // 60) if f in X['sale'] else 6      # primera hora con sol
            mej = min(horas(h_sol, 12), key=lambda i: nub[i] if nub[i] is not None else 999, default=None)
            nev = {'nivel': nivel, 'texto': t({'bien': 'tu_nev_bien', 'parcial': 'tu_nev_parcial', 'nublado': 'tu_nev_nublado'}[nivel], lang),
                   'hora': t('tu_nev_hora', lang, h=hora_txt(HL[mej].hour, lang)) if mej is not None and nivel != 'nublado' else None,
                   'color': {'bien': '#2e7d32', 'parcial': '#f9a825', 'nublado': '#78909c'}[nivel], 'nubes': round(man)}
        sale, pone = X['sale'].get(f), X['pone'].get(f)
        sale_m = sale.hour * 60 + sale.minute if sale else 6 * 60
        pone_m = pone.hour * 60 + pone.minute if pone else 18 * 60
        # --- fotos: mejor luz (amanecer con cielo abierto) y luz dorada del atardecer
        fotos = []
        if nev and nev['nivel'] != 'nublado':
            fotos.append(t('tu_fotos_luz', lang, h1=_hm(sale_m, lang), h2=_hm(sale_m + 120, lang)))
        elif horas(6, 17):
            hs = horas(6, 16)
            mejor = min(hs, key=lambda i: _prom([nub[j] for j in (i, i + 1) if j < len(nub)]) if _prom([nub[j] for j in (i, i + 1) if j < len(nub)]) is not None else 999)
            fotos.append(t('tu_fotos_luz', lang, h1=_hm(HL[mejor].hour * 60, lang), h2=_hm(HL[mejor].hour * 60 + 120, lang)))
        tarde = _prom([nub[i] for i in horas(15, 18)])
        if pone and tarde is not None and tarde < 55:
            fotos.append(t('tu_fotos_dorada', lang, h=_hm(pone_m - 60, lang)))
        # --- lluvia
        pp = X['lluvia']
        tot = sum(pp[i] or 0 for i in horas(6, 19))
        ini = next((HL[i].hour for i in horas(6, 19) if (pp[i] or 0) >= 0.2), None)
        if tot < 0.3 or ini is None:
            ll = {'nivel': 'no', 'texto': t('tu_ll_no', lang), 'mm': round(tot, 1)}
        else:
            nivel = 'posible' if tot < 2 else 'probable'
            ll = {'nivel': nivel, 'texto': t('tu_ll_posible' if nivel == 'posible' else 'tu_ll_prob', lang, h=hora_txt(ini, lang)), 'mm': round(tot, 1)}
        # --- hora límite de regreso: una hora antes del atardecer, o antes de que empiece la lluvia
        lim, motivo = pone_m - 60, 'sol'
        if ll['nivel'] != 'no' and ini is not None and ini * 60 < lim:
            lim, motivo = ini * 60, 'lluvia'
        lim = (lim // 30) * 30
        sal = ((lim - r['horas'] * 60) // 30) * 30
        linterna = sal < sale_m
        sal = max(sal, sale_m - 30)
        reg = {'texto': t('tu_reg_txt', lang, s=_hm(sal, lang), l=_hm(lim, lang)),
               'detalles': [t('tu_reg_dur', lang, h=r['horas']),
                            t('tu_reg_lluvia', lang) if motivo == 'lluvia' else t('tu_reg_sol', lang, p=_hm(pone_m, lang))]}
        # --- clima del día para saber qué llevar
        TT = [X['T'][i] for i in horas(5, 18) if X['T'][i] is not None]
        VV = [X['viento'][i] for i in horas(5, 18) if X['viento'][i] is not None]
        uvs = [X['uv'][i] for i in ix if X['uv'][i] is not None]
        tmin = min(TT) if TT else None
        vmax = max(VV) if VV else 0
        sens = float(R.sensacion(np.array([tmin]), np.array([vmax]))[0]) if tmin is not None else None
        uvmax = max(uvs) if uvs else None
        ll_items = ['ll_agua3' if r['horas'] >= 5 else 'll_agua', 'll_snack']
        if r['alt'] >= 2500 or (uvmax or 0) >= 6:
            ll_items.append('ll_sol')
        if (tmin is not None and tmin < 10) or r['alt'] >= 3000:
            ll_items.append('ll_capas')
        if vmax >= 25 or r['alt'] >= 3500:
            ll_items.append('ll_cortaviento')
        if ll['nivel'] != 'no':
            ll_items.append('ll_impermeable')
        if (sens is not None and sens < 3) or r['alt'] >= 4000:
            ll_items.append('ll_guantes')
        if r['horas'] >= 4 or r['alt'] >= 4000:
            ll_items.append('ll_bastones')
        if linterna or r['horas'] >= 7 or lim > pone_m - 90:
            ll_items.append('ll_linterna')
        ll_items.append('ll_botiquin')
        ic = {'ll_agua': 'droplets', 'll_agua3': 'droplets', 'll_snack': 'nut', 'll_sol': 'sun', 'll_capas': 'shirt', 'll_cortaviento': 'wind', 'll_impermeable': 'umbrella',
              'll_guantes': 'hand', 'll_bastones': 'footprints', 'll_linterna': 'flashlight', 'll_botiquin': 'bandage'}
        dias.append({'fecha': f.isoformat(), 'etq': fecha_txt(f, lang), 'nevado': nev, 'fotos': fotos, 'lluvia': ll, 'regreso': reg,
                     'llevar': [{'icono': ic[k], 'texto': t(k, lang)} for k in ll_items],
                     'uv': t('tu_uv', lang, uv=round(uvmax)) if uvmax and uvmax >= 8 else None,
                     'tmin': round(tmin) if tmin is not None else None, 'viento': round(vmax),
                     'puntaje': (0 if ll['nivel'] == 'no' else (3 if ll['nivel'] == 'posible' else 6)) + (man or 50) / 20,
                     'chip': ['mountain-snow' if nev and nev['nivel'] == 'bien' else 'cloud-sun' if nev and nev['nivel'] == 'parcial' else 'cloud'] + (['cloud-rain'] if ll['nivel'] != 'no' else [])})
    if dias:
        mejor = min(range(len(dias)), key=lambda k: dias[k]['puntaje'])
        for k, d in enumerate(dias):
            d['mejor'] = k == mejor
    base['dias'] = dias
    return base
