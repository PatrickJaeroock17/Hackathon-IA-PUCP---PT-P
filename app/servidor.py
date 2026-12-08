"""
Servidor de WARAY: sirve la app web (app/web) y una API con el modelo de downscaling.

    python app/servidor.py            ->  abre http://localhost:8000 (en el celular: la IP de tu computadora, o despliega con https)

API:
    GET  /api/estado                      fuente del pronóstico, idiomas, pueblos, rutas, si Kusi tiene IA
    GET  /api/textos?lang=                textos de la interfaz en el idioma pedido
    GET  /api/punto?lat=&lon=&perfil=&lang=[&nombre=]   alertas, plan de Kusi, tarjetas y próximas horas en tu punto
    GET  /api/rutas?lang=  |  /api/pueblos?lang=
    GET  /api/mapa_meta?lang=  |  /api/mapa.png?capa=fuego|helada|viento&k=[&gruesa=1]
    POST /api/kusi   {pregunta, lang, lat, lon, perfil, nombre, historial}
    POST /api/fecha  {desde: 'AAAA-MM-DD' | null}   repetir una fecha pasada con el GFS histórico
    GET  /api/siembra?lat=&lon=&ha=&lang=  qué sembrar, cuánto ganar y cuándo (altitud + mercado + calendario + helada del modelo)
    GET  /api/ofertas?lang=[&cultivo=&lat=&lon=]       cosechas a la venta (por tonelada)
    POST /api/ofertas {cultivo | 'otro'+otro, toneladas, precio_kg, lugar, lat, lon, nombre, whatsapp, nota, foto?}  -> {oferta, llave}
    GET  /api/ofertas/{id}/foto           foto de la oferta (JPEG reducido)
    POST /api/ofertas/quitar {id, llave}
"""
import os
import sys
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))


def _cargar_env(ruta=APP_DIR / '.env'):
    """Lee app/.env (ANTHROPIC_API_KEY=...) si existe. Ese archivo no se sube a GitHub (.gitignore)."""
    if ruta.exists():
        for linea in ruta.read_text(encoding='utf-8').splitlines():
            linea = linea.strip()
            if linea and not linea.startswith('#') and '=' in linea:
                k, v = linea.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_cargar_env()
from modelo_final import DownscalerFinal   # noqa: E402   el modelo del mejor envío de Kaggle
import economia as E                 # noqa: E402
import kusi as K                     # noqa: E402
import mercado as MK                 # noqa: E402
import peru                          # noqa: E402
import turismo as TU                 # noqa: E402
import campo as CA                   # noqa: E402
import municipio as MU               # noqa: E402
import riesgo as R                   # noqa: E402
import vistas as V                   # noqa: E402
from textos import T, IDIOMAS, GRUPOS_IDIOMAS, IDIOMAS_PRONTO, LENGUAS_ORIGINARIAS, t     # noqa: E402

app = FastAPI(title='WARAY · Pronóstico y prevención climática')
app.add_middleware(GZipMiddleware, minimum_size=1000)      # menos datos móviles en la sierra
P = V.Pronostico(DownscalerFinal())        # el pronóstico se calcula en segundo plano (ver vistas.Pronostico)
ESTADO = {'desde': None}


def pron():
    return P.actualizar(ESTADO['desde'])


@app.get('/api/estado')
def estado():
    p = pron()
    return {'fuente': p.fuente, 'desde': f'{p.HL[0]:%d/%m/%Y %H:%M}', 'hasta': f'{p.HL[-1]:%d/%m/%Y %H:%M}',
            'idiomas': IDIOMAS, 'grupos_idiomas': GRUPOS_IDIOMAS, 'idiomas_pronto': IDIOMAS_PRONTO, 'originarias': sorted(LENGUAS_ORIGINARIAS), 'ia': K.ia_disponible(),
            'pueblos': [{'nombre': n, 'lat': a, 'lon': b} for n, (a, b) in R.PUEBLOS.items()],
            'lugares': peru.lista(R.PUEBLOS),
            'rutas': TU.todas(),
            'bbox': [float(P.static['wrf_lats'].min()), float(P.static['wrf_lons'].min()),
                     float(P.static['wrf_lats'].max()), float(P.static['wrf_lons'].max())]}


@app.get('/api/buscar')
def api_buscar(q: str = ''):
    """Busca entre los lugares guía y los 1 874 distritos del Perú. `modelo` = cae dentro del mapa de 3 km con IA."""
    p = pron()
    res = peru.buscar(q, R.PUEBLOS)
    for r in res:
        r['modelo'] = bool(p.dentro(r['lat'], r['lon']))
    return {'resultados': res}


@app.get('/api/textos')
def textos(lang: str = 'es'):
    return {k: t(k, lang) for k in T}


@app.get('/api/punto')
def api_punto(lat: float, lon: float, perfil: str = 'agri', lang: str = 'es', nombre: str | None = None):
    p = pron()
    if not p.dentro(lat, lon) and not peru.en_peru(lat, lon):
        return JSONResponse({'fuera': True, 'mensaje': t('gps_fuera', lang)}, status_code=400)
    try:
        d = V.punto(p, lat, lon, perfil, lang, nombre)
    except RuntimeError:         # lugar fuera del modelo y sin red para bajar el pronóstico general
        return JSONResponse({'error': t('err_sin_general', lang)}, status_code=502)
    d.pop('_ctx')
    return d


@app.get('/api/turismo')
def api_turismo(ruta: str = '', lang: str = 'es', lat: float | None = None, lon: float | None = None, nombre: str = ''):
    """Plan de caminata: nevado, fotos, lluvia, hora límite de regreso, qué llevar, comer y emergencia."""
    d = TU.plan(pron(), ruta or nombre, lang, lat, lon)
    return d if d else JSONResponse({'error': 'ruta desconocida'}, status_code=404)


@app.get('/api/rutas')
def api_rutas(lang: str = 'es', lat: float | None = None, lon: float | None = None, n: int | None = None):
    return V.rutas(pron(), lang, lat, lon, n)


def _pueblos(lang, lat, lon):
    try:
        return V.pueblos(pron(), lang, lat, lon)
    except RuntimeError:
        raise HTTPException(502, t('err_sin_general', lang))


@app.get('/api/pueblos')
def api_pueblos(lang: str = 'es', lat: float | None = None, lon: float | None = None):
    return _pueblos(lang, lat, lon)


@app.get('/api/aviso')
def api_aviso(tema: str = 'helada', umbral: float = 0.0, lang: str = 'es', lat: float | None = None, lon: float | None = None):
    """Aviso listo para WhatsApp y para radio/altavoz con los distritos que llegan al umbral."""
    return MU.aviso(_pueblos(lang, lat, lon), tema, umbral, lang)


@app.get('/api/boletin.pdf')
def api_boletin(lang: str = 'es', lat: float | None = None, lon: float | None = None):
    p = pron()
    try:
        pdf = MU.boletin_pdf(_pueblos(lang, lat, lon), f'{p.HL[0]:%d/%m/%Y} – {p.HL[-1]:%d/%m/%Y}', lang)
    except ImportError as e:      # falta reportlab: se dice qué instalar en vez de un error 500 mudo
        raise HTTPException(503, f'Falta instalar {e.name}. Ejecuta: pip install reportlab openpyxl  (o vuelve a correr instalar.bat) y reinicia la app.')
    return Response(pdf, media_type='application/pdf', headers={'Content-Disposition': 'inline; filename="WARAY_boletin.pdf"'})


@app.get('/api/municipio.xlsx')
def api_excel(lang: str = 'es', lat: float | None = None, lon: float | None = None):
    try:
        x = MU.excel(_pueblos(lang, lat, lon), CA.historial(30), lang)
    except ImportError as e:
        raise HTTPException(503, f'Falta instalar {e.name}. Ejecuta: pip install reportlab openpyxl  (o vuelve a correr instalar.bat) y reinicia la app.')
    return Response(x, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    headers={'Content-Disposition': 'attachment; filename="WARAY_distritos.xlsx"'})


@app.get('/api/historial')
def api_historial(dias: int = 30):
    return CA.historial(max(1, min(dias, 365)))


@app.post('/api/reportes')
def api_reportar(datos: dict = Body(...)):
    lang = datos.get('lang', 'es')
    try:
        lat, lon = float(datos['lat']), float(datos['lon'])
    except (KeyError, TypeError, ValueError):
        return JSONResponse({'error': 'ubicación inválida'}, status_code=400)
    if not peru.en_peru(lat, lon):
        return JSONResponse({'error': t('gps_fuera', lang)}, status_code=400)
    ok, dist = CA.reportar(lat, lon, bool(datos.get('helo')), datos.get('cliente'))
    return {'ok': ok, 'distrito': dist, 'mensaje': t('rep_gracias' if ok else 'rep_ya', lang)}


@app.get('/api/reportes')
def api_reportes():
    return CA.resumen_reportes(3)


@app.get('/api/mapa_meta')
def api_mapa_meta(lang: str = 'es'):
    return V.mapa_meta(pron(), lang)


@app.get('/api/mapa.png')
def api_mapa(capa: str = 'fuego', k: int = 0, gruesa: int = 0):
    return Response(V.mapa_png(pron(), capa, k, gruesa=bool(gruesa)), media_type='image/png', headers={'Cache-Control': 'max-age=600'})


@app.post('/api/kusi')
def api_kusi(datos: dict = Body(...)):
    p = pron()
    lang = datos.get('lang', 'es')
    lat, lon = float(datos.get('lat', -9.282)), float(datos.get('lon', -77.646))
    ctx = V.punto(p, lat, lon, datos.get('perfil', 'agri'), lang, datos.get('nombre'))['_ctx']
    if datos.get('perfil', 'agri') != 'tur':
        r = E.recomendar(ctx['altitud'], float(datos.get('ha') or 1), p.HL[0].month, ctx.get('helada'), lang)
        ctx['siembra'], ctx['siembra_resumen'] = E.contexto_ia(r), r['resumen']
        ctx['mercado'] = {'ofertas_publicadas': len([o for o in MK.listar(lang) if not o['ejemplo']])}
    texto, exp, modo = K.responder(str(datos.get('pregunta', ''))[:500], ctx, lang, datos.get('historial', [])[-8:])
    return {'texto': texto, 'exp': exp, 'avatar': f'/static/kusi/{K.avatar(exp)}', 'modo': modo}


@app.post('/api/fecha')
def api_fecha(datos: dict = Body(...)):
    ESTADO['desde'] = datos.get('desde') or None
    try:
        p = pron()
    except Exception as e:
        ESTADO['desde'] = None
        return JSONResponse({'error': f'No se pudo descargar el GFS histórico ({type(e).__name__}).'}, status_code=502)
    return {'fuente': p.fuente, 'desde': f'{p.HL[0]:%d/%m/%Y %H:%M}'}


@app.get('/api/siembra')
def api_siembra(lat: float, lon: float, ha: float = 1.0, lang: str = 'es'):
    p = pron()
    if p.dentro(lat, lon):
        i, j, df = p.serie(lat, lon)
        alt, lugar, general = float(p.static['dem'][i, j]), V.mas_cercano(lat, lon, R.PUEBLOS)[0], False
    elif peru.en_peru(lat, lon):
        try:
            df, alt = V.serie_general(lat, lon)
        except RuntimeError:
            return JSONResponse({'error': t('err_sin_general', lang)}, status_code=502)
        lugar, general = peru.mas_cercano(lat, lon)[0], True
    else:
        return JSONResponse({'fuera': True, 'mensaje': t('gps_fuera', lang)}, status_code=400)
    zona, zonas = peru.zonas(lat, lon, alt)
    dist = peru.distrito_cercano(lat, lon)
    r = E.recomendar(alt, ha, p.HL[0].month, R.resumen_helada(df), lang, zonas)
    r['lugar'], r['general'] = lugar, general
    r['zona'], r['zona_txt'] = zona, t('z_' + zona, lang)
    r['donde'] = f"{dist['nombre']} · {dist['prov']}, {dist['dep']}"
    return r


@app.get('/api/ofertas')
def api_ofertas(lang: str = 'es', cultivo: str | None = None, lat: float | None = None, lon: float | None = None):
    return {'ofertas': MK.listar(lang, cultivo or None, lat, lon),
            'cultivos': [{'id': c['id'], 'nombre': E.nombre(c['id'], lang), 'icono': E.ICONO[c['id']],
                          'ref': f"S/ {c['pmin']:.2f}–{c['pmax']:.2f}"} for c in E.CULTIVOS]
                         + [{'id': MK.OTRO, 'nombre': t('v_otro', lang), 'icono': 'pencil', 'ref': ''}]}


@app.post('/api/ofertas')
def api_publicar(datos: dict = Body(...)):
    lang = datos.get('lang', 'es')
    try:
        oferta, llave = MK.publicar(datos, lang)
    except ValueError as e:
        return JSONResponse({'error': t(str(e), lang)}, status_code=400)
    return {'oferta': oferta, 'llave': llave}


@app.get('/api/ofertas/{oid}/foto')
def api_foto(oid: int):
    f = MK.ruta_foto(oid)
    if not f:
        return JSONResponse({'error': 'sin foto'}, status_code=404)
    return FileResponse(f, media_type='image/jpeg', headers={'Cache-Control': 'public, max-age=86400'})


@app.post('/api/ofertas/quitar')
def api_quitar(datos: dict = Body(...)):
    ok = MK.quitar(datos.get('id', 0), datos.get('llave', ''))
    return {'ok': ok} if ok else JSONResponse({'ok': False}, status_code=403)


app.mount('/static', StaticFiles(directory=APP_DIR / 'static'), name='static')
app.mount('/marca', StaticFiles(directory=APP_DIR / 'marca'), name='marca')
app.mount('/', StaticFiles(directory=APP_DIR / 'web', html=True), name='web')

if __name__ == '__main__':
    import uvicorn
    print('WARAY lista en http://localhost:%s' % os.environ.get('PORT', 8000))
    if '--abrir' in sys.argv:                 # iniciar.bat: abre el navegador cuando el servidor ya está listo
        import threading, webbrowser
        threading.Timer(1.5, webbrowser.open, ['http://localhost:%s' % os.environ.get('PORT', 8000)]).start()
    uvicorn.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 8000)), log_level='warning')
