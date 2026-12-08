"""
Kusi, la asistente de WARAY.

Dos modos:
  1. Sin internet ni clave (siempre disponible): entiende las preguntas frecuentes por palabras clave en los 5 idiomas
     y responde con el pronóstico real de la zona del usuario, en su idioma.
  2. Con IA (si existe la variable de entorno ANTHROPIC_API_KEY): Claude responde preguntas libres usando SOLO los datos
     del pronóstico de WARAY y contesta directamente en el idioma elegido (traducción automática).
Si el modo IA falla, Kusi vuelve al modo 1 sin que el usuario lo note.
"""
import json
import os
import unicodedata

from textos import t, nivel_txt, tramo_txt, hora_txt, fecha_txt, NOMBRE_IA

EXPRESIONES = {
    'saludo': 'Kusi_01_Saludo', 'atenta': 'Kusi_02_Atenta', 'pensando': 'Kusi_03_Pensando', 'explicando': 'Kusi_04_Explicando',
    'alerta': 'Kusi_05_Alerta', 'empatica': 'Kusi_06_Empatica', 'sorpresa': 'Kusi_07_Sorpresa', 'celebrando': 'Kusi_08_Celebrando',
    'despedida': 'Kusi_09_Despedida', 'bienvenida': 'Kusi_10_Bienvenida', 'consultando': 'Kusi_11_Consultando',
    'pronostico': 'Kusi_12_Pronostico', 'aviso': 'Kusi_13_Aviso', 'sin_conexion': 'Kusi_14_Sin_conexion', 'listo': 'Kusi_15_Listo',
}
MODELO_IA = os.environ.get('WARAY_MODELO_IA', 'claude-sonnet-5-5')


def avatar(expresion):
    """Nombre del archivo de la expresión (en app/static/kusi/)."""
    return EXPRESIONES.get(expresion, 'Kusi_12_Pronostico') + '.png'


def _norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('’', "'")


INTENCIONES = {   # palabras clave en español, inglés, quechuas y aimara (sin tildes)
    'helada': ['helad', 'hiel', 'helar', 'frio', 'escarcha', 'frost', 'freez', 'cold', 'qasa', 'chiri', 'alaa', 'juyphi', 'thaya', 'geada', 'gear', 'gelo', 'gel', 'gelee', 'froid', '霜', '冷', '冻'],
    'quema': ['quem', 'fuego', 'incendi', 'fogat', 'burn', 'fire', 'nina', 'rupa', 'kana', 'nakha', 'phichha', 'queima', 'fogo', 'incendio', 'brul', 'feu', '烧', '火'],
    'fumiga': ['fumig', 'viento', 'spray', 'wind', 'wayra', 'pestic', 'plaga', 'vento', 'pulveriz', 'traiter', 'traitement', 'pesticide', '喷', '药', '风'],
    'riego': ['rieg', 'regar', 'agua', 'seco', 'humedad', 'water', 'irrig', 'dry', 'yaku', 'parqu', 'qarpa', 'uma', 'irrigu', 'irrigation', 'arros', 'agua', 'eau', '浇', '灌', '水'],
    'ruta': ['ruta', 'laguna', 'camin', 'subir', 'trek', 'hike', 'route', 'pastoruri', 'churup', 'paron', 'llanganuco', 'chavin',
             'nanni', 'thaki', 'puri', 'sarnaq', 'rota', 'caminhad', 'itineraire', 'randonnee', 'sentier', '路线', '徒步'],
    'siembra': ['sembr', 'siembr', 'cultiv', 'plant', 'ganar', 'ganancia', 'conviene', 'vender', 'precio', 'mercado', 'crop', 'profit',
                'tarpu', 'yapuch', 'qullqi', 'chani', 'plantar', 'cultura', 'preco', 'semer', 'cultiver', 'prix', '种', '播', '价格', '赚'],
    'saludo': ['hola', 'buenos', 'buenas', 'hello', 'hi ', 'allillan', 'rimaykull', 'kamisaki', 'alli hunaq', 'ola', 'bom dia', 'bonjour', 'salut', '你好'],
    'gracias': ['gracias', 'thank', 'sulpayki', 'yusulpay', 'pachi', 'chaw', 'obrigad', 'merci', '谢谢'],
}


def intencion(texto):
    s = _norm(texto) + ' '
    puntos = {k: sum(p in s for p in v) for k, v in INTENCIONES.items()}
    mejor = max(puntos, key=puntos.get)
    return mejor if puntos[mejor] else None


# ----------------------------------------------------------------------------- respuestas con datos (sin IA)
def responder_local(pregunta, ctx, lang):
    it = intencion(pregunta)
    lugar = ctx['lugar']
    if it == 'siembra' and ctx.get('siembra_resumen'):
        r = ctx['siembra_resumen']
        return t('k_siembra_local', lang, titulo=r['titulo'], lineas=' '.join(r['lineas'])), r.get('exp', 'explicando')
    if it == 'helada' and ctx['helada']:
        h = ctx['helada'][0]
        nivel = {'Helada probable': 'hel_probable', 'Posible helada': 'hel_posible', 'Frío intenso': 'hel_frio'}.get(h['nivel'], 'hel_no')
        acc = {'hel_probable': 'hel_acc', 'hel_posible': 'hel_acc', 'hel_frio': 'hel_acc_frio'}.get(nivel, 'hel_acc_no')
        tmin, hmin = '%.1f' % h['tmin'], hora_txt(h['hora_min'], lang)
        txt = (f"**{t(nivel, lang)}** · {fecha_txt(h['noche'], lang)}\n\n"
               f"{t('hel_dato', lang, t=tmin, h=hmin)}\n\n{t(acc, lang)}")
        return txt, {'hel_probable': 'empatica', 'hel_posible': 'alerta', 'hel_frio': 'aviso'}.get(nivel, 'celebrando')
    if it == 'quema' and ctx['fuego']:
        d = ctx['fuego'][0]
        partes = [f"**{fecha_txt(d['fecha'], lang)}** · {nivel_txt(d['max_nivel'], lang)}"]
        if d['evitar']:
            partes.append(t('q_no', lang, tramo=', '.join(tramo_txt(x, lang) for x in d['evitar'])))
        else:
            partes.append(t('q_tranquilo', lang))
        if d['menor_riesgo']:
            partes.append(t('q_mejor', lang, tramo=tramo_txt(d['menor_riesgo'][0], lang)))
        partes.append(t('q_acc', lang))
        exp = 'alerta' if d['max_nivel'] in ('Muy alto', 'Extremo') else ('aviso' if d['max_nivel'] == 'Alto' else 'listo')
        return '\n\n'.join(partes), exp
    if it == 'fumiga' and ctx['fumiga']:
        d = ctx['fumiga'][0]
        partes = [f"**{fecha_txt(d['fecha'], lang)}**"]
        partes.append(t('f_ok', lang, tramo=tramo_txt(d['mejor'], lang)) if d['mejor'] else t('f_no', lang))
        if d['evitar']:
            partes.append(t('f_evitar', lang, tramo=', '.join(tramo_txt(x, lang) for x in d['evitar'])))
        partes.append(t('f_acc', lang))
        return '\n\n'.join(partes), 'explicando'
    if it == 'riego' and ctx['riego']:
        d = ctx['riego'][0]
        tit = {'alto': 'r_alto', 'moderado': 'r_moderado', 'bajo': 'r_bajo'}[d['nivel']]
        acc = {'alto': 'r_acc_alto', 'moderado': 'r_acc_mod', 'bajo': 'r_acc_bajo'}[d['nivel']]
        hr = '%.0f' % d['HR_min']
        return (f"**{t(tit, lang)}** · {fecha_txt(d['fecha'], lang)}\n\n{t('r_dato', lang, hr=hr)}\n\n"
                f"{t(acc, lang)}"), ('aviso' if d['nivel'] == 'alto' else 'explicando')
    if it == 'ruta' and ctx.get('ruta'):
        d = ctx['ruta'][0]
        tit = {'buena': 'ru_buena', 'precaucion': 'ru_prec', 'no': 'ru_no'}[d['nivel']]
        partes = [f"**{ctx.get('ruta_nombre', lugar)}** · {fecha_txt(d['fecha'], lang)}: **{t(tit, lang)}**",
                  t('ru_dato', lang, v=f"{d['viento_max']:.0f}", s=f"{d['sens_min']:.0f}")]
        if d['mejor']:
            partes.append(t('ru_mejor', lang, tramo=tramo_txt(d['mejor'], lang)))
        partes.append(t('fr_acc', lang))
        return '\n\n'.join(partes), {'buena': 'celebrando', 'precaucion': 'aviso', 'no': 'alerta'}[d['nivel']]
    if it == 'saludo':
        return f"{t('k_hola', lang)} {t('k_no_entiendo', lang)}", 'saludo'
    if it == 'gracias':
        return t('k_de_nada', lang), 'despedida'
    return t('k_no_entiendo', lang), 'pensando'


# ----------------------------------------------------------------------------- respuestas con IA (Claude)
def ia_disponible():
    if not os.environ.get('ANTHROPIC_API_KEY'):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False


def _contexto_json(ctx):
    def limpio(v):
        if isinstance(v, dict):
            return {k: limpio(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [limpio(x) for x in v]
        if hasattr(v, 'isoformat'):
            return v.isoformat()
        if hasattr(v, 'item'):
            return v.item()
        return v
    claves = ['lugar', 'perfil', 'altitud', 'helada', 'fuego', 'fumiga', 'riego', 'ruta', 'ruta_nombre', 'noche_frio', 'horas',
              'siembra', 'mercado', 'general']
    return json.dumps({k: limpio(ctx.get(k)) for k in claves if ctx.get(k) is not None}, ensure_ascii=False)


SISTEMA = """Eres Kusi, una vicuña amable que ayuda en WARAY, una app de pronóstico y prevención climática para la
el Perú: tiene un modelo propio de IA a 3 km en la Cordillera Blanca (Áncash) y un pronóstico general en el resto del país.
Tu usuario principal es el agricultor; también ayudas a turistas y municipios.
Responde SIEMPRE en {idioma}. Usa frases cortas y simples (máximo 4), con una acción concreta.
Usa SOLO los datos del pronóstico de abajo (salen del modelo de IA de WARAY a 3 km); si no están, dilo con sencillez.
Si "general" es true, el lugar está fuera de la Cordillera Blanca: el pronóstico es general (GFS, ~25 km), menos preciso en
valles y punas; dilo en una frase corta y recomienda confirmar con lo que ve en su campo.
Las horas son hora local de Lima. Nunca digas que es "seguro" quemar: habla de "menor riesgo" y recuerda cortafuego y agua.
Si preguntan qué sembrar, cuánto ganar o a cómo vender, usa SOLO los datos de "siembra" (calculados por WARAY con la altitud
de su parcela, precios al productor de referencia del MIDAGRI, costos por hectárea, calendario de Áncash y la helada que
pronostica el modelo). Da montos en soles como rango ("entre ... y ..."), di que son estimados y no el precio del día,
y si en un año de precio bajo se pierde dinero, dilo con claridad. Nunca inventes cifras ni precios.
Para vender, recuerda que en la pestaña Vender puede publicar su cosecha por tonelada y el comprador le escribe por WhatsApp.
Si la pregunta no es del clima o del campo, responde breve y vuelve a lo que sabes hacer.
Datos de la zona del usuario:
{datos}"""


def responder_ia(pregunta, ctx, lang, historial):
    import anthropic
    cliente = anthropic.Anthropic(timeout=30)
    mensajes = [{'role': m['rol'], 'content': str(m['texto'])[:1500]} for m in historial[-8:] if m.get('rol') in ('user', 'assistant')]
    while mensajes and mensajes[0]['role'] != 'user':      # la conversación debe empezar con el usuario
        mensajes.pop(0)
    mensajes.append({'role': 'user', 'content': pregunta})
    args = dict(model=MODELO_IA, max_tokens=600, messages=mensajes,
                system=SISTEMA.format(idioma=NOMBRE_IA.get(lang, 'español'), datos=_contexto_json(ctx)))
    try:   # respuestas cortas y rápidas: sin razonamiento extendido (así no se gastan los tokens antes de responder)
        r = cliente.messages.create(thinking={'type': 'between_tools'}, **args)
    except (anthropic.BadRequestError, TypeError):      # otro modelo o un SDK antiguo que no acepte esa opción
        r = cliente.messages.create(**args)
    texto = ''.join(b.text for b in r.content if getattr(b, 'type', '') == 'text').strip()
    if not texto:
        raise RuntimeError('Respuesta vacía')          # -> responder() usa el modo sin IA
    return texto


def responder(pregunta, ctx, lang, historial=()):
    """Devuelve (texto, expresión, modo)."""
    local, exp = responder_local(pregunta, ctx, lang)
    if ia_disponible():
        try:
            return responder_ia(pregunta, ctx, lang, list(historial)), (exp if exp != 'pensando' else 'explicando'), 'ia'
        except Exception:
            pass
    return local, exp, 'local'
