"""Build the Chinese tutorial PDF from Markdown chapters and local illustrations."""
from __future__ import annotations

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

import fitz
from PIL import Image as PILImage
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, Image, KeepTogether, LongTable,
    PageBreak, PageTemplate, Paragraph as ReportLabParagraph, Spacer, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus.tables import CellStyle

from pdf_fonts import prepare_fonts
from pdf_math import render_math

ROOT = Path(__file__).resolve().parents[1]
PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT = RIGHT = 46
TOP, BOTTOM = 54, 48
CONTENT_WIDTH = PAGE_WIDTH - LEFT - RIGHT
CONTENT_HEIGHT = PAGE_HEIGHT - TOP - BOTTOM
BLUE = colors.HexColor('#155E9A')
DARK = colors.HexColor('#17324D')
GRAY = colors.HexColor('#53677B')
TEAL = colors.HexColor('#16847C')
PALE = colors.HexColor('#F1F6FA')
RULE = colors.HexColor('#C9D8E4')


class Paragraph(ReportLabParagraph):
    """Lay out CJK text and inline mathematical images as atomic characters."""

    def breakLinesCJK(self, maxWidths):
        self.frags = [frag for frag in self.frags
                      if frag.text or hasattr(frag, 'cbDefn') or hasattr(frag, 'lineBreak')]
        for frag in self.frags:
            if not frag.text and hasattr(frag, 'cbDefn'):
                frag.text = '\ufffc'
        return super().breakLinesCJK(maxWidths)


def load_chapters(root: Path) -> list[dict]:
    paths = sorted(root.glob('[0-9][0-9]_*.md'))
    expected = [f'{n:02d}' for n in range(13)] + ['90']
    assert [p.name[:2] for p in paths] == expected
    chapters = []
    for path in paths:
        result = subprocess.run(
            ['pandoc', str(path), '-f', 'markdown', '-t', 'json'],
            capture_output=True, text=True, check=True,
        )
        ast = json.loads(result.stdout)
        chapters.append({'path': path, 'number': path.name[:2], 'ast': ast})
    return chapters


def plain(node) -> str:
    if isinstance(node, list):
        return ''.join(plain(item) for item in node)
    if not isinstance(node, dict):
        return ''
    kind, content = node.get('t'), node.get('c')
    if kind in ('Str', 'CodeBlock'):
        return content if kind == 'Str' else content[1]
    if kind in ('Space', 'SoftBreak', 'LineBreak'):
        return ' '
    if kind in ('Code', 'Math'):
        return content[1]
    if kind in ('Link', 'Image'):
        return plain(content[1])
    if kind == 'Header':
        return plain(content[2])
    if kind == 'Note':
        return ''
    if kind == 'Quoted':
        return plain(content[1])
    if kind in ('Para', 'Plain', 'Strong', 'Emph', 'Strikeout', 'SmallCaps',
                'Superscript', 'Subscript', 'Span'):
        return plain(content[1] if kind == 'Span' else content)
    return ''


def all_nodes(value):
    if isinstance(value, dict):
        if 't' in value:
            yield value
        for child in value.values():
            yield from all_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from all_nodes(child)


def setup_styles() -> dict[str, ParagraphStyle]:
    CellStyle.fontname = 'DFT-Regular'
    base = dict(fontName='DFT-Regular', fontSize=10.3, leading=16.5,
                textColor=DARK, spaceAfter=7.5, wordWrap='CJK',
                splitLongWords=1, allowWidows=0, allowOrphans=0)
    body = ParagraphStyle('Body', **base)
    styles = {'body': body}
    styles['chapter'] = ParagraphStyle('Chapter', parent=body,
        fontName='DFT-Bold', fontSize=23, leading=31, textColor=BLUE,
        spaceBefore=0, spaceAfter=18, keepWithNext=True)
    for level, size, leading, before in [(2, 14.5, 21, 14), (3, 12, 18, 11), (4, 10.6, 17, 9)]:
        styles[f'h{level}'] = ParagraphStyle(f'H{level}', parent=body,
            fontName='DFT-Bold', fontSize=size, leading=leading,
            textColor=BLUE if level == 2 else DARK, spaceBefore=before,
            spaceAfter=6, keepWithNext=True)
    styles['caption'] = ParagraphStyle('Caption', parent=body,
        fontSize=9, leading=14, textColor=GRAY, spaceBefore=3, spaceAfter=10)
    styles['table'] = ParagraphStyle('TableCell', parent=body,
        fontSize=8.7, leading=12.8, spaceAfter=0, spaceBefore=0,
        allowWidows=1, allowOrphans=1)
    styles['table_header'] = ParagraphStyle('TableHeader', parent=styles['table'],
        fontName='DFT-Bold', textColor=colors.white, fontSize=8.8)
    styles['footnote'] = ParagraphStyle('Reference', parent=body,
        fontSize=8.1, leading=12.5, textColor=GRAY, spaceAfter=7,
        allowWidows=1, allowOrphans=1)
    styles['code'] = ParagraphStyle('CodeBlock', parent=body,
        fontName='DFT-Mono', fontSize=8.2, leading=11.7,
        leftIndent=9, rightIndent=9, borderPadding=8,
        borderWidth=0.5, borderColor=RULE, backColor=PALE,
        spaceBefore=7, spaceAfter=11, allowWidows=1, allowOrphans=1)
    styles['toc'] = ParagraphStyle('Contents', parent=body,
        fontSize=11.4, leading=24, spaceAfter=5, textColor=DARK)
    styles['small'] = ParagraphStyle('Small', parent=body,
        fontSize=9, leading=14.5, textColor=GRAY)
    return styles


class Cover(Flowable):
    def __init__(self):
        super().__init__()
        self.width = CONTENT_WIDTH
        self.height = CONTENT_HEIGHT - 8

    def draw(self):
        c, w, h = self.canv, self.width, self.height
        c.setFillColor(BLUE)
        c.roundRect(0, h-10, 68, 5, 2, fill=1, stroke=0)
        c.setFont('DFT-Bold', 12)
        c.drawString(0, h-44, 'DFT  教程系列')
        c.setFont('DFT-Bold', 28)
        c.setFillColor(DARK)
        c.drawString(0, h-102, 'DFT 测试访问与控制')
        c.setFont('DFT-Regular', 15.4)
        c.setFillColor(BLUE)
        c.drawString(0, h-139, 'IEEE 1149.1 · IEEE 1500 · IEEE 1687')
        c.setFont('DFT-Regular', 16)
        c.setFillColor(DARK)
        c.drawString(0, h-182, '结合 MBIST、LBIST 与边界扫描')
        c.setFont('DFT-Regular', 11)
        c.setFillColor(GRAY)
        c.drawString(0, h-212, '基本原理  /  协议操作  /  系统集成  /  可运行算例')
        box_w, gap, y = (w-24)/3, 12, h-366
        cards = [
            ('1149.1', '芯片级访问', '边界扫描与 TAP'),
            ('1500', '内核级封装', '测试模式与隔离'),
            ('1687', '片内仪器访问', '网络、ICL 与 PDL'),
        ]
        for i, (title, line1, line2) in enumerate(cards):
            x = i*(box_w+gap)
            c.setFillColor(PALE)
            c.setStrokeColor(RULE)
            c.roundRect(x, y, box_w, 112, 9, fill=1, stroke=1)
            c.setFillColor(BLUE)
            c.setFont('DFT-Bold', 20)
            c.drawCentredString(x+box_w/2, y+77, title)
            c.setFillColor(DARK)
            c.setFont('DFT-Regular', 11.3)
            c.drawCentredString(x+box_w/2, y+47, line1)
            c.setFont('DFT-Regular', 10.5)
            c.drawCentredString(x+box_w/2, y+25, line2)
        c.setStrokeColor(TEAL)
        c.setLineWidth(2)
        c.line(0, y-27, w, y-27)
        c.setFillColor(TEAL)
        c.setFont('DFT-Bold', 11.5)
        c.drawCentredString(w/2, y-57, '配置  →  启动  →  执行  →  读取  →  恢复')
        c.setFillColor(GRAY)
        c.setFont('DFT-Regular', 10.5)
        c.drawString(0, 92, '14 章正文与附录 · 21 张协议与系统插图')
        c.drawString(0, 69, '配套 Markdown、SVG、PNG 与 Python / Tcl 算例')
        c.setFont('DFT-Regular', 10)
        c.drawString(0, 28, '资料核对日期：2026 年 11 月 20 日')


def embedded_canvas(*args, **kwargs):
    """Create a PDF canvas using the embedded document font from its first page."""
    kwargs['initialFontName'] = 'DFT-Regular'
    kwargs['lang'] = 'zh-CN'
    return canvas.Canvas(*args, **kwargs)


class BookDocument(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, pagesize=A4, leftMargin=LEFT,
            rightMargin=RIGHT, topMargin=TOP, bottomMargin=BOTTOM,
            title='DFT 测试访问与控制：IEEE 1149.1、1500、1687',
            author='DFT Agent', subject='MBIST、LBIST 与边界扫描的访问和控制',
            pageCompression=1, **kwargs)
        frame = Frame(LEFT, BOTTOM, CONTENT_WIDTH, CONTENT_HEIGHT,
            id='body', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates(PageTemplate(id='Book', frames=[frame], onPageEnd=self.page_end))
        self.chapter_pages = {}
        self.figure_pages = []
        self.math_pages = []
        self.current_chapter = '阅读目录'
        self.total_pages = None

    def _endBuild(self):
        super()._endBuild()
        self.total_pages = self.page

    def beforeDocument(self):
        self.current_chapter = '阅读目录'
        self.chapter_pages = {}
        self.figure_pages = []
        self.math_pages = []

    def page_end(self, c, doc):
        if doc.page == 1:
            return
        c.saveState()
        c.setFillColor(GRAY)
        c.setFont('DFT-Regular', 7.8)
        c.drawString(LEFT, PAGE_HEIGHT-31, 'DFT 测试访问与控制')
        title = self.current_chapter
        while pdfmetrics.stringWidth(title, 'DFT-Regular', 7.8) > 330:
            title = title[:-2] + '…'
        c.drawRightString(PAGE_WIDTH-RIGHT, PAGE_HEIGHT-31, title)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.line(LEFT, PAGE_HEIGHT-38, PAGE_WIDTH-RIGHT, PAGE_HEIGHT-38)
        if self.total_pages is not None:
            c.setFont('DFT-Regular', 8.2)
            c.drawCentredString(PAGE_WIDTH/2, 26, f'{doc.page} / {self.total_pages}')
        c.restoreState()

    def afterFlowable(self, flowable):
        key = getattr(flowable, '_bookmark', None)
        if key:
            title = getattr(flowable, '_plain_title')
            level = getattr(flowable, '_outline_level', 0)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=level, closed=level>0)
            if getattr(flowable, '_chapter_number', None):
                self.current_chapter = title
                self.chapter_pages[flowable._chapter_number] = self.page
                self.notify('TOCEntry', (0, title, self.page, key))
        if getattr(flowable, '_audit_kind', None) == 'figure':
            self.figure_pages.append(self.page)
        if getattr(flowable, '_audit_kind', None) == 'math':
            self.math_pages.append(self.page)


class Converter:
    def __init__(self, root: Path, chapters: list[dict], cache_dir: Path, styles: dict):
        self.root, self.chapters, self.cache_dir, self.styles = root, chapters, cache_dir, styles
        self.links = {chapter['path'].name: f"chapter-{chapter['number']}" for chapter in chapters}
        self.counts = Counter()
        self.chapter_number = ''
        self.notes = []
        self.note_index = {}
        self.heading_serial = 0

    def mono(self, value: str, preserve_spaces: bool=False) -> str:
        result = []
        for part in re.split(r'([^\x00-\x7f]+)', value):
            if part:
                face = 'DFT-Regular' if any(ord(ch)>127 for ch in part) else 'DFT-Mono'
                content = escape(part)
                if preserve_spaces:
                    content = content.replace(' ', '&#160;')
                result.append(f'<font name="{face}">{content}</font>')
        return ''.join(result)

    def inlines(self, items: list, font_size: float=10.3) -> str:
        out = []
        for node in items:
            kind, c = node['t'], node.get('c')
            if kind == 'Str':
                value = escape(c)
                if re.match(r'^https?://\S+$', c):
                    value = f'<link href="{escape(c, quote=True)}" color="#155E9A">{value}</link>'
                out.append(value)
            elif kind in ('Space', 'SoftBreak'):
                out.append(' ')
            elif kind == 'LineBreak':
                out.append('<br/>')
            elif kind in ('Strong', 'Emph', 'Strikeout', 'SmallCaps', 'Superscript', 'Subscript'):
                tag = {'Strong':'b', 'Emph':'i', 'Strikeout':'strike', 'SmallCaps':'span',
                       'Superscript':'super', 'Subscript':'sub'}[kind]
                content = self.inlines(c, font_size)
                out.append(content if tag == 'span' else f'<{tag}>{content}</{tag}>')
            elif kind == 'Code':
                out.append(f'<font size="{font_size*0.91:.3f}">{self.mono(c[1])}</font>')
            elif kind == 'Link':
                label = self.inlines(c[1], font_size)
                target = c[2][0]
                if target.startswith(('http://', 'https://', 'mailto:')):
                    out.append(f'<link href="{escape(target, quote=True)}" color="#155E9A">{label}</link>')
                else:
                    filename = unquote(target.split('#')[0])
                    key = self.links.get(filename)
                    out.append(f'<link href="#{key}" color="#155E9A">{label}</link>' if key else label)
            elif kind == 'Math':
                data = render_math(c[1], self.cache_dir/'math', font_size=font_size)
                self.counts['math'] += 1
                out.append(f'<img src="{escape(data["path"], quote=True)}" '
                    f'width="{data["width"]:.3f}" height="{data["height"]:.3f}" '
                    f'valign="{-data["depth"]:.3f}"/>')
            elif kind == 'Note':
                identity = json.dumps(c, sort_keys=True, ensure_ascii=False)
                if identity not in self.note_index:
                    self.note_index[identity] = len(self.notes)+1
                    self.notes.append(c)
                out.append(f'<super><font color="#155E9A" size="7.2">[{self.note_index[identity]}]</font></super>')
                self.counts['note_references'] += 1
            elif kind == 'Quoted':
                out.append('“'+self.inlines(c[1], font_size)+'”')
            elif kind == 'Span':
                out.append(self.inlines(c[1], font_size))
            elif kind == 'Image':
                out.append(escape(plain(c[1])))
            else:
                raise ValueError(f'Unsupported inline type: {kind}')
        return ''.join(out)

    def heading(self, level: int, attrs: list, content: list) -> Paragraph:
        title = plain(content)
        style = self.styles['chapter'] if level == 1 else self.styles[f'h{min(level,4)}']
        p = Paragraph(self.inlines(content, style.fontSize), style)
        if level <= 2:
            self.heading_serial += 1
            p._bookmark = (f'chapter-{self.chapter_number}' if level == 1 else
                           f'section-{self.chapter_number}-{self.heading_serial}')
            p._plain_title = title
            p._outline_level = level-1
            if level == 1:
                p._chapter_number = self.chapter_number
        return p

    def paragraph(self, content: list, style: str='body') -> Paragraph:
        st = self.styles[style]
        return Paragraph(self.inlines(content, st.fontSize), st)

    def figure(self, node: dict) -> Image:
        images = [x for x in all_nodes(node) if x['t']=='Image']
        assert len(images) == 1
        relative = Path(images[0]['c'][2][0])
        path = self.root/relative
        if path.suffix.lower()=='.svg':
            path = self.root/'assets'/'png'/(path.stem+'.png')
        assert path.is_file(), path
        with PILImage.open(path) as picture:
            width, height = picture.size
        target_width = CONTENT_WIDTH
        target_height = target_width*height/width
        maximum_height = CONTENT_HEIGHT-80
        if target_height > maximum_height:
            target_width *= maximum_height/target_height
            target_height = maximum_height
        flow = Image(str(path), target_width, target_height)
        flow.hAlign = 'CENTER'
        flow._audit_kind = 'figure'
        self.counts['figures'] += 1
        return flow

    def math_block(self, tex: str) -> Image:
        data = render_math(tex, self.cache_dir/'math', font_size=13)
        factor = min(1.0, (CONTENT_WIDTH-20)/data['width'])
        flow = Image(data['path'], data['width']*factor, data['height']*factor)
        flow.hAlign = 'CENTER'
        flow.spaceBefore, flow.spaceAfter = 7, 10
        flow._audit_kind = 'math'
        self.counts['math'] += 1
        return flow

    def cell_text(self, blocks: list, header: bool=False) -> Paragraph:
        parts = []
        for block in blocks:
            if block['t'] in ('Plain', 'Para'):
                parts.append(self.inlines(block['c'], 8.8 if header else 8.7))
            elif block['t']=='CodeBlock':
                parts.append(self.mono(block['c'][1]).replace('\n','<br/>'))
            else:
                parts.append(escape(plain(block)))
        return Paragraph('<br/>'.join(parts), self.styles['table_header' if header else 'table'])

    def table(self, node: dict) -> LongTable:
        content = node['c']
        column_count = len(content[2])
        header_rows = content[3][1]
        body_rows = []
        for body in content[4]:
            body_rows.extend(body[2])
            body_rows.extend(body[3])
        body_rows.extend(content[5][1])
        rows = header_rows + body_rows
        text_matrix, data, spans = [], [], []
        for row_index, row in enumerate(rows):
            text_row, converted = [], []
            col = 0
            for cell in row[1]:
                rowspan, colspan, blocks = cell[2], cell[3], cell[4]
                converted.append(self.cell_text(blocks, row_index<len(header_rows)))
                text_row.append(plain(blocks))
                if rowspan>1 or colspan>1:
                    spans.append(('SPAN', (col,row_index), (col+colspan-1,row_index+rowspan-1)))
                for _ in range(colspan-1):
                    converted.append(''); text_row.append('')
                col += colspan
            assert len(converted)==column_count
            data.append(converted); text_matrix.append(text_row)
        desired = []
        for col in range(column_count):
            lengths = sorted(pdfmetrics.stringWidth(row[col], 'DFT-Regular', 8.7) for row in text_matrix)
            typical = lengths[max(0, int((len(lengths)-1)*0.75))]
            head = max(pdfmetrics.stringWidth(row[col], 'DFT-Bold', 8.8) for row in text_matrix[:max(1,len(header_rows))])
            desired.append(min(260, max(48, typical*0.8, min(head,125))))
        minimum = 40 if column_count>=5 else 54
        extra = CONTENT_WIDTH-minimum*column_count
        widths = [minimum+extra*w/sum(desired) for w in desired]
        table = LongTable(data, colWidths=widths, repeatRows=len(header_rows),
            splitByRow=1, splitInRow=1, hAlign='LEFT', spaceBefore=5, spaceAfter=12)
        instructions = [
            ('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LEFTPADDING',(0,0),(-1,-1),6),
            ('RIGHTPADDING',(0,0),(-1,-1),6),
            ('TOPPADDING',(0,0),(-1,-1),6),
            ('BOTTOMPADDING',(0,0),(-1,-1),6),
            ('LINEBELOW',(0,0),(-1,-1),0.35,RULE),
            ('BOX',(0,0),(-1,-1),0.5,RULE),
        ]
        if header_rows:
            instructions.append(('BACKGROUND',(0,0),(-1,len(header_rows)-1),BLUE))
        if body_rows:
            instructions.append(('ROWBACKGROUNDS',(0,len(header_rows)),(-1,-1),[colors.white,PALE]))
        instructions.extend(spans)
        table.setStyle(TableStyle(instructions))
        self.counts['tables'] += 1
        return table

    def code(self, value: str) -> Paragraph:
        lines = []
        for line in value.splitlines():
            html = self.mono(line.expandtabs(4), preserve_spaces=True)
            lines.append(html or '&#160;')
        self.counts['code_blocks'] += 1
        return Paragraph('<br/>'.join(lines), self.styles['code'])

    def blocks(self, blocks: list) -> list:
        result = []
        index = 0
        while index < len(blocks):
            node = blocks[index]
            kind, c = node['t'], node.get('c')
            if kind == 'Header':
                result.append(self.heading(c[0], c[1], c[2]))
            elif kind in ('Para', 'Plain'):
                text = plain(c)
                navigation = ('文档入口' in text and ('上一章' in text or '下一章' in text or '参考资料' in text or '术语速查' in text))
                if not navigation:
                    if len(c)==1 and c[0]['t']=='Math' and c[0]['c'][0]['t']=='DisplayMath':
                        result.append(self.math_block(c[0]['c'][1]))
                    else:
                        caption = bool(c and c[0]['t']=='Emph' and text.startswith('图'))
                        result.append(self.paragraph(c, 'caption' if caption else 'body'))
            elif kind == 'Figure':
                image = self.figure(node)
                if index+1<len(blocks) and blocks[index+1]['t']=='Para' and plain(blocks[index+1]['c']).startswith('图'):
                    index += 1
                    result.append(KeepTogether([Spacer(1,6),image,self.paragraph(blocks[index]['c'],'caption')]))
                else:
                    result.extend([Spacer(1,6),image,Spacer(1,10)])
            elif kind == 'Table':
                result.append(self.table(node))
            elif kind == 'CodeBlock':
                result.append(self.code(c[1]))
            elif kind in ('BulletList','OrderedList'):
                entries = c if kind=='BulletList' else c[1]
                start = 1 if kind=='BulletList' else c[0][0]
                for offset, item in enumerate(entries):
                    item_blocks = self.blocks(item)
                    if item_blocks and isinstance(item_blocks[0], Paragraph):
                        label = '•' if kind=='BulletList' else f'{start+offset}.'
                        first = item_blocks[0]
                        st = ParagraphStyle(f'List-{self.chapter_number}-{offset}', parent=first.style,
                            leftIndent=16, firstLineIndent=-14, spaceAfter=5)
                        item_blocks[0] = Paragraph(escape(label)+' '+first.text, st)
                    result.extend(item_blocks)
                result.append(Spacer(1,3))
            elif kind == 'BlockQuote':
                result.extend(self.blocks(c))
            elif kind == 'HorizontalRule':
                result.append(Spacer(1,8))
            else:
                raise ValueError(f'Unsupported block type: {kind}')
            index += 1
        return result

    def chapter(self, chapter: dict) -> list:
        self.chapter_number = chapter['number']
        self.notes, self.note_index = [], {}
        result = self.blocks(chapter['ast']['blocks'])
        if self.notes:
            last = chapter['ast']['blocks'][-1]
            already_has_title = last['t']=='Header' and '参考' in plain(last)
            if not already_has_title:
                result.append(Paragraph('本章参考资料', self.styles['h2']))
            notes = list(self.notes)
            for number, blocks in enumerate(notes,1):
                fragments = []
                for block in blocks:
                    if block['t'] in ('Para','Plain'):
                        fragments.append(self.inlines(block['c'],8.1))
                    else:
                        fragments.append(escape(plain(block)))
                result.append(Paragraph(f'<b>[{number}]</b> '+'<br/>'.join(fragments), self.styles['footnote']))
            self.counts['reference_entries'] += len(notes)
        return result


def validate_pdf(path: Path, document: BookDocument, converter: Converter,
                 sample_dir: Path, checks_path: Path):
    pdf = fitz.open(path)
    violations = []
    embedded = {}
    text_total = 0
    pages = []
    for number, page in enumerate(pdf,1):
        words = page.get_text('words')
        text_total += len(page.get_text())
        for word in words:
            if word[0]<18 or word[1]<14 or word[2]>page.rect.width-18 or word[3]>page.rect.height-14:
                violations.append({'page':number,'type':'text','box':list(word[:4]),'text':word[4]})
        for block in page.get_text('dict')['blocks']:
            if block['type']==1:
                x0,y0,x1,y1=block['bbox']
                if x0<18 or y0<14 or x1>page.rect.width-18 or y1>page.rect.height-14:
                    violations.append({'page':number,'type':'image','box':list(block['bbox'])})
        for font in page.get_fonts(full=True):
            xref, extension, kind, name = font[:4]
            if xref not in embedded:
                blob = pdf.extract_font(xref)[3] if xref else b''
                embedded[xref] = {'name':name, 'type':kind, 'embedded_bytes':len(blob)}
        pages.append({'page':number,'words':len(words),'images':len(page.get_images()),
                      'width':round(page.rect.width,2),'height':round(page.rect.height,2)})
    assert not violations, violations[:10]
    assert len(document.chapter_pages)==14, document.chapter_pages
    toc = pdf.get_toc()
    chapter_entries = [entry for entry in toc if entry[0]==1]
    assert len(chapter_entries)==14, chapter_entries
    for entry in chapter_entries:
        assert entry[2]==document.chapter_pages[entry[1][:2]], entry
    def target_page(link):
        if link['kind']==fitz.LINK_GOTO:
            return int(link['page'])
        if link['kind']==fitz.LINK_NAMED and str(link.get('page','')).isdigit():
            return int(link['page'])-1
        return None

    internal_links = [link for page in pdf for link in page.get_links()
                      if target_page(link) is not None]
    assert len(internal_links)>=28, len(internal_links)
    assert all(0<=target_page(link)<len(pdf) for link in internal_links)
    toc_targets = [target_page(link)+1 for link in pdf[1].get_links()
                   if target_page(link) is not None]
    assert toc_targets[::2]==list(document.chapter_pages.values()), toc_targets
    assert converter.counts['math']==31, converter.counts
    assert converter.counts['figures']==21, converter.counts
    assert converter.counts['tables']==87, converter.counts
    assert 'DFT 测试访问与控制' in pdf[0].get_text()
    cjk_fonts = [f for f in embedded.values() if 'DFT' in f['name'] or 'Noto' in f['name']]
    assert cjk_fonts and all(f['embedded_bytes']>0 for f in embedded.values()), embedded
    assert f'{len(pdf)} / {len(pdf)}' in pdf[-1].get_text()
    sample_dir.mkdir(parents=True,exist_ok=True)
    sample_pages = {1, 2, document.chapter_pages['02']+1, document.chapter_pages['90']}
    sample_pages.update(document.math_pages[:2])
    sample_pages.update(document.figure_pages[:1])
    samples = []
    for page_number in sorted(sample_pages):
        output = sample_dir/f'page_{page_number:03d}.png'
        pdf[page_number-1].get_pixmap(matrix=fitz.Matrix(1.7,1.7),alpha=False).save(output)
        samples.append(str(output))
    result = {'pdf':path.name,'pages':len(pdf),'bytes':path.stat().st_size,
              'chapters':document.chapter_pages,'content':dict(converter.counts),
              'text_characters':text_total,'fonts':list(embedded.values()),
              'page_bounds_violations':violations,'internal_links':len(internal_links),
              'outline_entries':len(toc),'page_details':pages,
              'rendered_samples':[Path(p).name for p in samples]}
    checks_path.parent.mkdir(parents=True,exist_ok=True)
    checks_path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    pdf.close()
    return result,samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default=str(ROOT/'DFT_Protocols_Tutorial.pdf'))
    parser.add_argument('--cache-dir',default=str(ROOT.parent.parent/'work'/'pdf_build'))
    parser.add_argument('--screenshot-dir',default=str(ROOT.parent.parent/'work'/'pdf_previews'))
    options = parser.parse_args()
    root, cache = ROOT, Path(options.cache_dir).resolve()
    cache.mkdir(parents=True,exist_ok=True)
    chapters = load_chapters(root)
    font_text = '\n'.join(chapter['path'].read_text(encoding='utf-8') for chapter in chapters)
    font_text += 'DFT 测试访问与控制教程系列结合芯片级内核级片内仪器访问测试模式与隔离网络基本原理协议操作系统集成可运行算例资料核对日期阅读目录本章参考资料配置启动执行读取恢复正文与附录配套中文字体 · / → • …'
    fonts = prepare_fonts(font_text,cache/'fonts')
    for name,key in [('DFT-Regular','regular'),('DFT-Bold','bold'),('DFT-Mono','mono')]:
        pdfmetrics.registerFont(TTFont(name,str(fonts[key])))
    pdfmetrics.registerFontFamily('DFT-Regular',normal='DFT-Regular',bold='DFT-Bold',italic='DFT-Regular',boldItalic='DFT-Bold')
    pdfmetrics.registerFontFamily('DFT-Bold',normal='DFT-Bold',bold='DFT-Bold',italic='DFT-Bold',boldItalic='DFT-Bold')
    pdfmetrics.registerFontFamily('DFT-Mono',normal='DFT-Mono',bold='DFT-Mono',italic='DFT-Mono',boldItalic='DFT-Mono')
    styles = setup_styles()
    converter = Converter(root,chapters,cache,styles)
    story = [Cover(),PageBreak(),Paragraph('阅读目录',styles['chapter'])]
    toc = TableOfContents()
    toc.levelStyles = [styles['toc']]
    toc.dotsMinLevel = 0
    story += [toc,Spacer(1,18),Paragraph('正文按协议原理、逐次操作、测试控制和系统集成的顺序展开。目录中的章节名称可以直接跳转；各章参考资料保留来源网址。',styles['small']),PageBreak()]
    for i,chapter in enumerate(chapters):
        if i:
            story.append(PageBreak())
        story.extend(converter.chapter(chapter))
    output = Path(options.output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    document = BookDocument(str(output))
    document.multiBuild(story,canvasmaker=embedded_canvas)
    result,samples = validate_pdf(output,document,converter,Path(options.screenshot_dir),root/'checks'/'pdf_checks.json')
    print(json.dumps({'pdf':str(output),'pages':result['pages'],'bytes':result['bytes'],
        'content':result['content'],'samples':samples,'bounds':'PASS'},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
