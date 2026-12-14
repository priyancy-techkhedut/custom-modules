#!/usr/bin/env python3
"""Screenshot checklist (.xlsx) from a manual's Markdown.

    python3 build_checklist.py manual.md out.xlsx "Gantt Master"
"""
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

md_path, out, product = sys.argv[1], sys.argv[2], sys.argv[3]
base = os.path.dirname(os.path.abspath(md_path))
NAVY, PALE, RULE, WHITE = '14324A', 'F2F8FD', 'D9E8F5', 'FFFFFF'
IMG = re.compile(r'^!\[Figure ([^:]+):\s*(.*?)\]\(figures/([^)]+)\)\s*$')
FIG = re.compile(r'^<!--\s*fig:(.*)-->\s*$')
H1 = re.compile(r'^# (.+)$')

rows, chapter = [], ''
lines = open(md_path, encoding='utf-8').read().split('\n')
for i, line in enumerate(lines):
    if (m := H1.match(line)):
        chapter = m.group(1).strip()
    if (m := IMG.match(line)):
        meta = {}
        if i + 1 < len(lines) and (f := FIG.match(lines[i + 1])):
            meta = {k.strip(): v.strip() for k, v in (p.split('=', 1) for p in f.group(1).split('|') if '=' in p)}
        fname = m.group(3)
        exists = os.path.exists(os.path.join(base, 'figures', fname))
        rows.append([fname.rsplit('.', 1)[0], fname, chapter, f'Figure {m.group(1)}: {m.group(2)}', meta.get('nav', ''),
                     meta.get('capture', ''), meta.get('data', ''), 'Captured' if exists else 'To capture',
                     meta.get('shot', ''), ''])

thin = Side(style='thin', color=RULE)
border = Border(left=thin, right=thin, top=thin, bottom=thin)
head_font = Font(name='Calibri', bold=True, color=WHITE, size=11)
head_fill = PatternFill('solid', fgColor=NAVY)
wrap = Alignment(wrap_text=True, vertical='top')


def header(ws, cols, widths):
    ws.append(cols)
    for c, w in enumerate(widths, 1):
        cell = ws.cell(row=1, column=c)
        cell.font, cell.fill, cell.border = head_font, head_fill, border
        cell.alignment = Alignment(vertical='center', wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = 'A2'


wb = Workbook()
ws = wb.active
ws.title = 'Figures'
cols = ['Figure ID', 'File Name', 'Chapter', 'Caption', 'Navigation Path', 'What to Capture', 'Setup / Demo Data',
        'Status', 'Source Shot', 'Notes']
header(ws, cols, [13, 17, 30, 42, 34, 46, 40, 14, 26, 28])
for r, row in enumerate(rows, 2):
    ws.append(row)
    for c in range(1, len(cols) + 1):
        cell = ws.cell(row=r, column=c)
        cell.alignment, cell.border = wrap, border
        cell.font = Font(name='Calibri', size=10)
        if r % 2 == 1:
            cell.fill = PatternFill('solid', fgColor=PALE)
last = max(2, len(rows) + 1)
dv = DataValidation(type='list', formula1='"To capture,Captured,Needs retake,Approved,Not applicable"', allow_blank=False)
dv.error, dv.errorTitle = 'Pick a status from the list.', 'Status'
ws.add_data_validation(dv)
dv.add(f'H2:H{last + 200}')
ws.auto_filter.ref = f'A1:J{last}'
for status, colour in (('Captured', 'D3F0DA'), ('Approved', 'B8E2C4'), ('Needs retake', 'FDE2C8'), ('To capture', 'FFF4CC')):
    ws.conditional_formatting.add(f'H2:H{last + 200}', CellIsRule(operator='equal', formula=[f'"{status}"'],
                                                                   fill=PatternFill('solid', fgColor=colour)))

ps = wb.create_sheet('Progress Summary')
header(ps, ['Status', 'Figures', 'Share'], [22, 12, 12])
statuses = ['To capture', 'Captured', 'Needs retake', 'Approved', 'Not applicable']
for k, s in enumerate(statuses, 2):
    ps.append([s, f'=COUNTIF(Figures!$H$2:$H${last + 200},A{k})', f'=IF($B${len(statuses) + 2}=0,0,B{k}/$B${len(statuses) + 2})'])
total_row = len(statuses) + 2
ps.append(['Total', f'=COUNTA(Figures!$A$2:$A${last + 200})', f'=IF(B{total_row}=0,0,SUM(B3,B5)/B{total_row})'])
for r in range(2, total_row + 1):
    for c in range(1, 4):
        cell = ps.cell(row=r, column=c)
        cell.border = border
        cell.font = Font(name='Calibri', size=11, bold=(r == total_row))
    ps.cell(row=r, column=3).number_format = '0%'
ps.cell(row=total_row + 2, column=1, value='"Share" on the Total row = Captured + Approved, as a share of all figures.').font = Font(italic=True, size=9, color='506E86')
ps.cell(row=total_row + 4, column=1, value='Figures per chapter').font = Font(bold=True, color=NAVY)
chapters = list(dict.fromkeys(r[2] for r in rows))
ps.cell(row=total_row + 5, column=1, value='Chapter').font = head_font
ps.cell(row=total_row + 5, column=1).fill = head_fill
ps.cell(row=total_row + 5, column=2, value='Figures').font = head_font
ps.cell(row=total_row + 5, column=2).fill = head_fill
ps.cell(row=total_row + 5, column=3, value='Captured').font = head_font
ps.cell(row=total_row + 5, column=3).fill = head_fill
for k, ch in enumerate(chapters):
    r = total_row + 6 + k
    ps.cell(row=r, column=1, value=ch).border = border
    ps.cell(row=r, column=2, value=f'=COUNTIF(Figures!$C$2:$C${last + 200},A{r})').border = border
    ps.cell(row=r, column=3, value=f'=COUNTIFS(Figures!$C$2:$C${last + 200},A{r},Figures!$H$2:$H${last + 200},"Captured")').border = border
ps.column_dimensions['A'].width = 52

cs = wb.create_sheet('Capture Standards')
header(cs, ['Topic', 'Standard'], [26, 100])
standards = [
    ('Database', 'Odoo 19 Enterprise with the Gantt Master demo data (projects Riverside Office Tower, ERP Rollout – Phase 2, Product Launch Q1). Use a copy of the demo database, never a customer database.'),
    ('User', 'Log in as admin (Mitchell Admin) unless the figure shows a role: Viewer = gantt.viewer (Meera Joshi), Planner = gantt.planner (Diya Patel), Administrator = gantt.manager (Aarav Shah). Demo passwords equal the login.'),
    ('Browser window', '1600 × 1000 CSS pixels at 100 % zoom (device scale 1). Below 1600 px the Gantt toolbar hides its button labels.'),
    ('Colour scheme', 'Odoo light mode. Gantt Master theme Sky (the default), unless the figure is about themes.'),
    ('Gantt state', 'Zoom Weeks; Critical Path and Links on; Baseline, Float, Workload and Driving Path off; side panels closed; unless the figure needs otherwise. Clear localStorage keys tk_gantt_neo.panels and tk_gantt_neo.direction first.'),
    ('Language and direction', 'English (US), left to right. The right-to-left figure sets localStorage tk_gantt_neo.direction = "rtl".'),
    ('Highlights', 'A 3 px gold (#F2B200) rounded box around the control the step talks about. No arrows, no blur.'),
    ('Personal data', 'Only demo names and example.com addresses. Never real customer data, real API keys or real e-mail addresses.'),
    ('Format', 'PNG, full window unless the caption names a dialog or panel (then crop to it with 8 px margin). Empty space below short forms is trimmed automatically.'),
    ('File names', 'FIG-<chapter>-<sequence>.png, as listed in the Figures sheet; the Markdown source refers to these names.'),
    ('Regenerating', 'Capture scripts (headless Chrome over CDP) are in the build folder: capture_core.py, capture_forms.py, capture_exchange.py, capture_retake.py. Then run build.sh to renumber, copy and rebuild the manuals.'),
]
for k, (t, s) in enumerate(standards, 2):
    cs.append([t, s])
    for c in (1, 2):
        cell = cs.cell(row=k, column=c)
        cell.alignment, cell.border = wrap, border
        cell.font = Font(name='Calibri', size=10, bold=(c == 1))
wb.save(out)
print(f'{os.path.basename(out)}: {len(rows)} figures, {sum(r[7] == "Captured" for r in rows)} captured')
