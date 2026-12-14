#!/usr/bin/env python3
"""Build Screenshot_Checklist.xlsx from figures.json (written by build_manual.py).

Usage:
    python3 build_manual.py && python3 build_checklist.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

PRIMARY = '042760'
SECONDARY = '2E5AAC'
TINT = 'E8EEFB'
RULE = 'B8C8EE'

STATUSES = ['Not started', 'Captured', 'Needs reshoot', 'Approved', 'Not needed']

HEAD_FILL = PatternFill('solid', fgColor=PRIMARY)
HEAD_FONT = Font(color='FFFFFF', bold=True, size=10, name='Calibri')
BODY_FONT = Font(size=10, name='Calibri')
MONO_FONT = Font(size=10, name='Consolas')
TINT_FILL = PatternFill('solid', fgColor=TINT)
THIN = Side(style='thin', color=RULE)
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TOP_WRAP = Alignment(vertical='top', wrap_text=True)

CHAPTER_TITLES = {
    1: 'Introduction to ISO Compliance',
    2: 'Roles and access rights',
    3: 'Quick start',
    4: 'Installing and settings',
    5: 'Standards, editions and transitions',
    6: 'Context, interested parties, processes and policies',
    7: 'Risks, opportunities, objectives and changes',
    8: 'Controlled documents',
    9: 'Competence and training',
    10: 'Measuring equipment and calibration',
    11: 'Nonconformities',
    12: 'Root cause analysis and corrective actions',
    13: 'Complaints, concerns and speak-up',
    14: 'Suppliers',
    15: 'Compliance obligations and emergency preparedness',
    16: 'Environmental aspects (ISO 14001)',
    17: 'Occupational health and safety (ISO 45001)',
    18: 'Internal audits',
    19: 'KPIs, dashboard and reports',
    20: 'Management review',
    21: 'Evidence for auditors and the portal',
    22: 'Signatures, locks and the audit trail',
    23: 'Connections with Community apps',
    24: 'Connections with Enterprise apps',
    25: 'AI agents',
    26: 'Menu map',
    27: 'Status reference',
    28: 'Scheduled actions and automation',
    29: 'Troubleshooting and error messages',
    30: 'Glossary',
    31: 'Appendices',
}

# Figures that are a rendered report rather than a screen capture. These carry no Odoo
# interface, so they do not go out of date when a menu gains an entry.
RENDERED_OUTPUTS = set()

# the main app, except the connections and the AI add-on
MODULE_FOR_CHAPTER = {23: 'tk_iso_compliance_* (Community connections)',
                      24: 'tk_iso_compliance_* (Enterprise connections)', 25: 'tk_iso_compliance_ai'}

# Screenshot name prefixes taken on a build older than the screens they show
OLD_PREFIXES = ()


def style_header(sheet, headers, widths):
    sheet.append(headers)
    for index, (header, width) in enumerate(zip(headers, widths), start=1):
        cell = sheet.cell(row=1, column=index)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = Alignment(vertical='center', wrap_text=True)
        cell.border = BORDER
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.row_dimensions[1].height = 30
    sheet.freeze_panes = 'A2'


def build_figures_sheet(workbook, figures):
    sources = {}
    source_file = Path(__file__).parent / 'figures' / 'SOURCES.json'
    if source_file.exists():
        sources = json.loads(source_file.read_text(encoding='utf-8'))

    sheet = workbook.active
    sheet.title = 'Figures'
    headers = ['Figure ID', 'File name', 'Chapter', 'Chapter title', 'Caption',
               'Navigation path', 'What to capture', 'Setup / demo data',
               'Module needed', 'Image', 'Source screenshot', 'Status',
               'Captured by', 'Notes']
    widths = [12, 16, 9, 28, 40, 40, 44, 38, 20, 10, 26, 15, 13, 34]
    style_header(sheet, headers, widths)

    for row_index, figure in enumerate(figures, start=2):
        chapter = figure['chapter']
        source = sources.get(figure['id'], '')
        # A rendered report has no Odoo chrome, so it cannot go stale the way a screenshot
        # of a screen can. Screens captured on an older build than the one they show need
        # recapturing (none at the moment: every figure was checked against the P3 build).
        rendered = figure['id'] in RENDERED_OUTPUTS
        old_build = bool(source) and source[:2] in OLD_PREFIXES
        if not figure['have_image']:
            status, note = 'Not started', 'No screenshot yet — capture as described.'
        elif old_build and not rendered:
            status = 'Needs reshoot'
            note = ('Screen captured during an earlier build (%s). The screen itself is right, but '
                    'the menus around it have gained entries since: recapture before release.'
                    % source[:2])
        else:
            status = 'Captured'
            note = ('Rendered report output — no interface around it, so it does not age.'
                    if rendered else '')
        sheet.append([
            figure['id'],
            figure['id'] + '.png',
            'Chapter %d' % chapter,
            CHAPTER_TITLES.get(chapter, ''),
            figure['caption'],
            figure['navigation'],
            figure['capture'] or figure['instruction'],
            figure['data'],
            MODULE_FOR_CHAPTER.get(chapter, 'tk_iso_compliance'),
            'Yes' if figure['have_image'] else 'No',
            source,
            status,
            '',
            note,
        ])
        for column in range(1, len(headers) + 1):
            cell = sheet.cell(row=row_index, column=column)
            cell.font = MONO_FONT if column in (1, 2, 11) else BODY_FONT
            cell.alignment = TOP_WRAP
            cell.border = BORDER
            if row_index % 2 == 1:
                cell.fill = TINT_FILL
        sheet.row_dimensions[row_index].height = 46

    last = len(figures) + 1
    validation = DataValidation(type='list', formula1='"%s"' % ','.join(STATUSES),
                                allow_blank=False, showDropDown=False)
    validation.prompt = 'Choose the capture status'
    validation.promptTitle = 'Status'
    sheet.add_data_validation(validation)
    validation.add('L2:L%d' % last)

    status_range = 'L2:L%d' % last
    sheet.conditional_formatting.add(status_range, CellIsRule(
        operator='equal', formula=['"Approved"'],
        fill=PatternFill('solid', fgColor='D9EAD3'), font=Font(color='274E13', size=10)))
    sheet.conditional_formatting.add(status_range, CellIsRule(
        operator='equal', formula=['"Not started"'],
        fill=PatternFill('solid', fgColor='FBE9E7'), font=Font(color='B02418', size=10)))
    sheet.conditional_formatting.add(status_range, CellIsRule(
        operator='equal', formula=['"Needs reshoot"'],
        fill=PatternFill('solid', fgColor='FCF2E2'), font=Font(color='B26B00', size=10)))
    sheet.conditional_formatting.add(status_range, CellIsRule(
        operator='equal', formula=['"Not needed"'],
        fill=PatternFill('solid', fgColor='EFEFEF'), font=Font(color='808080', size=10)))
    for value, colour in (('Captured', 'E8EEF7'),):
        sheet.conditional_formatting.add(status_range, CellIsRule(
            operator='equal', formula=['"%s"' % value],
            fill=PatternFill('solid', fgColor=colour)))

    sheet.auto_filter.ref = 'A1:N%d' % last
    return last


def build_progress_sheet(workbook, figures, last_row):
    sheet = workbook.create_sheet('Progress')
    sheet['A1'] = 'Screenshot progress'
    sheet['A1'].font = Font(size=16, bold=True, color=PRIMARY, name='Calibri')
    sheet['A2'] = 'ISO Compliance — User Manual v1.0'
    sheet['A2'].font = Font(size=10, italic=True, color='6B6B6B', name='Calibri')

    sheet['A4'] = 'By status'
    sheet['A4'].font = Font(size=12, bold=True, color=SECONDARY, name='Calibri')
    row = 5
    headers = ['Status', 'Figures', 'Share']
    for index, header in enumerate(headers, start=1):
        cell = sheet.cell(row=row, column=index, value=header)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.border = BORDER
    for offset, status in enumerate(STATUSES, start=1):
        target = row + offset
        sheet.cell(row=target, column=1, value=status).font = BODY_FONT
        formula = '=COUNTIF(Figures!$L$2:$L$%d,A%d)' % (last_row, target)
        sheet.cell(row=target, column=2, value=formula).font = BODY_FONT
        share = sheet.cell(row=target, column=3, value='=IF($B$%d=0,0,B%d/$B$%d)'
                           % (row + len(STATUSES) + 1, target, row + len(STATUSES) + 1))
        share.number_format = '0%'
        share.font = BODY_FONT
        for column in range(1, 4):
            sheet.cell(row=target, column=column).border = BORDER

    total_row = row + len(STATUSES) + 1
    sheet.cell(row=total_row, column=1, value='Total').font = Font(bold=True, size=10, name='Calibri')
    sheet.cell(row=total_row, column=2, value=len(figures)).font = Font(bold=True, size=10, name='Calibri')
    sheet.cell(row=total_row, column=3, value='=IF(B%d=0,0,1)' % total_row).number_format = '0%'
    for column in range(1, 4):
        cell = sheet.cell(row=total_row, column=column)
        cell.border = BORDER
        cell.fill = TINT_FILL

    start = total_row + 2
    sheet.cell(row=start, column=1, value='By chapter').font = Font(size=12, bold=True, color=SECONDARY, name='Calibri')
    head = start + 1
    for index, header in enumerate(['Chapter', 'Title', 'Figures', 'Approved', 'Done'], start=1):
        cell = sheet.cell(row=head, column=index, value=header)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.border = BORDER

    chapters = sorted({figure['chapter'] for figure in figures})
    for offset, chapter in enumerate(chapters, start=1):
        target = head + offset
        label = 'Chapter %d' % chapter
        count = sum(1 for figure in figures if figure['chapter'] == chapter)
        sheet.cell(row=target, column=1, value=label).font = BODY_FONT
        sheet.cell(row=target, column=2, value=CHAPTER_TITLES.get(chapter, '')).font = BODY_FONT
        sheet.cell(row=target, column=3, value=count).font = BODY_FONT
        sheet.cell(row=target, column=4,
                   value='=COUNTIFS(Figures!$C$2:$C$%d,A%d,Figures!$L$2:$L$%d,"Approved")'
                         % (last_row, target, last_row)).font = BODY_FONT
        done = sheet.cell(row=target, column=5, value='=IF(C%d=0,0,D%d/C%d)' % (target, target, target))
        done.number_format = '0%'
        done.font = BODY_FONT
        for column in range(1, 6):
            sheet.cell(row=target, column=column).border = BORDER
            if offset % 2 == 1:
                sheet.cell(row=target, column=column).fill = TINT_FILL

    for column, width in zip('ABCDE', (16, 44, 12, 12, 10)):
        sheet.column_dimensions[column].width = width


def build_standards_sheet(workbook):
    sheet = workbook.create_sheet('Capture standards')
    sheet['A1'] = 'Capture standards'
    sheet['A1'].font = Font(size=16, bold=True, color=PRIMARY, name='Calibri')
    sheet['A2'] = 'Follow these for every figure so the manual reads as one set.'
    sheet['A2'].font = Font(size=10, italic=True, color='6B6B6B', name='Calibri')

    rows = [
        ('Browser', 'Chrome or Edge, one window, no extra tabs visible. Developer tools closed.'),
        ('Window width', 'At least 1600 px wide. Capture the browser content area only, not the OS chrome.'),
        ('Zoom', 'Browser zoom at 100%. Do not zoom to make text larger; crop instead.'),
        ('Odoo theme', 'The same theme for every image. Light mode unless the figure is specifically about dark mode.'),
        ('Language', 'English (US), the language this manual is written in.'),
        ('User', 'Log in as an administrator unless the figure is about what another role sees.'),
        ('Company', 'One company only, so no company switcher appears in the top bar.'),
        ('File format', 'PNG, lossless. Name the file exactly as the Figure ID column says, e.g. FIG-07-02.png.'),
        ('Cropping', 'Crop to the region named in "What to capture". Keep the Odoo breadcrumb when the navigation matters.'),
        ('Highlighting', 'If a callout arrow is needed, use the manual primary colour #0B5F66, 3 px, no drop shadow.'),
        ('Personal data', 'Use demo data only. No real customer names, addresses, prices or lot numbers.'),
        ('Kiosk', 'Capture the kiosk at 1200 × 850 in manual identification mode, so the employee search is visible.'),
        ('Notifications', 'Dismiss Odoo toasts and activity popups before capturing, unless the toast is the subject.'),
        ('Consistency', 'Capture the whole set in one session where possible, so fonts and spacing match across figures.'),
        ('Retina displays', 'Capture at 2x and downscale to the target width; do not upscale a small capture.'),
        ('Where to save', 'docs/screenshots/ under the project name, then map it in figures/SOURCES.json and run import_figures.py. '
                          'build_manual.py embeds whatever it finds there and falls back to a placeholder box.'),
        ('Reshoots', 'Rows marked "Needs reshoot" already have a usable image taken during an earlier '
                     'build phase. Recapture them on the current build so menus and buttons match.'),
    ]
    head = 4
    for index, header in enumerate(['Item', 'Standard'], start=1):
        cell = sheet.cell(row=head, column=index, value=header)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.border = BORDER
    for offset, (item, standard) in enumerate(rows, start=1):
        target = head + offset
        sheet.cell(row=target, column=1, value=item).font = Font(bold=True, size=10, name='Calibri')
        sheet.cell(row=target, column=2, value=standard).font = BODY_FONT
        for column in (1, 2):
            cell = sheet.cell(row=target, column=column)
            cell.alignment = TOP_WRAP
            cell.border = BORDER
            if offset % 2 == 1:
                cell.fill = TINT_FILL
        sheet.row_dimensions[target].height = 30

    sheet.column_dimensions['A'].width = 22
    sheet.column_dimensions['B'].width = 96


def build_data_sheet(workbook):
    sheet = workbook.create_sheet('Demo data')
    sheet['A1'] = 'Demo data used by the figures'
    sheet['A1'].font = Font(size=16, bold=True, color=PRIMARY, name='Calibri')
    sheet['A2'] = 'Set this up once; most figures then need no further preparation.'
    sheet['A2'].font = Font(size=10, italic=True, color='6B6B6B', name='Calibri')

    rows = [
        ('Community database', 'iso20_test: tk_iso_compliance with demo data and the Community apps Sales, Purchase, Inventory, Manufacturing, Employees (Skills), Maintenance, Surveys, Website, Dashboards, so every Community connection is installed (the Gate builds it: tools/dev/gate.sh)', 'Chapters 1–23, 26–31'),
        ('Enterprise database', 'iso20_ee_test: the same plus web_enterprise, Quality, Helpdesk, Documents, Knowledge, Sign, ESG, Planning and the AI add-on (no demo data: create the records the figure names)', 'Chapters 24–25'),
        ('Users', 'admin / admin (Mitchell Admin, ISO Administrator); demo / demo (Marc Demo, ISO Process Owner); light / light (Monica Light, no ISO role)', 'Role figures; the rest as admin'),
        ('Switches', 'Settings: Environmental Management (ISO 14001) and Occupational Health and Safety (ISO 45001) on (the demo switches both on)', 'EHS figures (Chapters 15–17)'),
        ('Demo company', 'A fabrication company running ISO 9001:2015, certified, preparing the move to 9001:2026; processes, risks, documents, NCRs, an RCA, CAPAs, complaints, suppliers, audits, a management review, EHS records', 'Most figures'),
        ('Server', 'Run with --workers=2 --max-cron-threads=1 so scheduled jobs run and PDFs print; report.url pointing at the server', 'Report and automation figures'),
    ]
    head = 4
    for index, header in enumerate(['Area', 'What to set up', 'Needed for'], start=1):
        cell = sheet.cell(row=head, column=index, value=header)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.border = BORDER
    for offset, row in enumerate(rows, start=1):
        target = head + offset
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(row=target, column=column, value=value)
            cell.font = Font(bold=True, size=10, name='Calibri') if column == 1 else BODY_FONT
            cell.alignment = TOP_WRAP
            cell.border = BORDER
            if offset % 2 == 1:
                cell.fill = TINT_FILL
        sheet.row_dimensions[target].height = 32

    for column, width in zip('ABC', (20, 78, 42)):
        sheet.column_dimensions[column].width = width


def main():
    here = Path(__file__).parent
    figures = json.loads((here / 'figures.json').read_text(encoding='utf-8'))
    figures.sort(key=lambda figure: (figure['chapter'], figure['seq']))

    workbook = Workbook()
    last_row = build_figures_sheet(workbook, figures)
    build_progress_sheet(workbook, figures, last_row)
    build_standards_sheet(workbook)
    build_data_sheet(workbook)

    workbook.properties.title = 'ISO Compliance — Screenshot Checklist'
    workbook.properties.creator = 'TechKhedut Inc.'

    output = here / 'Screenshot_Checklist.xlsx'
    workbook.save(str(output))
    print('Wrote %s (%d figures)' % (output.name, len(figures)))


if __name__ == '__main__':
    main()
