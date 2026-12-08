"""
Recomendación de siembra de WARAY: qué cultivo conviene en la parcela del agricultor, cuánto podría ganar y cuándo sembrar.

Combina:
  - la ALTITUD de su celda de 3 km (relieve del modelo): qué cultivos se dan ahí;
  - el MERCADO: precio que recibe el productor en un año malo y en uno bueno, y una nota de mercado;
  - el TERRENO (hectáreas) y el COSTO por hectárea;
  - la ZONA del distrito (costa, valle, selva o sierra; ver peru.zonas) y el CALENDARIO típico de siembra;
  - el CLIMA de las próximas noches que pronostica nuestro modelo (helada).

Todos los números los calcula este archivo; Kusi (Claude) solo los explica. Los datos están en datos/cultivos_peru.csv
y sus fuentes en datos/FUENTES.md. Son valores DE REFERENCIA, no el precio del día.
"""
import csv
from pathlib import Path

from textos import t

DATOS = Path(__file__).resolve().parent / 'datos' / 'cultivos_peru.csv'
TOLERANCIA_ALT = 150        # m: la celda de 3 km promedia el relieve; la parcela puede estar algo más arriba o abajo

ICONO = {'papa': 'tuber', 'maiz': 'popcorn', 'trigo': 'wheat', 'cebada': 'wheat', 'quinua': 'sprout', 'haba': 'bean', 'arveja': 'bean',
         'olluco': 'tuber', 'tarwi': 'flower-2', 'canihua': 'sprout', 'kiwicha': 'wheat', 'oca': 'tuber', 'avena': 'wheat', 'alfalfa': 'leafy-green',
         'arroz': 'wheat', 'maiz_duro': 'popcorn', 'algodon': 'flower', 'camote': 'tuber', 'frijol': 'bean', 'cebolla': 'salad', 'yuca': 'leaf',
         'platano': 'banana', 'mango': 'mango', 'limon': 'citrus', 'palta': 'avocado', 'cafe': 'coffee', 'cacao': 'cookie', 'palma': 'tree-palm'}
NOMBRE = {
    'papa': {'es': 'papa', 'en': 'potato', 'qu_an': 'papa', 'qu_sur': 'papa', 'ay': 'ch’uqi'},
    'maiz': {'es': 'maíz amiláceo', 'en': 'Andean corn', 'qu_an': 'sara', 'qu_sur': 'sara', 'ay': 'tunqu'},
    'trigo': {'es': 'trigo', 'en': 'wheat', 'qu_an': 'trigu', 'qu_sur': 'trigu', 'ay': 'trigu'},
    'cebada': {'es': 'cebada', 'en': 'barley', 'qu_an': 'siwara', 'qu_sur': 'siwara', 'ay': 'siwara'},
    'quinua': {'es': 'quinua', 'en': 'quinoa', 'qu_an': 'kinwa', 'qu_sur': 'kinwa', 'ay': 'jupha'},
    'haba': {'es': 'haba', 'en': 'fava bean', 'qu_an': 'hawas', 'qu_sur': 'hawas', 'ay': 'jawasa'},
    'arveja': {'es': 'arveja', 'en': 'pea', 'qu_an': 'alwirhas', 'qu_sur': 'alwirhas', 'ay': 'alwirja'},
    'olluco': {'es': 'olluco', 'en': 'olluco', 'qu_an': 'ulluku', 'qu_sur': 'ulluku', 'ay': 'ulluku'},
    'tarwi': {'es': 'tarwi', 'en': 'Andean lupin (tarwi)', 'qu_an': 'tarwi', 'qu_sur': 'tarwi', 'ay': 'tawri'},
}
NOMBRE.update({
    'canihua': {'es': 'cañihua', 'en': 'cañihua', 'qu_an': 'qañiwa', 'qu_sur': 'qañiwa', 'ay': 'qañawa'},
    'kiwicha': {'es': 'kiwicha', 'en': 'amaranth (kiwicha)', 'qu_an': 'kiwicha', 'qu_sur': 'kiwicha', 'ay': 'kiwicha'},
    'oca': {'es': 'oca', 'en': 'oca', 'qu_an': 'oqa', 'qu_sur': 'uqa', 'ay': 'apiña'},
    'avena': {'es': 'avena forrajera', 'en': 'forage oats'},
    'alfalfa': {'es': 'alfalfa', 'en': 'alfalfa'},
    'arroz': {'es': 'arroz', 'en': 'rice'},
    'maiz_duro': {'es': 'maíz amarillo duro', 'en': 'yellow dent corn'},
    'algodon': {'es': 'algodón', 'en': 'cotton'},
    'camote': {'es': 'camote', 'en': 'sweet potato', 'qu_an': 'apichu', 'qu_sur': 'apichu'},
    'frijol': {'es': 'frijol', 'en': 'beans'},
    'cebolla': {'es': 'cebolla', 'en': 'onion'},
    'yuca': {'es': 'yuca', 'en': 'cassava'},
    'platano': {'es': 'plátano', 'en': 'plantain'},
    'mango': {'es': 'mango', 'en': 'mango'},
    'limon': {'es': 'limón', 'en': 'lime'},
    'palta': {'es': 'palta', 'en': 'avocado'},
    'cafe': {'es': 'café', 'en': 'coffee'},
    'cacao': {'es': 'cacao', 'en': 'cocoa'},
    'palma': {'es': 'palma aceitera', 'en': 'oil palm'},
})
# nombres en idiomas extranjeros (pt, fr, zh); los demás idiomas usan el español si no hay traducción
_EXT = {
    'papa': ('batata (batata-inglesa)', 'pomme de terre', '土豆'), 'maiz': ('milho andino', 'maïs andin', '安第斯玉米'), 'trigo': ('trigo', 'blé', '小麦'),
    'cebada': ('cevada', 'orge', '大麦'), 'quinua': ('quinoa', 'quinoa', '藜麦'), 'haba': ('fava', 'fève', '蚕豆'), 'arveja': ('ervilha', 'pois', '豌豆'),
    'olluco': ('olluco', 'ulluco', '块茎藜（ullucu）'), 'tarwi': ('tremoço andino (tarwi)', 'lupin andin (tarwi)', '安第斯羽扇豆（tarwi）'),
    'canihua': ('cañihua', 'cañihua', '小藜麦（cañihua）'), 'kiwicha': ('amaranto (kiwicha)', 'amarante (kiwicha)', '苋菜籽（kiwicha）'),
    'oca': ('oca', 'oca', '酢浆薯（oca）'), 'avena': ('aveia forrageira', 'avoine fourragère', '饲料燕麦'), 'alfalfa': ('alfafa', 'luzerne', '苜蓿'),
    'arroz': ('arroz', 'riz', '水稻'), 'maiz_duro': ('milho amarelo duro', 'maïs jaune dur', '黄玉米'), 'algodon': ('algodão', 'coton', '棉花'),
    'camote': ('batata-doce', 'patate douce', '红薯'), 'frijol': ('feijão', 'haricot', '菜豆'), 'cebolla': ('cebola', 'oignon', '洋葱'),
    'yuca': ('mandioca', 'manioc', '木薯'), 'platano': ('banana-da-terra', 'banane plantain', '大蕉'), 'mango': ('manga', 'mangue', '芒果'),
    'limon': ('limão', 'citron vert', '青柠'), 'palta': ('abacate', 'avocat', '牛油果'), 'cafe': ('café', 'café', '咖啡'),
    'cacao': ('cacau', 'cacao', '可可'), 'palma': ('palma-de-óleo', 'palmier à huile', '油棕'),
}
NOMBRE['papa']['es'] = 'papa'
for _k, (_pt, _fr, _zh) in _EXT.items():
    NOMBRE[_k].update({'pt': _pt, 'fr': _fr, 'zh': _zh})
NOMBRE['papa']['pt'] = 'batata'                     # en Brasil «batata» es la papa; «batata-doce» es el camote
MESES = {'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'set', 'oct', 'nov', 'dic'],
         'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
         'pt': ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'],
         'fr': ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'],
         'zh': ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']}


def _leer():
    filas = []
    with open(DATOS, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            filas.append({'id': r['id'], 'rend': float(r['rend_kg_ha']), 'pmin': float(r['precio_min']),
                          'pmax': float(r['precio_max']), 'costo': float(r['costo_ha']), 'alt_min': float(r['alt_min']),
                          'alt_max': float(r['alt_max']), 'siembra': [int(m) for m in r['siembra'].split('-')],
                          'meses_cosecha': int(r['meses_cosecha']), 'helada': r['helada'], 'mercado': r['mercado'],
                          'zonas': set(r['zonas'].split('|')), 'perenne': int(r['perenne_anios'])})
    return filas


CULTIVOS = _leer()
POR_ID = {c['id']: c for c in CULTIVOS}


def nombre(cid, lang='es'):
    return NOMBRE[cid].get(lang) or NOMBRE[cid]['es']


def mes_txt(m, lang='es'):
    return (MESES.get(lang) or MESES['es'])[(m - 1) % 12]


def meses_txt(ms, lang='es'):
    """[9, 10, 11, 12] -> 'set–dic' (meses seguidos) o 'dic, ene' si son pocos."""
    return f'{mes_txt(ms[0], lang)}–{mes_txt(ms[-1], lang)}' if len(ms) > 2 else ', '.join(mes_txt(m, lang) for m in ms)


def soles(x):
    """S/ 1,234 (como se escribe en el Perú; con signo menos si es pérdida)."""
    s = f'{abs(x):,.0f}'
    return f'-S/ {s}' if x < 0 else f'S/ {s}'


def _epoca(c, mes):
    if mes in c['siembra']:
        return 'ahora', 0
    faltan = min((m - mes) % 12 for m in c['siembra'])
    return ('pronto' if faltan <= 2 else 'despues'), faltan


def _proximo_mes(c, mes):
    return min(c['siembra'], key=lambda m: (m - mes) % 12)


def recomendar(altitud, hectareas, mes, helada=None, lang='es', zonas=None):
    """
    altitud   : m de la celda del agricultor (relieve del modelo)
    hectareas : terreno que va a sembrar
    mes       : mes actual (1-12), hora de Lima
    helada    : resumen de las próximas noches del modelo (riesgo.resumen_helada), para decir si conviene esperar
    zonas     : zonas agroecológicas del distrito (peru.zonas): costa, valle, selva, sierra. Sin zonas se usa solo la altitud (sierra).
    Devuelve lo que muestra la pantalla "Siembra" y el contexto que usa Kusi.
    """
    ha = max(0.1, min(float(hectareas), 200.0))
    hel = (helada or [{}])[0]
    hiela = hel.get('nivel') in ('Helada probable', 'Posible helada')
    aptos, no_aptos = [], []
    # Para cada cultivo: ganancia = rendimiento x precio - costo, en un año de precio bajo y en uno de precio alto
    for c in CULTIVOS:
        if not (c['alt_min'] - TOLERANCIA_ALT <= altitud <= c['alt_max'] + TOLERANCIA_ALT) or (zonas and not (c['zonas'] & zonas)):
            no_aptos.append({'id': c['id'], 'nombre': nombre(c['id'], lang), 'icono': ICONO[c['id']],
                             'motivo': 'alto' if altitud > c['alt_max'] else 'bajo' if altitud < c['alt_min'] else 'zona'})
            continue
        g_min = (c['rend'] * c['pmin'] - c['costo']) * ha
        g_max = (c['rend'] * c['pmax'] - c['costo']) * ha
        epoca, faltan = _epoca(c, mes)
        sembrar = mes if epoca == 'ahora' else _proximo_mes(c, mes)
        clima = ('esperar' if hiela and c['helada'] in ('sensible', 'media') else 'tolera' if hiela else 'ok') if epoca == 'ahora' else None
        aptos.append({
            'id': c['id'], 'nombre': nombre(c['id'], lang), 'icono': ICONO[c['id']],
            'g_min': round(g_min), 'g_max': round(g_max), 'g_med': round((g_min + g_max) / 2),
            'puntaje': (g_min + (g_min + g_max) / 2) / 2,      # pesa más el año malo: el agricultor pequeño no puede perder
            'g_min_txt': soles(g_min), 'g_max_txt': soles(g_max),
            'precio': f"S/ {c['pmin']:.2f}–{c['pmax']:.2f}", 'pmin': c['pmin'], 'pmax': c['pmax'],
            'costo_txt': soles(c['costo'] * ha), 'kg': round(c['rend'] * ha),
            'siembra': c['siembra'], 'siembra_txt': meses_txt(c['siembra'], lang), 'epoca': epoca, 'faltan': faltan,
            'cosecha_txt': t('s_desde_anio', lang, n=c['perenne']) if c['perenne'] else mes_txt(sembrar + c['meses_cosecha'], lang),
            'perenne': c['perenne'], 'clima': clima,
            'mercado': c['mercado'], 'helada': c['helada'],
        })
    aptos.sort(key=lambda x: -x['puntaje'])
    # Se recomienda primero lo que se cosecha en una campaña; los frutales y el café (años sin ingreso) van como inversión a largo plazo
    anuales = [x for x in aptos if not x['perenne']] or aptos
    ahora = [x for x in anuales if x['epoca'] == 'ahora']
    top = ahora[0] if ahora else (anuales[0] if anuales else None)
    luego = next((x for x in anuales if x['epoca'] != 'ahora'), None)
    largo = next((x for x in aptos if x['perenne'] and x['g_med'] > (top['g_med'] if top else 0)), None)
    if luego and top and luego['puntaje'] <= top['puntaje']:
        luego = None                                    # solo se sugiere esperar si de verdad conviene más

    ha_txt = f'{ha:g} ha'
    resumen = None
    if top:
        lineas = [t('s_conviene', lang, cultivo=top['nombre']),
                  t('s_ganarias', lang, ha=ha_txt, a=top['g_min_txt'], b=top['g_max_txt']) if top['g_min'] >= 0
                  else t('s_ganarias_riesgo', lang, ha=ha_txt, a=soles(-top['g_min']), b=top['g_max_txt'])]
        if top['epoca'] == 'ahora':
            lineas.append(t('s_epoca_ahora', lang, meses=top['siembra_txt']))
            lineas.append(t({'esperar': 's_clima_esperar', 'tolera': 's_clima_tolera', 'ok': 's_clima_ok'}[top['clima']], lang))
        else:
            lineas.append(t('s_epoca_prox', lang, meses=top['siembra_txt']))
        resumen = {'titulo': lineas[0], 'lineas': lineas[1:], 'icono': top['icono'], 'id': top['id'],
                   'exp': 'aviso' if top['clima'] == 'esperar' else 'celebrando' if top['g_min'] >= 0 else 'explicando'}
        if luego:
            resumen['luego'] = t('s_mejor_luego', lang, cultivo=luego['nombre'], meses=luego['siembra_txt'])
        if largo and largo is not top:
            resumen['largo'] = t('s_largo_plazo', lang, cultivo=largo['nombre'], n=largo['perenne'])
    return {'altitud': round(altitud), 'ha': ha, 'ha_txt': ha_txt, 'mes': mes, 'mes_txt': mes_txt(mes, lang),
            'helada': {'nivel': hel.get('nivel'), 'tmin': round(hel['tmin'], 1) if 'tmin' in hel else None},
            'resumen': resumen, 'cultivos': aptos, 'no_aptos': no_aptos,
            'no_aptos_txt': t('s_no_aptos', lang, m=round(altitud), lista=', '.join(x['nombre'] for x in no_aptos[:7]) + (f' (+{len(no_aptos) - 7})' if len(no_aptos) > 7 else '')) if no_aptos else ''}


def contexto_ia(r):
    """Resumen corto de la recomendación para que Kusi (Claude) lo explique sin inventar cifras."""
    return {
        'altitud_m': r['altitud'], 'hectareas': r['ha'], 'mes_actual': r['mes_txt'], 'helada_proxima_noche': r['helada'],
        'cultivos_ordenados_por_ganancia_media': [
            {'cultivo': x['nombre'], 'ganancia_anio_precio_bajo': x['g_min_txt'], 'ganancia_anio_precio_alto': x['g_max_txt'],
             'precio_productor_soles_kg': x['precio'], 'costo_total': x['costo_txt'], 'siembra': x['siembra_txt'],
             'es_epoca_de_siembra': x['epoca'] == 'ahora', 'cosecha': x['cosecha_txt'], 'nota_mercado': x['mercado'],
             'frutal_o_perenne_anios_sin_cosecha': x['perenne'] or None,
             'clima_para_sembrar_hoy': x['clima']} for x in r['cultivos'][:5]],
        'zona': r.get('zona'),
        'no_se_dan_a_esta_altura_o_zona': [x['nombre'] for x in r['no_aptos']],
        'aviso': 'Valores de referencia (MIDAGRI y fuentes regionales), no el precio del día.',
    }
