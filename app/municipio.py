"""Herramientas del municipio: aviso listo para WhatsApp y radio, boletín en PDF de una página y exportación a Excel."""
import io
from pathlib import Path

from textos import t

APP_DIR = Path(__file__).resolve().parent


def _lista(nombres, lang, n=12):
    y = ' and ' if lang == 'en' else ' y '
    mas = f"{' and ' if lang == 'en' else ' y '}{len(nombres) - n} {'more' if lang == 'en' else 'más'}" if len(nombres) > n else ''
    return ', '.join(nombres[:n]) + mas


def aviso(d, tema, umbral, lang):
    """Arma los distritos a avisar y los textos (WhatsApp y radio). d = resultado de vistas.pueblos."""
    if tema == 'quema':
        sel = [f for f in d['filas'] if f['niv_f'] >= 3]
    else:
        tema = 'helada'
        sel = [f for f in d['filas'] if f['tmin'] is not None and f['tmin'] <= umbral]
    nombres = [f['nombre'] for f in sel]
    if not nombres:
        return {'tema': tema, 'distritos': [], 'whatsapp': '', 'radio': ''}
    lista = _lista(nombres, lang)
    return {'tema': tema, 'distritos': nombres, 'whatsapp': t(f'av_msg_{tema}', lang, lista=lista, pie=t('wa_pie_gen' if d.get('general') else 'wa_pie', lang)),
            'radio': t(f'av_radio_{tema}', lang, lista=lista)}


def excel(d, hist, lang):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook(); ws = wb.active; ws.title = t('mu_distritos', lang)[:30]
    cab = [t('bo_tabla', lang), 'Provincia' if lang != 'en' else 'Province', 'Altitud (m)' if lang != 'en' else 'Altitude (m)', t('bo_col_min', lang),
           t('bo_col_hel', lang), t('bo_col_fue', lang), 'Evitar quemar' if lang != 'en' else 'Avoid burning']
    ws.append(cab)
    for f in d['filas']:
        ws.append([f['nombre'], f['prov'], f['alt'], f['tmin'], f['helada'], f['fuego'], f['evitar']])
    azul = PatternFill('solid', fgColor='063653')
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = azul; c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for col, w in zip('ABCDEFG', (28, 30, 12, 12, 18, 14, 22)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = 'A2'
    for r, f in enumerate(d['filas'], start=2):
        for col, key in (('E', 'helada_color'), ('F', 'fuego_color')):
            ws[f'{col}{r}'].fill = PatternFill('solid', fgColor=f[key].lstrip('#')); ws[f'{col}{r}'].font = Font(bold=True, color='FFFFFF')
    h = wb.create_sheet(t('mu_historial', lang))
    h.append([t('bo_tabla', lang), t('mu_hist_helada', lang), t('mu_hist_fuego', lang), f"{t('bo_col_min', lang)}"])
    for f in hist['filas']:
        h.append([f['distrito'], f['helada'], f['fuego'], f['tmin_min']])
    for c in h[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = azul
    h.column_dimensions['A'].width = 30
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def boletin_pdf(d, rango, lang):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph, Table, TableStyle
    F, FB = 'Helvetica', 'Helvetica-Bold'
    if lang == 'zh':        # el chino necesita una fuente asiática; STSong-Light viene incluida en reportlab (no hay que instalar nada)
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        carpeta = APP_DIR / 'datos' / 'fuentes'
        try:                # fuente incrustada (se ve igual en cualquier PC)
            pdfmetrics.registerFont(TTFont('SC', str(carpeta / 'NotoSansSC-Regular-subset.ttf')))
            pdfmetrics.registerFont(TTFont('SC-B', str(carpeta / 'NotoSansSC-Bold-subset.ttf')))
            F, FB = 'SC', 'SC-B'
        except Exception:   # si falta el archivo: fuente asiática estándar del lector de PDF
            from reportlab.pdfbase.cidfonts import UnicodeCIDFont
            pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light')); F = FB = 'STSong-Light'
    AZUL, MONT, ORO = colors.HexColor('#063653'), colors.HexColor('#007195'), colors.HexColor('#FFB700')
    buf = io.BytesIO(); W, H = A4
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFillColor(AZUL); c.rect(0, H - 3.4 * cm, W, 3.4 * cm, stroke=0, fill=1)
    logo = APP_DIR / 'web' / 'img' / 'waray_blanco_compacto.png'
    if logo.exists():
        c.drawImage(str(logo), 1.5 * cm, H - 2.9 * cm, height=2.2 * cm, width=2.2 * cm * 2.2, preserveAspectRatio=True, mask='auto')
    c.setFillColor(colors.white); c.setFont(FB, 20); c.drawRightString(W - 1.5 * cm, H - 1.8 * cm, t('bo_titulo', lang))
    c.setFont(F, 10.5); c.drawRightString(W - 1.5 * cm, H - 2.5 * cm, rango)
    c.setFillColor(ORO); c.rect(0, H - 3.55 * cm, W, 0.15 * cm, stroke=0, fill=1)
    st = getSampleStyleSheet()
    cuerpo = ParagraphStyle('c', parent=st['Normal'], wordWrap='CJK' if lang == 'zh' else None, fontName=F, fontSize=10.5, leading=14.5, textColor=AZUL)
    tit = ParagraphStyle('t', parent=cuerpo, fontName=FB, fontSize=12.5, leading=16, textColor=MONT, spaceBefore=6)
    y = H - 4.3 * cm

    def parrafo(txt, est):
        nonlocal y
        p = Paragraph(txt, est); w, h = p.wrap(W - 3 * cm, 100 * cm); p.drawOn(c, 1.5 * cm, y - h); y -= h + 5
    parrafo(t('bo_resumen', lang, h=d['n_helada'], f=d['n_fuego']), ParagraphStyle('r', parent=cuerpo, fontName=FB, fontSize=12, leading=16))
    parrafo(t('bo_que_hacer', lang), tit)
    parrafo('• ' + t('bo_acc_helada', lang), cuerpo); parrafo('• ' + t('bo_acc_quema', lang), cuerpo)
    y -= 6
    filas = [[t('bo_tabla', lang), t('bo_col_min', lang), t('bo_col_hel', lang), t('bo_col_fue', lang)]]
    top = d['filas'][:22]
    for f in top:
        filas.append([f['nombre'][:34], '' if f['tmin'] is None else f"{f['tmin']:.1f}", f['helada'], f['fuego']])
    tb = Table(filas, colWidths=[7.2 * cm, 2.4 * cm, 4.2 * cm, 4.2 * cm], rowHeights=0.62 * cm)
    est = [('FONT', (0, 0), (-1, -1), F, 9), ('FONT', (0, 0), (-1, 0), FB, 9.5), ('BACKGROUND', (0, 0), (-1, 0), AZUL),
           ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('TEXTCOLOR', (0, 1), (-1, -1), AZUL), ('ALIGN', (1, 0), (1, -1), 'CENTER'),
           ('ALIGN', (2, 0), (3, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 0.25, colors.HexColor('#cfd8dc')),
           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f4f8fa')])]
    for r, f in enumerate(top, start=1):
        for col, key in ((2, 'helada_color'), (3, 'fuego_color')):
            est += [('BACKGROUND', (col, r), (col, r), colors.HexColor(f[key])), ('TEXTCOLOR', (col, r), (col, r), colors.white),
                    ('FONT', (col, r), (col, r), FB, 8.5)]
    tb.setStyle(TableStyle(est)); w, h = tb.wrap(W, H)
    tb.drawOn(c, 1.5 * cm, y - h)
    c.setFillColor(colors.HexColor('#546e7a')); c.setFont(F, 8)
    pie = Paragraph(t('bo_pie_gen' if d.get('general') else 'bo_pie', lang), ParagraphStyle('p', parent=cuerpo, fontSize=8, leading=10.5, textColor=colors.HexColor('#546e7a')))
    pw, ph = pie.wrap(W - 3 * cm, 3 * cm); pie.drawOn(c, 1.5 * cm, 1.2 * cm)
    c.showPage(); c.save()
    return buf.getvalue()
