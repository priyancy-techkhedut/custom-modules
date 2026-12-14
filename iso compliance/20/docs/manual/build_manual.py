#!/usr/bin/env python3
"""Build the ISO Compliance user manual (.docx) from the Markdown source.

Usage:
    python3 build_manual.py [source.md] [output.docx]

The Markdown dialect is deliberately small; see README.md.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor
from PIL import Image

# ---------------------------------------------------------------------------
# theme
# ---------------------------------------------------------------------------
PRIMARY = '042760'        # deep navy (the app icon)
SECONDARY = '2E5AAC'      # blue
PRIMARY_TINT = 'E8EEFB'   # table stripe / cover band
RULE = 'B8C8EE'           # hairline rules

CALLOUTS = {
    'NOTE':      ('Note',      '2E5496', 'E8EEF7'),
    'IMPORTANT': ('Important', 'B26B00', 'FCF2E2'),
    'WARNING':   ('Warning',   'B02418', 'FBE9E7'),
}

BODY_FONT = 'Calibri'
MONO_FONT = 'Consolas'
MONO_SHADE = 'F1F5F5'

FIGURE_DIR = Path(__file__).parent / 'figures'
MAX_FIGURE_H = Cm(17.5)

PAGE_W = Cm(21.0)
PAGE_H = Cm(29.7)
MARGIN_LR = Cm(2.2)
CONTENT_W = PAGE_W - 2 * MARGIN_LR

PRODUCT = 'ISO Compliance'
VERSION = '20.0.1.0'
PLATFORM = 'Odoo 20.0'
PUBLISHER = 'TechKhedut Inc.'
SUPPORT = 'https://www.techkhedut.com'
ISSUE_DATE = '3 December 2026'
DOC_TITLE = f'{PRODUCT} — User Manual'


# ---------------------------------------------------------------------------
# low level xml helpers
# ---------------------------------------------------------------------------
def _el(tag, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(qn('w:' + key), value)
    return node


def shade(element, fill):
    """Apply a solid fill to a table cell or paragraph."""
    pr = element.get_or_add_tcPr() if element.tag.endswith('}tc') else element.get_or_add_pPr()
    for old in pr.findall(qn('w:shd')):
        pr.remove(old)
    pr.append(_el('w:shd', val='clear', color='auto', fill=fill))


def set_borders(element, edges, color, size=4, val='single'):
    """edges: dict of edge name -> True. Works on tc and p."""
    is_cell = element.tag.endswith('}tc')
    pr = element.get_or_add_tcPr() if is_cell else element.get_or_add_pPr()
    tag = 'w:tcBorders' if is_cell else 'w:pBdr'
    borders = pr.find(qn(tag))
    if borders is None:
        borders = OxmlElement(tag)
        pr.append(borders)
    for edge in ('top', 'left', 'bottom', 'right'):
        existing = borders.find(qn('w:' + edge))
        if existing is not None:
            borders.remove(existing)
        if edge in edges:
            borders.append(_el('w:' + edge, val=val, sz=str(size), space='0', color=color))
        else:
            borders.append(_el('w:' + edge, val='nil'))


def fixed_layout(table):
    """Stop Word re-flowing the columns we sized."""
    pr = table._tbl.tblPr
    for old in pr.findall(qn('w:tblLayout')):
        pr.remove(old)
    pr.append(_el('w:tblLayout', type='fixed'))


def cell_margins(cell, top=60, left=100, bottom=60, right=100):
    pr = cell._tc.get_or_add_tcPr()
    margins = OxmlElement('w:tcMar')
    for name, value in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        margins.append(_el('w:' + name, w=str(value), type='dxa'))
    pr.append(margins)


def keep_with_next(paragraph):
    paragraph.paragraph_format.keep_with_next = True


def repeat_header(row):
    pr = row._tr.get_or_add_trPr()
    pr.append(_el('w:tblHeader', val='true'))


def cant_split(row):
    pr = row._tr.get_or_add_trPr()
    pr.append(_el('w:cantSplit'))


def add_field(paragraph, instruction, default_text=''):
    """Insert a real Word field, e.g. PAGE, NUMPAGES, TOC."""
    run = paragraph.add_run()
    run._r.append(_el('w:fldChar', fldCharType='begin'))
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = instruction
    run2 = paragraph.add_run()
    run2._r.append(instr)
    run3 = paragraph.add_run()
    run3._r.append(_el('w:fldChar', fldCharType='separate'))
    run4 = paragraph.add_run(default_text)
    run5 = paragraph.add_run()
    run5._r.append(_el('w:fldChar', fldCharType='end'))
    return run4


# ---------------------------------------------------------------------------
# numbering (real numbered lists, restarting per procedure)
# ---------------------------------------------------------------------------
class Numbering:
    """One numbering definition per list, so every procedure starts again at 1.

    Word and Pages both restart a list that has its own abstract numbering; a shared
    one with start overrides is honoured by Word but not by Pages.
    """

    def __init__(self, document):
        self.part = document.part.numbering_part.element
        self._abstract_id = max([int(node.get(qn('w:abstractNumId')))
                                 for node in self.part.findall(qn('w:abstractNum'))], default=-1) + 1
        self._num_id = max([int(node.get(qn('w:numId')))
                            for node in self.part.findall(qn('w:num'))], default=0) + 1

    def _build_abstract(self, abstract_id):
        abstract = _el('w:abstractNum', abstractNumId=str(abstract_id))
        abstract.append(_el('w:multiLevelType', val='hybridMultilevel'))
        for level in range(3):
            lvl = _el('w:lvl', ilvl=str(level))
            lvl.append(_el('w:start', val='1'))
            lvl.append(_el('w:numFmt', val=('decimal', 'lowerLetter', 'lowerRoman')[level]))
            lvl.append(_el('w:lvlText', val='%%%d.' % (level + 1)))
            lvl.append(_el('w:lvlJc', val='left'))
            ppr = OxmlElement('w:pPr')
            ppr.append(_el('w:ind', left=str(360 + 360 * level), hanging='360'))
            lvl.append(ppr)
            rpr = OxmlElement('w:rPr')
            rpr.append(_el('w:rFonts', ascii=BODY_FONT, hAnsi=BODY_FONT, hint='default'))
            lvl.append(rpr)
            abstract.append(lvl)
        # abstractNum elements must precede the num elements
        first_num = self.part.find(qn('w:num'))
        if first_num is not None:
            first_num.addprevious(abstract)
        else:
            self.part.append(abstract)

    def new_list(self):
        """A new list with its own definition, starting at 1."""
        abstract_id = self._abstract_id
        self._abstract_id += 1
        self._build_abstract(abstract_id)
        num = _el('w:num', numId=str(self._num_id))
        num.append(_el('w:abstractNumId', val=str(abstract_id)))
        self.part.append(num)
        self._num_id += 1
        return self._num_id - 1


def apply_numbering(paragraph, num_id, level=0):
    ppr = paragraph._p.get_or_add_pPr()
    numpr = OxmlElement('w:numPr')
    numpr.append(_el('w:ilvl', val=str(level)))
    numpr.append(_el('w:numId', val=str(num_id)))
    ppr.append(numpr)


# ---------------------------------------------------------------------------
# inline markdown
# ---------------------------------------------------------------------------
INLINE_RE = re.compile(r'(\*\*.+?\*\*|(?<!\*)\*[^*\n]+?\*(?!\*)|`[^`\n]+?`)')


def add_inline(paragraph, text, base_bold=False, base_italic=False,
               size=None, color=None, font=None):
    """Render **bold**, *italic* and `code` into a paragraph."""
    text = text.replace('\\|', '|')
    for chunk in INLINE_RE.split(text):
        if not chunk:
            continue
        bold, italic, mono = base_bold, base_italic, False
        if chunk.startswith('**') and chunk.endswith('**') and len(chunk) > 4:
            chunk, bold = chunk[2:-2], True
        elif chunk.startswith('*') and chunk.endswith('*') and len(chunk) > 2:
            chunk, italic = chunk[1:-1], True
        elif chunk.startswith('`') and chunk.endswith('`') and len(chunk) > 2:
            chunk, mono = chunk[1:-1], True
        run = paragraph.add_run(chunk)
        run.bold = bold
        run.italic = italic
        if mono:
            run.font.name = MONO_FONT
            run.font.size = Pt((size or 10) - 0.5)
            run.font.color.rgb = RGBColor.from_string(PRIMARY)
        else:
            if font:
                run.font.name = font
            if size:
                run.font.size = Pt(size)
            if color:
                run.font.color.rgb = RGBColor.from_string(color)
    return paragraph


# ---------------------------------------------------------------------------
# document furniture
# ---------------------------------------------------------------------------
def configure_styles(document):
    normal = document.styles['Normal']
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string('1A1A1A')
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.12

    sizes = {'Heading 1': (20, PRIMARY, True), 'Heading 2': (15, PRIMARY, True),
             'Heading 3': (12.5, SECONDARY, True), 'Heading 4': (11, SECONDARY, False)}
    for name, (size, color, caps) in sizes.items():
        style = document.styles[name]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor.from_string(color)
        fmt = style.paragraph_format
        fmt.space_before = Pt(16 if name == 'Heading 1' else 12)
        fmt.space_after = Pt(8 if name == 'Heading 1' else 4)
        fmt.keep_with_next = True
        if name == 'Heading 4':
            style.font.italic = True

    for name in ('List Bullet', 'List Number'):
        style = document.styles[name]
        style.font.name = BODY_FONT
        style.font.size = Pt(10.5)
        style.paragraph_format.space_after = Pt(3)


def page_setup(section, first_page=False):
    section.page_width = PAGE_W
    section.page_height = PAGE_H
    section.left_margin = MARGIN_LR
    section.right_margin = MARGIN_LR
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.8)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(0.9)


def build_header(section):
    paragraph = section.header.paragraphs[0]
    paragraph.text = ''
    paragraph.paragraph_format.space_after = Pt(2)
    tab_stops = paragraph.paragraph_format.tab_stops
    tab_stops.add_tab_stop(CONTENT_W, WD_ALIGN_PARAGRAPH.RIGHT)
    left = paragraph.add_run(DOC_TITLE)
    left.font.size = Pt(8)
    left.font.color.rgb = RGBColor.from_string(SECONDARY)
    left.bold = True
    right = paragraph.add_run('\tVersion ' + VERSION)
    right.font.size = Pt(8)
    right.font.color.rgb = RGBColor.from_string('6B6B6B')
    set_borders(paragraph._p, {'bottom'}, RULE, size=4)


def build_footer(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.text = ''
    paragraph.paragraph_format.space_before = Pt(2)
    tab_stops = paragraph.paragraph_format.tab_stops
    tab_stops.add_tab_stop(CONTENT_W, WD_ALIGN_PARAGRAPH.RIGHT)
    left = paragraph.add_run(PUBLISHER)
    left.font.size = Pt(8)
    left.font.color.rgb = RGBColor.from_string('6B6B6B')
    paragraph.add_run('\t').font.size = Pt(8)
    for text in ('Page ',):
        run = paragraph.add_run(text)
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor.from_string('6B6B6B')
    add_field(paragraph, ' PAGE ', '1').font.size = Pt(8)
    run = paragraph.add_run(' of ')
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string('6B6B6B')
    add_field(paragraph, ' NUMPAGES ', '1').font.size = Pt(8)
    set_borders(paragraph._p, {'top'}, RULE, size=4)


def enable_update_fields(document):
    settings = document.settings.element
    for old in settings.findall(qn('w:updateFields')):
        settings.remove(old)
    settings.append(_el('w:updateFields', val='true'))


# ---------------------------------------------------------------------------
# block builders
# ---------------------------------------------------------------------------
class Builder:
    def __init__(self, document):
        self.doc = document
        self.numbering = Numbering(document)
        self.figures = []
        self.chapter = 0

    # -- plain text ---------------------------------------------------------
    def para(self, text, style=None, space_after=None):
        paragraph = self.doc.add_paragraph(style=style)
        add_inline(paragraph, text)
        if space_after is not None:
            paragraph.paragraph_format.space_after = Pt(space_after)
        return paragraph

    def heading(self, text, level):
        if level == 1:
            # A numbered chapter ("7 Printers") drives the figure numbering;
            # front matter and part dividers do not.
            match = re.match(r'^(\d+)[.\s]', text)
            self.chapter = int(match.group(1)) if match else 0
            self.page_break()
        paragraph = self.doc.add_heading(level=level)
        add_inline(paragraph, text, base_bold=True)
        if level == 1:
            set_borders(paragraph._p, {'bottom'}, PRIMARY, size=12)
            paragraph.paragraph_format.space_after = Pt(12)
        return paragraph

    def page_break(self):
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.add_run().add_break(WD_BREAK.PAGE)

    # -- lists --------------------------------------------------------------
    def numbered(self, items):
        num_id = self.numbering.new_list()
        for level, text in items:
            paragraph = self.doc.add_paragraph(style='List Paragraph')
            add_inline(paragraph, text)
            apply_numbering(paragraph, num_id, level)
            fmt = paragraph.paragraph_format
            fmt.left_indent = Pt(18 + 18 * level)
            fmt.first_line_indent = Pt(-18)
            fmt.space_after = Pt(4)

    def bullets(self, items):
        for level, text in items:
            paragraph = self.doc.add_paragraph(style='List Bullet')
            add_inline(paragraph, text)
            fmt = paragraph.paragraph_format
            fmt.left_indent = Pt(18 + 18 * level)
            fmt.first_line_indent = Pt(-12)
            fmt.space_after = Pt(3)

    # -- table --------------------------------------------------------------
    def table(self, rows, widths=None):
        header, body = rows[0], rows[1:]
        table = self.doc.add_table(rows=1, cols=len(header))
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        table.autofit = False
        fixed_layout(table)
        if not widths:
            weights = [max(len(str(cell)) for cell in column) or 1
                       for column in zip(*rows)]
            total = sum(weights)
            widths = [w / total for w in weights]
        # keep every column usable
        widths = [max(w, 0.07) for w in widths]
        scale = sum(widths)
        widths = [w / scale for w in widths]
        column_widths = [Emu(int(CONTENT_W * w)) for w in widths]

        head_cells = table.rows[0].cells
        for index, text in enumerate(header):
            cell = head_cells[index]
            cell.text = ''
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            add_inline(paragraph, text, base_bold=True, size=9.5, color='FFFFFF')
            shade(cell._tc, PRIMARY)
            cell_margins(cell)
        repeat_header(table.rows[0])
        cant_split(table.rows[0])

        for row_index, row in enumerate(body):
            cells = table.add_row().cells
            cant_split(table.rows[-1])
            for index, text in enumerate(row):
                cell = cells[index]
                cell.text = ''
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.space_after = Pt(0)
                add_inline(paragraph, text, size=9.5)
                if row_index % 2 == 1:
                    shade(cell._tc, PRIMARY_TINT)
                cell_margins(cell)

        for row in table.rows:
            for index, cell in enumerate(row.cells):
                cell.width = column_widths[index]
                set_borders(cell._tc, {'top', 'left', 'bottom', 'right'}, RULE, size=2)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)
        return table

    # -- callout ------------------------------------------------------------
    def callout(self, kind, lines):
        label, accent, tint = CALLOUTS[kind]
        table = self.doc.add_table(rows=1, cols=2)
        table.autofit = False
        fixed_layout(table)
        bar, body = table.rows[0].cells
        bar.width = Emu(int(Cm(0.12)))
        body.width = Emu(int(CONTENT_W - Cm(0.12)))
        bar.text = ''
        shade(bar._tc, accent)
        set_borders(bar._tc, set(), accent)
        cell_margins(bar, 0, 0, 0, 0)

        body.text = ''
        shade(body._tc, tint)
        set_borders(body._tc, set(), tint)
        cell_margins(body, 90, 150, 90, 130)
        first = body.paragraphs[0]
        first.paragraph_format.space_after = Pt(2)
        run = first.add_run(label.upper())
        run.bold = True
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor.from_string(accent)
        for index, line in enumerate(lines):
            paragraph = body.add_paragraph() if index or True else first
            paragraph.paragraph_format.space_after = Pt(0 if index == len(lines) - 1 else 4)
            add_inline(paragraph, line, size=10)
        cant_split(table.rows[0])
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)
        return table

    # -- quoted on-screen message -------------------------------------------
    def quote(self, lines):
        for index, line in enumerate(lines):
            paragraph = self.doc.add_paragraph()
            fmt = paragraph.paragraph_format
            fmt.left_indent = Cm(0.8)
            fmt.space_before = Pt(6 if index == 0 else 0)
            fmt.space_after = Pt(8 if index == len(lines) - 1 else 0)
            add_inline(paragraph, line, size=10, color='3A3A3A', base_italic=True)
            edges = {'left'}
            set_borders(paragraph._p, edges, SECONDARY, size=12)
        return None

    # -- monospace block ----------------------------------------------------
    def code(self, lines):
        table = self.doc.add_table(rows=1, cols=1)
        table.autofit = False
        fixed_layout(table)
        cell = table.rows[0].cells[0]
        cell.width = Emu(int(CONTENT_W))
        cell.text = ''
        shade(cell._tc, MONO_SHADE)
        set_borders(cell._tc, {'top', 'left', 'bottom', 'right'}, RULE, size=2)
        cell_margins(cell, 110, 150, 110, 150)
        for index, line in enumerate(lines):
            paragraph = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(line or ' ')
            run.font.name = MONO_FONT
            run.font.size = Pt(8.8)
            run.font.color.rgb = RGBColor.from_string('333333')
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)
        return table

    # -- part divider -------------------------------------------------------
    def part(self, number, title, blurb):
        self.chapter = 0
        self.page_break()
        for _ in range(4):
            self.doc.add_paragraph().paragraph_format.space_after = Pt(10)
        label = self.doc.add_heading(level=1)
        label.alignment = WD_ALIGN_PARAGRAPH.CENTER
        label.paragraph_format.space_after = Pt(2)
        run = label.add_run('Part %s' % number)
        run.bold = True
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor.from_string(SECONDARY)
        run.font.name = BODY_FONT

        name = self.doc.add_paragraph()
        name.alignment = WD_ALIGN_PARAGRAPH.CENTER
        name.paragraph_format.space_after = Pt(10)
        run = name.add_run(title)
        run.bold = True
        run.font.size = Pt(26)
        run.font.color.rgb = RGBColor.from_string(PRIMARY)

        rule = self.doc.add_paragraph()
        rule.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rule.paragraph_format.space_after = Pt(12)
        set_borders(rule._p, {'bottom'}, RULE, size=8)

        if blurb:
            text = self.doc.add_paragraph()
            text.alignment = WD_ALIGN_PARAGRAPH.CENTER
            text.paragraph_format.left_indent = Cm(2.2)
            text.paragraph_format.right_indent = Cm(2.2)
            add_inline(text, blurb, size=11, color='4A4A4A', base_italic=True)

    # -- figure: the real screenshot when we have it, a placeholder when not --
    def figure(self, figure_id, caption, instruction, navigation='', capture='',
               data='', width_pct=100, source=''):
        seq = len([f for f in self.figures if f['chapter'] == self.chapter]) + 1
        image = FIGURE_DIR / (figure_id + '.png')
        self.figures.append({
            'id': figure_id, 'chapter': self.chapter, 'seq': seq,
            'caption': caption, 'instruction': instruction,
            'navigation': navigation, 'capture': capture, 'data': data,
            'source': source, 'have_image': image.exists(),
        })
        if image.exists():
            self._image(image, width_pct)
        else:
            self._placeholder(figure_id, instruction)
        self._caption(seq, caption)

    def _image(self, path, width_pct):
        with Image.open(path) as picture:
            pixel_w, pixel_h = picture.size
        width = CONTENT_W * min(max(width_pct, 10), 100) / 100.0
        height = width * pixel_h / float(pixel_w)
        if height > MAX_FIGURE_H:                 # tall portrait shots
            height = MAX_FIGURE_H
            width = height * pixel_w / float(pixel_h)
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.keep_with_next = True
        run = paragraph.add_run()
        run.add_picture(str(path), width=Emu(int(width)), height=Emu(int(height)))
        # a hairline frame so a white screenshot does not float on the page
        set_borders(paragraph._p, {'top', 'left', 'bottom', 'right'}, RULE, size=4)
        return paragraph

    def _caption(self, seq, caption):
        label = self.doc.add_paragraph()
        label.alignment = WD_ALIGN_PARAGRAPH.CENTER
        label.paragraph_format.space_before = Pt(4)
        label.paragraph_format.space_after = Pt(10)
        run = label.add_run('Figure %d-%d: ' % (self.chapter, seq))
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor.from_string(PRIMARY)
        add_inline(label, caption, size=9, color='444444')
        return label

    def _placeholder(self, figure_id, instruction):
        table = self.doc.add_table(rows=1, cols=1)
        table.autofit = False
        fixed_layout(table)
        cell = table.rows[0].cells[0]
        cell.width = Emu(int(CONTENT_W))
        cell.text = ''
        shade(cell._tc, 'F6FAFA')
        set_borders(cell._tc, {'top', 'left', 'bottom', 'right'}, SECONDARY, size=6, val='dashed')
        cell_margins(cell, 220, 150, 220, 150)

        first = cell.paragraphs[0]
        first.alignment = WD_ALIGN_PARAGRAPH.CENTER
        first.paragraph_format.space_after = Pt(3)
        run = first.add_run(figure_id + '.png')
        run.bold = True
        run.font.size = Pt(10.5)
        run.font.name = MONO_FONT
        run.font.color.rgb = RGBColor.from_string(PRIMARY)

        second = cell.add_paragraph()
        second.alignment = WD_ALIGN_PARAGRAPH.CENTER
        second.paragraph_format.space_after = Pt(0)
        add_inline(second, instruction, size=9, color='6B6B6B', base_italic=True)
        cant_split(table.rows[0])
        return table


# ---------------------------------------------------------------------------
# cover & control pages
# ---------------------------------------------------------------------------
def build_cover(document):
    band = document.add_table(rows=1, cols=1)
    band.autofit = False
    fixed_layout(band)
    cell = band.rows[0].cells[0]
    cell.width = Emu(int(CONTENT_W))
    cell.text = ''
    shade(cell._tc, PRIMARY)
    set_borders(cell._tc, set(), PRIMARY)
    cell_margins(cell, 900, 400, 900, 400)

    title = cell.paragraphs[0]
    title.paragraph_format.space_after = Pt(6)
    run = title.add_run(PRODUCT)
    run.bold = True
    run.font.size = Pt(30)
    run.font.color.rgb = RGBColor.from_string('FFFFFF')

    subtitle = cell.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(0)
    run = subtitle.add_run('User Manual')
    run.font.size = Pt(19)
    run.font.color.rgb = RGBColor.from_string('D3ECEE')

    strap = cell.add_paragraph()
    strap.paragraph_format.space_before = Pt(10)
    strap.paragraph_format.space_after = Pt(0)
    run = strap.add_run('One management system for quality, environment and safety.')
    run.italic = True
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor.from_string('B8E0E4')

    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(26)

    facts = [
        ('Product', PRODUCT + '  (package tk_iso_compliance_master: the app, its Community and Enterprise connections)'),
        ('Platform', PLATFORM + ' — Community and Enterprise'),
        ('Software version', VERSION),
        ('Document version', '1.0.0'),
        ('Issue date', ISSUE_DATE),
        ('Publisher', PUBLISHER),
        ('Support', SUPPORT),
        ('Audience', 'Quality, environment and safety managers, auditors, process owners, top management, Odoo administrators'),
    ]
    table = document.add_table(rows=0, cols=2)
    table.autofit = False
    fixed_layout(table)
    for index, (key, value) in enumerate(facts):
        cells = table.add_row().cells
        cells[0].width = Emu(int(CONTENT_W * 0.28))
        cells[1].width = Emu(int(CONTENT_W * 0.72))
        for cell_index, text in enumerate((key, value)):
            cell = cells[cell_index]
            cell.text = ''
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(text)
            run.font.size = Pt(10)
            run.bold = cell_index == 0
            run.font.color.rgb = RGBColor.from_string(PRIMARY if cell_index == 0 else '2A2A2A')
            cell_margins(cell, 80, 0, 80, 100)
            set_borders(cell._tc, {'bottom'}, 'D6E6E8', size=2)
        cant_split(table.rows[-1])

    for _ in range(2):
        document.add_paragraph().paragraph_format.space_after = Pt(12)

    legal = document.add_paragraph()
    legal.paragraph_format.space_after = Pt(2)
    set_borders(legal._p, {'top'}, RULE, size=4)
    run = legal.add_run(
        '© 2020–2026 %s All rights reserved. Licensed under OPL-1.' % PUBLISHER)
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor.from_string('6B6B6B')
    note = document.add_paragraph()
    run = note.add_run(
        'Odoo is a trademark of Odoo S.A. All other marks belong to their owners.')
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor.from_string('6B6B6B')


def build_toc(builder):
    builder.page_break()
    heading = builder.doc.add_heading(level=1)
    add_inline(heading, 'Table of Contents', base_bold=True)
    set_borders(heading._p, {'bottom'}, PRIMARY, size=12)
    hint = builder.doc.add_paragraph()
    run = hint.add_run(
        'If the list below is empty, click it and press F9 (Word: References ▸ Update Table) '
        'to build it from the headings.')
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string('6B6B6B')
    paragraph = builder.doc.add_paragraph()
    add_field(paragraph, r' TOC \o "1-3" \h \z \u ',
              'Right-click here and choose “Update Field” to build the table of contents.')


# ---------------------------------------------------------------------------
# markdown parsing
# ---------------------------------------------------------------------------
FIG_RE = re.compile(
    r'^!\[(?P<id>FIG-[\w-]+)\]\s*'
    r'caption:\s*(?P<caption>.*?)\s*\|\s*'
    r'shoot:\s*(?P<instruction>.*?)\s*\|\s*'
    r'nav:\s*(?P<nav>.*?)\s*\|\s*'
    r'capture:\s*(?P<capture>.*?)\s*\|\s*'
    r'data:\s*(?P<data>.*?)'
    r'(?:\s*\|\s*w:\s*(?P<width>\d+))?'
    r'(?:\s*\|\s*src:\s*(?P<src>[\w.\-]+))?\s*$')



def join_wrapped(lines):
    """Callout and quote lines wrapped in the source make one paragraph; an empty '>' line starts the next."""
    paragraphs, current = [], []
    for line in lines:
        if line:
            current.append(line)
        elif current:
            paragraphs.append(' '.join(current))
            current = []
    if current:
        paragraphs.append(' '.join(current))
    return paragraphs


def is_continuation(line):
    """An indented, non-empty line that starts no list item, table, quote, figure or block: the wrapped rest of an item."""
    return bool(line.strip()) and line[:1] in (' ', '\t') and not re.match(
        r'^\s*([-*]\s|\d+\.\s|\||>|```|!\[FIG|\{\{|#)', line)

def split_row(line):
    line = line.strip().strip('|')
    return [cell.strip() for cell in re.split(r'(?<!\\)\|', line)]


def render(builder, lines):
    index = 0
    total = len(lines)
    while index < total:
        line = lines[index]
        stripped = line.strip()

        if not stripped:
            index += 1
            continue

        # directives
        if stripped == '{{TOC}}':
            build_toc(builder)
            index += 1
            continue
        if stripped == '{{PAGEBREAK}}':
            builder.page_break()
            index += 1
            continue
        part = re.match(r'^\{\{PART\|(?P<no>[^|]+)\|(?P<title>[^|]+)\|(?P<blurb>[^}]*)\}\}$', stripped)
        if part:
            builder.part(part.group('no').strip(), part.group('title').strip(),
                         part.group('blurb').strip())
            index += 1
            continue

        # figure placeholder
        match = FIG_RE.match(stripped)
        if match:
            builder.figure(match.group('id'), match.group('caption'),
                           match.group('instruction'), match.group('nav'),
                           match.group('capture'), match.group('data'),
                           int(match.group('width') or 100), match.group('src') or '')
            index += 1
            continue

        # heading
        if stripped.startswith('#'):
            level = len(stripped) - len(stripped.lstrip('#'))
            builder.heading(stripped[level:].strip(), min(level, 4))
            index += 1
            continue

        # fenced code / diagram
        if stripped.startswith('```'):
            index += 1
            block = []
            while index < total and not lines[index].strip().startswith('```'):
                block.append(lines[index].rstrip())
                index += 1
            index += 1
            builder.code(block)
            continue

        # callout
        callout = re.match(r'^>\s*\[!(NOTE|IMPORTANT|WARNING)\]\s*(.*)$', stripped)
        if callout:
            kind = callout.group(1)
            body = [callout.group(2)] if callout.group(2) else []
            index += 1
            while index < total and lines[index].strip().startswith('>'):
                body.append(lines[index].strip().lstrip('>').strip())
                index += 1
            builder.callout(kind, join_wrapped(body))
            continue

        # plain block quote: an on-screen message quoted verbatim
        if stripped.startswith('>'):
            body = []
            while index < total and lines[index].strip().startswith('>'):
                body.append(lines[index].strip().lstrip('>').strip())
                index += 1
            builder.quote(join_wrapped(body))
            continue

        # table
        if stripped.startswith('|'):
            rows = []
            while index < total and lines[index].strip().startswith('|'):
                row = lines[index].strip()
                if not re.match(r'^\|[\s:|-]+\|$', row):
                    rows.append(split_row(row))
                index += 1
            if rows:
                builder.table(rows)
            continue

        # numbered list
        if re.match(r'^\d+\.\s', stripped):
            items = []
            while index < total:
                current = lines[index]
                if re.match(r'^\s*\d+\.\s', current):
                    level = (len(current) - len(current.lstrip())) // 3
                    items.append((min(level, 2), re.sub(r'^\s*\d+\.\s+', '', current).rstrip()))
                    index += 1
                elif items and is_continuation(current):
                    items[-1] = (items[-1][0], items[-1][1] + ' ' + current.strip())
                    index += 1
                elif current.strip() == '' and index + 1 < total and re.match(r'^\s*\d+\.\s', lines[index + 1]):
                    index += 1
                else:
                    break
            builder.numbered(items)
            continue

        # bullet list
        if re.match(r'^\s*[-*]\s', line):
            items = []
            while index < total and (re.match(r'^\s*[-*]\s', lines[index])
                                     or (items and is_continuation(lines[index]))):
                current = lines[index]
                if not re.match(r'^\s*[-*]\s', current):
                    items[-1] = (items[-1][0], items[-1][1] + ' ' + current.strip())
                    index += 1
                    continue
                level = (len(current) - len(current.lstrip())) // 2
                items.append((min(level, 2), re.sub(r'^\s*[-*]\s+', '', current).rstrip()))
                index += 1
            builder.bullets(items)
            continue

        # paragraph
        block = [stripped]
        index += 1                      # always advance: never loop on an odd line
        while index < total and lines[index].strip() and not re.match(
                r'^(#|\||>|```|\s*[-*]\s|\s*\d+\.\s|!\[FIG|\{\{)', lines[index]):
            block.append(lines[index].strip())
            index += 1
        builder.para(' '.join(block))


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    here = Path(__file__).parent
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else here / 'ISO_Compliance_User_Manual.md'
    output = Path(sys.argv[2]) if len(sys.argv) > 2 else here / 'ISO_Compliance_User_Manual.docx'

    document = Document()
    configure_styles(document)
    section = document.sections[0]
    page_setup(section)
    section.different_first_page_header_footer = True
    build_header(section)
    build_footer(section)
    enable_update_fields(document)

    document.core_properties.title = DOC_TITLE
    document.core_properties.author = PUBLISHER
    document.core_properties.subject = '%s on %s' % (PRODUCT, PLATFORM)
    document.core_properties.category = 'User Manual'
    document.core_properties.comments = 'Generated from ISO_Compliance_User_Manual.md'

    build_cover(document)

    builder = Builder(document)
    text = source.read_text(encoding='utf-8')
    render(builder, text.splitlines())

    document.save(str(output))

    figures = here / 'figures.json'
    import json
    figures.write_text(json.dumps(builder.figures, indent=2), encoding='utf-8')
    with_image = sum(1 for figure in builder.figures if figure['have_image'])
    print('Wrote %s (%d chapters, %d figures: %d screenshots, %d placeholders)'
          % (output.name, builder.chapter, len(builder.figures),
             with_image, len(builder.figures) - with_image))


if __name__ == '__main__':
    main()
