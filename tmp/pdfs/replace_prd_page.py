from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import re

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

pdf = Path('output/pdf/Forge-Product-Requirements-Document-v0.2.pdf')
source = Path('specs/001-forge-product-requirements/prd-v0.2.md')
sections = source.read_text(encoding='utf-8').split('<!-- page -->')
last_section = sections[-1]
original = PdfReader(BytesIO(pdf.read_bytes()))
assert len(original.pages) == 5
for name, file in [('Regular', 'segoeui.ttf'), ('Strong', 'seguisb.ttf'), ('Light', 'segoeuil.ttf')]:
    pdfmetrics.registerFont(TTFont(name, f'C:/Windows/Fonts/{file}'))
pdfmetrics.registerFontFamily('Regular', normal='Regular', bold='Strong')

INK, TEXT, GREEN, RULE = map(HexColor, ('#102722', '#203B35', '#006052', '#C8DAD2'))
def furniture(c, number):
    c.setFillColor(HexColor('#FCFDFB'))
    c.rect(0, 0, 612, 792, fill=1, stroke=0)
    c.setFillColor(INK)
    c.rect(46, 733, 25, 25, fill=1, stroke=0)
    c.setFillColor(HexColor('#DFF2EA'))
    c.setFont('Strong', 14)
    c.drawCentredString(58.5, 740, 'F')
    c.setFillColor(INK)
    c.setFont('Strong', 10)
    c.drawString(81, 742, 'FORGE')
    c.setFillColor(GREEN)
    c.drawRightString(566, 742, 'PRODUCT REQUIREMENTS  /  V0.2')
    c.setStrokeColor(RULE)
    for y in (720, 48):
        c.line(46, y, 566, y)
    c.setFont('Regular', 9)
    c.drawString(46, 29, 'December 2026  /  Internal leadership review')
    c.drawRightString(566, 29, f'{number} / 5')


page = BytesIO()
c = Canvas(page, pagesize=(612, 792))
furniture(c, 5)

def draw(value, top, size, leading, color=TEXT, weight='Regular', x=52, width=508, bullet=False):
    markup = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', escape(value))
    if bullet:
        markup = '•&nbsp;&nbsp;' + markup
    p = Paragraph(markup, ParagraphStyle('text', fontName=weight, fontSize=size,
                  leading=leading, textColor=color, leftIndent=15 if bullet else 0,
                  firstLineIndent=-15 if bullet else 0))
    _, height = p.wrap(width, 792)
    assert top + height < 728, (top, height, value)
    p.drawOn(c, x, 792 - top - height)
    return top + height

top = 90
for line in filter(str.strip, last_section.splitlines()):
    if line.startswith('## '):
        top = draw(line[3:], top, 19, 23, INK, 'Strong') + 11
    elif line.startswith('### '):
        top = draw(line[4:], top+5, 12.5, 17, GREEN, 'Strong') + 4
    elif line.startswith('- '):
        top = draw(line[2:], top, 10.5, 14, bullet=True) + 4
    elif line.startswith('**Basic'):
        c.setFillColor(HexColor('#E7F3ED'))
        c.rect(52, 792-top-80, 508, 80, fill=1, stroke=0)
        c.setFillColor(GREEN)
        c.rect(52, 792-top-80, 3, 80, fill=1, stroke=0)
        text_end = draw(line, top+9, 10.8, 15, x=64, width=484)
        assert text_end <= top+72
        top += 89
    else:
        is_source = line.startswith('Forge PRD v0.1')
        top = draw(line, top, 9.4 if is_source else 10.8, 13 if is_source else 15) + 5
c.save()

def illustrated_page(number):
    global c
    stream = BytesIO()
    c = Canvas(stream, pagesize=(612, 792))
    furniture(c, number)
    top = 89
    for line in filter(str.strip, sections[number - 1].splitlines()):
        if line.startswith('## '):
            top = draw(line[3:], top, 19, 23, INK, 'Strong') + 8
        elif line.startswith('### '):
            top = draw(line[4:], top+5, 12, 16, GREEN, 'Strong') + 4
        elif line.startswith('!['):
            image_path = re.fullmatch(r'!\[.*\]\((.+)\)', line)[1]
            picture = ImageReader(str(source.parent / image_path))
            width, height = picture.getSize()
            displayed_height = 508 * height / width
            c.drawImage(picture, 52, 792-top-displayed_height, width=508, height=displayed_height)
            top += displayed_height + 3
        elif line.startswith('*Figure'):
            top = draw(line.strip('*'), top, 9.3, 12, color=GREEN) + 7
        elif line.startswith('- '):
            top = draw(line[2:], top, 10.25, 13.5, bullet=True) + 4
        else:
            top = draw(line, top, 10.5, 14) + 7
    c.save()
    return PdfReader(stream).pages[0]


proof = illustrated_page(2)
settings = illustrated_page(3)

first = BytesIO()
c = Canvas(first, pagesize=(612, 792))
furniture(c, 1)
lines = [line for line in sections[0].splitlines() if line.strip()]
top = draw(lines[0][2:], 89, 30, 35, INK, 'Light') + 12
rows = []
for line in lines[1:5]:
    match = re.fullmatch(r'\*\*(.*?)\.\*\* (.*)', line)
    rows.append([
        Paragraph(escape(match[1]), ParagraphStyle('label', fontName='Strong', fontSize=10.5, leading=15, textColor=GREEN)),
        Paragraph(escape(match[2]), ParagraphStyle('value', fontName='Regular', fontSize=10.5, leading=14, textColor=INK)),
    ])
grid = Table(rows, colWidths=[107, 401])
grid.setStyle(TableStyle([
    ('BACKGROUND',(0,0),(-1,-1),HexColor('#E7F3ED')),
    ('INNERGRID',(0,0),(-1,-1),0.5,RULE), ('VALIGN',(0,0),(-1,-1),'TOP'),
    ('TOPPADDING',(0,0),(-1,-1),6), ('BOTTOMPADDING',(0,0),(-1,-1),6),
    ('LEFTPADDING',(0,0),(-1,-1),11), ('RIGHTPADDING',(0,0),(-1,-1),11),
]))
_, height = grid.wrap(508, 792)
grid.drawOn(c, 52, 792-top-height)
top += height + 8
for line in lines[5:]:
    if line.startswith('## '):
        top = draw(line[3:], top+7, 19, 23, INK, 'Strong') + 6
    else:
        top = draw(line, top, 10.8, 15) + 6
c.save()

writer = PdfWriter()
writer.add_page(PdfReader(first).pages[0])
writer.add_page(proof)
writer.add_page(settings)
writer.add_page(original.pages[3])
writer.add_page(PdfReader(page).pages[0])
writer.add_metadata(dict(original.metadata))
updated = BytesIO()
writer.write(updated)
check = PdfReader(updated)
assert len(check.pages) == 5
for index in [3]:
    assert check.pages[index].get_contents().get_data() == original.pages[index].get_contents().get_data()
last = check.pages[4].extract_text()
assert all(phrase in last for phrase in ['Limitations and open questions', 'weak differentiator', 'state machine', 'Points for discussion'])
assert 'fleet incident response' in ' '.join(check.pages[0].extract_text().split())
assert 'analytics pipeline' not in ' '.join(check.pages[0].extract_text().split())
assert len(check.pages[1].images) == len(check.pages[2].images) == 1
assert all(phrase in check.pages[1].extract_text() for phrase in ['Figure 1.', 'FR-006.'])
assert 'Figure 2.' in check.pages[2].extract_text()
Path('tmp/pdfs/prd-updated.pdf').write_bytes(updated.getvalue())
