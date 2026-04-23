import io
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, Image, PageBreak,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# ── Paleta ────────────────────────────────────────────────────────
ORANGE = colors.HexColor('#E87432')
LIGHT_GRAY = colors.HexColor('#EFEFEF')
MED_GRAY = colors.HexColor('#CCCCCC')
BLACK = colors.black
WHITE = colors.white

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm
CW = PAGE_W - 2 * MARGIN  # ≈ 165 mm


# ── Helpers ───────────────────────────────────────────────────────

def brl(value):
    try:
        v = float(value or 0)
        s = f'{abs(v):,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
        return f'R$ {s}'
    except Exception:
        return 'R$ 0,00'


def fmt_date(d):
    if not d:
        return ''
    if hasattr(d, 'strftime'):
        return d.strftime('%d/%m/%Y')
    s = str(d)
    return s[:10] if len(s) >= 10 else s


def ps(name, **kw):
    return ParagraphStyle(name, **kw)


def section_header(text, width=None):
    w = width or CW
    p = Paragraph(f'<b>{text}</b>', ps('sh', fontSize=9, fontName='Helvetica-Bold',
                                        alignment=TA_CENTER))
    t = Table([[p]], colWidths=[w])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_GRAY),
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return t


# ── Main generator ────────────────────────────────────────────────

def generate_nota_pdf(nota_data, company_cfg, payment_cfg):
    """
    Generate the nota de débito PDF and return bytes.

    nota_data keys:
        project_num, nota_number, issue_date,
        client (dict: RAZÃO SOCIAL, CNPJ, ENDEREÇO),
        expenses (DataFrame)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=MARGIN,
    )

    expenses = nota_data['expenses']
    client = nota_data['client']

    # ── Totals by category ────────────────────────────────────────
    from config import EXPENSE_CATEGORIES
    cat_totals = {c: 0.0 for c in EXPENSE_CATEGORIES}

    for _, row in expenses.iterrows():
        tipo = str(row.get('TIPO DE DESPESA') or '').strip()
        valor = float(row.get('VALOR') or 0)
        if tipo in cat_totals:
            cat_totals[tipo] += valor
        else:
            cat_totals[EXPENSE_CATEGORIES[-1]] += valor

    grand_total = sum(cat_totals.values())

    # ── Derived fields ────────────────────────────────────────────
    tecnicos = sorted({
        str(r.get('TÉCNICO') or '').strip()
        for _, r in expenses.iterrows()
        if str(r.get('TÉCNICO') or '').strip()
    })
    localidades = sorted({
        str(r.get('LOCALIDADE') or '').strip()
        for _, r in expenses.iterrows()
        if str(r.get('LOCALIDADE') or '').strip()
    })

    periodo = ''
    if 'DATA' in expenses.columns:
        import pandas as pd
        dates = pd.to_datetime(expenses['DATA'], dayfirst=True, errors='coerce').dropna()
        if len(dates):
            mn, mx = dates.min(), dates.max()
            if mn.month == mx.month and mn.year == mx.year:
                periodo = f'{mn.month:02d}/{mn.year}'
            else:
                periodo = f'{mn.strftime("%m/%Y")} a {mx.strftime("%m/%Y")}'

    # ── Style shortcuts ───────────────────────────────────────────
    s8 = ps('s8', fontSize=8, fontName='Helvetica', leading=10)
    s8b = ps('s8b', fontSize=8, fontName='Helvetica-Bold', leading=10)
    s7 = ps('s7', fontSize=7, fontName='Helvetica', leading=9)
    s7r = ps('s7r', fontSize=7, fontName='Helvetica', leading=9, alignment=TA_RIGHT)
    s7c = ps('s7c', fontSize=7, fontName='Helvetica', leading=9, alignment=TA_CENTER)
    lbl = ps('lbl', fontSize=8, fontName='Helvetica-Bold', leading=10)

    def hdr_cell(text):
        return Paragraph(f'<b>{text}</b>', ps('hc', fontSize=8, fontName='Helvetica-Bold',
                                               leading=10, alignment=TA_CENTER))

    story = []

    # ════════════════════════════════════════════════════════════
    # PÁGINA 1 — CAPA
    # ════════════════════════════════════════════════════════════

    # ── Header: logo + dados da empresa | caixa nota de débito ───
    logo_path = company_cfg.get('LOGO_PATH', '')
    if logo_path and os.path.exists(logo_path):
        logo_cell = Image(logo_path, width=28 * mm, height=18 * mm)
    else:
        logo_cell = Paragraph(
            '<b>APSIS</b>',
            ps('logo', fontSize=22, fontName='Helvetica-Bold', textColor=ORANGE, leading=26),
        )

    left_w = CW - 50 * mm
    logo_w = 32 * mm
    text_w = left_w - logo_w

    company_text = [
        Paragraph(f'<b>{company_cfg["NAME"]}</b>',
                  ps('cn', fontSize=9, fontName='Helvetica-Bold', leading=12)),
        Paragraph(f'CNPJ: {company_cfg["CNPJ"]} | Munic: {company_cfg.get("MUNIC_CODE", "")}', s7),
        Paragraph(company_cfg['ADDRESS'], s7),
        Paragraph(f'{company_cfg["CITY_STATE"]} | Tel.: {company_cfg["PHONE"]}', s7),
    ]

    inner_left = Table([[logo_cell, company_text]], colWidths=[logo_w, text_w])
    inner_left.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    nota_box = Table(
        [
            [Paragraph('NOTA DE DÉBITO',
                       ps('nt', fontSize=10, fontName='Helvetica-Bold',
                          textColor=WHITE, alignment=TA_CENTER, leading=13))],
            [Paragraph(nota_data['nota_number'],
                       ps('nn', fontSize=10, fontName='Helvetica-Bold',
                          alignment=TA_CENTER, leading=12))],
            [Paragraph('DATA DE EMISSÃO',
                       ps('dl', fontSize=7, fontName='Helvetica-Bold',
                          alignment=TA_CENTER, leading=9))],
            [Paragraph(nota_data['issue_date'],
                       ps('dv', fontSize=8, fontName='Helvetica',
                          alignment=TA_CENTER, leading=10))],
            [Paragraph('VALOR',
                       ps('vl', fontSize=7, fontName='Helvetica-Bold',
                          alignment=TA_CENTER, leading=9))],
            [Paragraph(brl(grand_total),
                       ps('vv', fontSize=9, fontName='Helvetica-Bold',
                          alignment=TA_CENTER, leading=11))],
        ],
        colWidths=[48 * mm],
    )
    nota_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), ORANGE),
        ('BACKGROUND', (0, 2), (0, 2), LIGHT_GRAY),
        ('BACKGROUND', (0, 4), (0, 4), LIGHT_GRAY),
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    header = Table([[inner_left, nota_box]], colWidths=[left_w, 50 * mm])
    header.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    story.append(header)
    story.append(Spacer(1, 4 * mm))

    # ── TOMADOR ───────────────────────────────────────────────────
    story.append(section_header('TOMADOR'))

    col_a, col_b = 27 * mm, CW - 27 * mm
    tomador = Table(
        [
            [Paragraph('<b>Razão Social:</b>', lbl),
             Paragraph(str(client.get('RAZÃO SOCIAL') or ''), s8)],
            [Paragraph('<b>CNPJ:</b>', lbl),
             Paragraph(str(client.get('CNPJ') or ''), s8)],
            [Paragraph('<b>Endereço:</b>', lbl),
             Paragraph(str(client.get('ENDEREÇO') or ''), s8)],
        ],
        colWidths=[col_a, col_b],
    )
    tomador.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story += [tomador, Spacer(1, 3 * mm)]

    # ── RELATÓRIO DE DESPESAS ─────────────────────────────────────
    story.append(section_header('RELATÓRIO DE DESPESAS'))

    half = CW / 2
    rel = Table(
        [
            [Paragraph('<b>Projeto:</b>', lbl),
             Paragraph(str(nota_data['project_num']), s8),
             Paragraph('', s8),
             Paragraph('', s8)],
            [Paragraph('<b>Técnico(s):</b>', lbl),
             Paragraph(', '.join(tecnicos), s8),
             Paragraph('', s8),
             Paragraph('', s8)],
            [Paragraph('<b>Localidade:</b>', lbl),
             Paragraph(', '.join(localidades), s8),
             Paragraph('<b>Período:</b>', lbl),
             Paragraph(periodo, s8)],
        ],
        colWidths=[27 * mm, half - 27 * mm, 22 * mm, half - 22 * mm],
    )
    rel.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('SPAN', (1, 0), (3, 0)),
        ('SPAN', (1, 1), (3, 1)),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story += [rel, Spacer(1, 3 * mm)]

    # ── RESUMO DAS DESPESAS ───────────────────────────────────────
    story.append(section_header('RESUMO DAS DESPESAS'))

    resumo_rows = []
    for cat in EXPENSE_CATEGORIES:
        resumo_rows.append([
            Paragraph(cat, s8),
            Paragraph(brl(cat_totals[cat]),
                      ps('rv', fontSize=8, fontName='Helvetica',
                         alignment=TA_RIGHT, leading=10)),
        ])
    resumo_rows.append([
        Paragraph('<b>TOTAL</b>', s8b),
        Paragraph(brl(grand_total),
                  ps('rtv', fontSize=8, fontName='Helvetica-Bold',
                     alignment=TA_RIGHT, leading=10)),
    ])

    rw = CW / 2
    resumo = Table(resumo_rows, colWidths=[rw, rw])
    n_res = len(resumo_rows)
    resumo.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('LINEABOVE', (0, n_res - 1), (-1, n_res - 1), 0.8, BLACK),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story += [resumo, Spacer(1, 3 * mm)]

    # ── DADOS PARA PAGAMENTO ──────────────────────────────────────
    story.append(section_header('DADOS PARA PAGAMENTO'))

    pay = payment_cfg
    payment = Table(
        [
            [Paragraph(f'<b>{pay["BANK_NAME"]}:</b>', lbl),
             Paragraph(pay.get('BANK_CODE', ''), s8)],
            [Paragraph('<b>Agência:</b>', lbl),
             Paragraph(pay.get('AGENCY', ''), s8)],
            [Paragraph('<b>Conta Corrente:</b>', lbl),
             Paragraph(pay.get('ACCOUNT', ''), s8)],
            [Paragraph('<b>Chave PIX:</b>', lbl),
             Paragraph(pay.get('PIX_KEY', ''), s8)],
        ],
        colWidths=[35 * mm, CW - 35 * mm],
    )
    payment.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story += [payment]

    # ════════════════════════════════════════════════════════════
    # PÁGINA 2 — DETALHAMENTO DAS DESPESAS
    # ════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(section_header('DETALHAMENTO DAS DESPESAS'))
    story.append(Spacer(1, 2 * mm))

    # Widths: DATA | TIPO DE DESPESA | DESCRIÇÃO | VALOR
    d_w = [25 * mm, 38 * mm, CW - 25 * mm - 38 * mm - 32 * mm, 32 * mm]

    detail_rows = [[
        hdr_cell('DATA'),
        hdr_cell('DESPESA'),
        hdr_cell('HISTÓRICO'),
        hdr_cell('VALOR'),
    ]]

    running_total = 0.0
    for _, row in expenses.iterrows():
        v = float(row.get('VALOR') or 0)
        running_total += v
        detail_rows.append([
            Paragraph(fmt_date(row.get('DATA')), s7),
            Paragraph(str(row.get('TIPO DE DESPESA') or ''), s7),
            Paragraph(str(row.get('DESCRIÇÃO') or ''), s7),
            Paragraph(brl(v), s7r),
        ])

    # Total row
    detail_rows.append([
        Paragraph('', s7),
        Paragraph('', s7),
        Paragraph('<b>TOTAL</b>', ps('dt', fontSize=8, fontName='Helvetica-Bold',
                                     alignment=TA_RIGHT, leading=10)),
        Paragraph(brl(running_total),
                  ps('dtv', fontSize=8, fontName='Helvetica-Bold',
                     alignment=TA_RIGHT, leading=10)),
    ])

    n_det = len(detail_rows)
    detail = Table(detail_rows, colWidths=d_w, repeatRows=1)
    detail.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), LIGHT_GRAY),
        ('BOX', (0, 0), (-1, -1), 0.5, MED_GRAY),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, MED_GRAY),
        ('LINEABOVE', (0, n_det - 1), (-1, n_det - 1), 0.8, BLACK),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(detail)

    doc.build(story)
    return buffer.getvalue()
