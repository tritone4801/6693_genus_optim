"""Render editable proposal.md to a two-page, 10-point conference-style PDF.

Default is a source-only check: no PDF is created. Explicit --render requires
reportlab and pypdf. The root task performs artifact marking and visual review.
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, FrameBreak, KeepTogether, PageTemplate, Paragraph, Spacer, Table, TableStyle
from pypdf import PdfReader
from reportlab import rl_config
import json

rl_config.invariant = 1

HERE = Path(__file__).resolve().parent
INK = colors.HexColor('#122536')
ACCENT = colors.HexColor('#32566F')
RULE = colors.HexColor('#AEBCC5')
PAGE_W, PAGE_H = letter
MARGIN, GUTTER = 42, 18
WIDTH = PAGE_W - 2*MARGIN
COLUMN = (WIDTH-GUTTER)/2


def register_fonts(font_dir):
    if font_dir and (font_dir/'times.ttf').is_file():
        for name, file in [('Paper', 'times.ttf'), ('Paper-Bold', 'timesbd.ttf'),
                           ('Paper-Italic', 'timesi.ttf'), ('Paper-BoldItalic', 'timesbi.ttf')]:
            pdfmetrics.registerFont(TTFont(name, str(font_dir/file)))
        pdfmetrics.registerFontFamily('Paper', normal='Paper', bold='Paper-Bold',
                                      italic='Paper-Italic', boldItalic='Paper-BoldItalic')
        return 'Paper', 'Paper-Bold', 'Paper-Italic'
    return 'Times-Roman', 'Times-Bold', 'Times-Italic'


def inline(text):
    text = text.replace('\u2013', '-').replace('\u2014', '-').replace('\u2011', '-').replace('\u2212', '-')
    text = text.replace('\u2265', '&gt;=').replace('\u2264', '&lt;=')
    text = html.escape(text, quote=False).replace('&amp;gt;', '&gt;').replace('&amp;lt;', '&lt;')
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
                  lambda m: '<a href="'+html.escape(m[2], quote=True)+'" color="#32566F">'+m[1]+'</a>'
                  if m[2].startswith('https://') else m[1], text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'`([^`]+)`', r'<i>\1</i>', text)
    return text


def blocks(source):
    lines = source.splitlines()
    out, pending = [], []
    def flush():
        if pending:
            out.append(('paragraph', ' '.join(pending)))
            pending.clear()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            flush()
        elif line.startswith('# '):
            flush(); out.append(('title', line[2:]))
        elif line.startswith('## '):
            flush(); out.append(('heading', line[3:]))
        elif line.startswith('|'):
            flush(); rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[: -]+', c) for c in cells):
                    rows.append(cells)
                i += 1
            out.append(('table', rows)); continue
        elif line == '\\[':
            flush()
            formula = []
            i += 1
            while i < len(lines) and lines[i].strip() != '\\]':
                formula.append(lines[i].strip())
                i += 1
            expected = r'g = \frac{\min A_{\mathrm{baseline}}-\max A_{\mathrm{winner}}}{\min A_{\mathrm{baseline}}}.'
            if i >= len(lines) or ' '.join(formula) != expected:
                raise ValueError('Only the explicitly declared conservative-gain equation is supported')
            out.append(('equation', 'g = (min A<sub>baseline</sub> - max A<sub>winner</sub>) / min A<sub>baseline</sub>'))
        else:
            pending.append(line)
        i += 1
    flush()
    return out


def render(source, output, font_dir):
    normal, bold, italic = register_fonts(font_dir)
    styles = {
        'body': ParagraphStyle('Body', fontName=normal, fontSize=10, leading=12.2,
            textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5, allowWidows=0, allowOrphans=0),
        'heading': ParagraphStyle('Heading', fontName=bold, fontSize=10.5, leading=12.4,
            textColor=ACCENT, spaceBefore=8, spaceAfter=4, keepWithNext=True),
        'title': ParagraphStyle('Title', fontName=bold, fontSize=18, leading=20.5,
            alignment=TA_CENTER, textColor=INK),
        'byline': ParagraphStyle('Byline', fontName=normal, fontSize=10, leading=12,
            alignment=TA_CENTER, textColor=INK),
        'table': ParagraphStyle('Table', fontName=normal, fontSize=9, leading=10.6, textColor=INK),
        'table_head': ParagraphStyle('TableHead', fontName=bold, fontSize=9, leading=10.6, textColor=INK),
        'equation': ParagraphStyle('Equation', fontName=italic, fontSize=10, leading=14,
            alignment=TA_CENTER, spaceBefore=2, spaceAfter=6, textColor=INK),
        'references': ParagraphStyle('References', fontName=normal, fontSize=9, leading=10.7,
            spaceBefore=4, textColor=INK, alignment=TA_LEFT),
    }
    parsed = blocks(source.read_text(encoding='utf-8-sig'))
    title = next(v for k,v in parsed if k == 'title')
    byline = next(v for k,v in parsed if k == 'paragraph')
    parsed.remove(('title', title)); parsed.remove(('paragraph', byline))

    def draw_page(canvas, doc):
        canvas.saveState()
        canvas.setTitle('R9.2 Independent Proposal - SHA224/SHA256 RTL and Synthesis Co-Optimization')
        canvas.setAuthor('Shangqi Han')
        canvas.setSubject('EECS E6693 independent R9.2 study; no final gain or native physical qualification claimed')
        canvas.setFont(normal, 8)
        canvas.setFillColor(ACCENT)
        canvas.drawString(MARGIN, PAGE_H-25, 'EECS E6693 | REVISED PROJECT PROPOSAL')
        canvas.drawRightString(PAGE_W-MARGIN, PAGE_H-25, 'R9.2 | 29 OCTOBER 2026')
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(.4)
        canvas.line(MARGIN, 34, PAGE_W-MARGIN, 34)
        canvas.setFillColor(INK)
        canvas.drawString(MARGIN, 23, 'Independent follow-on; instructor approval not established')
        canvas.drawRightString(PAGE_W-MARGIN, 23, f'{doc.page} / 2')
        if doc.page == 1:
            para = Paragraph(title, styles['title'])
            w,h = para.wrap(WIDTH, 70)
            para.drawOn(canvas, MARGIN, PAGE_H-49-h)
            author = Paragraph(inline(byline), styles['byline'])
            w,h2 = author.wrap(WIDTH, 30)
            author.drawOn(canvas, MARGIN, PAGE_H-56-h-h2)
            canvas.setStrokeColor(RULE)
            canvas.line(MARGIN, 663, PAGE_W-MARGIN, 663)
        canvas.restoreState()

    def frames(top):
        return [Frame(MARGIN, 48, COLUMN, top-48, id='left', leftPadding=0,
                      rightPadding=0, topPadding=0, bottomPadding=0),
                Frame(MARGIN+COLUMN+GUTTER, 48, COLUMN, top-48, id='right',
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]

    doc = BaseDocTemplate(str(output), pagesize=letter, leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=48, bottomMargin=48, pageCompression=1)
    doc.addPageTemplates([PageTemplate(id='First', frames=frames(652), onPage=draw_page, autoNextPageTemplate='Later'),
                          PageTemplate(id='Later', frames=frames(746), onPage=draw_page)])
    story = []
    section = 0
    for kind,value in parsed:
        if kind == 'heading':
            section += 1
            if value == 'Commit, stretch, and schedule':
                story.append(FrameBreak())
            story.append(Paragraph(str(section)+'. '+inline(value), styles['heading']))
        elif kind == 'paragraph':
            style = styles['references'] if value.startswith('**References.') else styles['body']
            para = Paragraph(inline(value), style)
            story.append(KeepTogether([para]) if value.startswith('The fixed top is') else para)
        elif kind == 'equation':
            story.append(Paragraph(value, styles['equation']))
        elif kind == 'table':
            rows = [[Paragraph(inline(cell), styles['table_head' if row_i==0 else 'table'])
                     for cell in row] for row_i,row in enumerate(value)]
            table = Table(rows, colWidths=[COLUMN*.38, COLUMN*.19, COLUMN*.43], hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0),(-1,0),colors.HexColor('#E8EEF2')),
                ('LINEABOVE', (0,0),(-1,0),.6,ACCENT),
                ('LINEBELOW', (0,0),(-1,0),.4,RULE),
                ('LINEBELOW', (0,-1),(-1,-1),.6,ACCENT),
                ('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),
                ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
            story.append(KeepTogether([Spacer(1,2),table,Spacer(1,6)]))
    doc.build(story)
    reader = PdfReader(output)
    if len(reader.pages) != 2:
        raise ValueError(f'Proposal must render to exactly two pages; got {len(reader.pages)}')
    text = ' '.join('\n'.join(page.extract_text() for page in reader.pages).split())
    text = re.sub(r'(?<=\w)-\s+(?=\w)', '-', text)
    for required in REQUIRED_CONTENT:
        if required not in text:
            raise ValueError('Required content absent after rendering: '+required)
    print(f'Created {output} (2 pages; 10 pt body)')


REQUIRED_CONTENT = (
    'instructor approval', '33 public output', 'qualified_revised',
    '9 RTL candidates and 27 nominal actions', 'new independent 8-hour budget',
    '27 complete-trial attempts', 'no inherited recovery clock',
    'complete_no_gain', '9,358 clock cycles', '528 directed wrapper checks',
    'three fresh winner trials and one fresh selected-baseline trial',
    'no final confirmed-gain or new physical-success claim',
)


def check_source(source):
    text=source.read_text(encoding='utf-8-sig')
    visible=text.replace('**','').replace('`','')
    missing=[phrase for phrase in REQUIRED_CONTENT if phrase not in visible]
    if missing:raise ValueError('Required scope text missing: '+', '.join(missing))
    parsed=blocks(text)
    if sum(k=='title' for k,v in parsed)!=1:raise ValueError('Exactly one title required')
    if sum(k=='heading' for k,v in parsed)!=4:raise ValueError('Preserved four-section proposal structure required')
    if sum(k=='table' for k,v in parsed)!=1:raise ValueError('One budget table required')
    return {'source':str(source),'word_count':len(text.split()),'source_checks':'pass',
            'pdf_created':False,'page_target':2,'body_font_pt':10,
            'page_size_points':[612,792],'margins_pt':42,'gutter_pt':18,
            'layout_status':'Not rendered; root must verify exact two pages and inspect both pages'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=HERE/'proposal.md')
    parser.add_argument('--output',type=Path,default=HERE/'R9_2_Revised_Proposal.pdf')
    parser.add_argument('--font-dir',type=Path,default=Path('C:/Windows/Fonts'))
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check-source',action='store_true',help='Validate source only; default; never creates a PDF')
    mode.add_argument('--render',action='store_true',help='Explicitly create PDF after root artifact marker; root then renders/visually reviews it')
    args=parser.parse_args()
    if not args.source.resolve().is_relative_to(HERE):raise ValueError('Source must remain within r9_2_proposal_package')
    if not args.output.resolve().is_relative_to(HERE):raise ValueError('Output must remain within r9_2_proposal_package')
    report=check_source(args.source)
    if not args.render:
        print(json.dumps(report,indent=2));return
    render(args.source,args.output,args.font_dir)


if __name__=='__main__':main()
