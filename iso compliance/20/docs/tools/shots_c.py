"""Manual 1.4.0 screenshots, group c: chapters 18 to 28 (FIG-18-* to FIG-28-*).

The data changes the figures need are listed in shots_c_NOTES.md; this script only shoots.
Run: cd docs/tools && python3 shots_c.py [FIG-…]
"""
import os; os.environ.setdefault('CDP_PORT', '9383')
import json
import subprocess
import sys

import shots_lib as L
from shots_lib import FORM, LIST, ANY

M = L.M
rpc, rec = L.rpc, L.record


def one(model, domain, order='id desc'):
    ids = rpc(model, 'search', [domain], limit=1, order=order, context={'active_test': False})
    return ids[0] if ids else 0


# js snippets
DIALOG = "await until('.modal .o_form_view, .modal-body'); await w(900)"
REMOVE_FACETS = ("for (const x of [...document.querySelectorAll('.o_searchview_facet .o_facet_remove')]) "
                 "{ x.click(); await w(500); } await w(600)")


def btn(text, then=DIALOG):
    """Click a header button of the form, then wait for the dialog."""
    return (FORM + f"; await click('.o_form_view .o_statusbar_buttons button, .o_form_view .o_form_statusbar button', "
            f"{json.dumps(text)}, 1200); " + then)


def search(text, label):
    """Type `text` in the search box and choose the autocomplete item whose text starts with `label`."""
    return ("{ const si = await until('.o_searchview_input'); si.focus(); si.value = " + json.dumps(text) + ";"
            " si.dispatchEvent(new Event('input', {bubbles: true})); await w(1000);"
            " const it = [...document.querySelectorAll('.o_searchview_autocomplete .o-dropdown-item')].find(e =>"
            " e.textContent.replace(/\\s+/g, ' ').trim().startsWith(" + json.dumps(label) + "));"
            " if (it) { [...it.querySelectorAll('a')].pop().click(); } await w(1200); }")


def fill(name, value, scope='.modal'):
    """Type `value` into field `name` (input or textarea) inside `scope`."""
    return ("{ const e = document.querySelector('" + scope + " [name=\"" + name + "\"] input, " + scope
            + " [name=\"" + name + "\"] textarea'); if (e) { e.focus(); e.value = " + json.dumps(value) + ";"
            " e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true}));"
            " e.blur(); await w(400); } }")


def m2o(name, text, scope='.modal'):
    """Choose the first match for `text` in many2one field `name` inside `scope`."""
    return ("{ const e = document.querySelector('" + scope + " [name=\"" + name + "\"] input'); if (e) { e.focus(); e.value = "
            + json.dumps(text) + "; e.dispatchEvent(new Event('input', {bubbles: true})); await w(1200);"
            " const o = document.querySelector('.o-autocomplete--dropdown-item a, .o-autocomplete--dropdown-item');"
            " if (o) { o.click(); } await w(800); } }")


def click_text(text, ms=1500):
    """Click the innermost visible element whose text is exactly `text`."""
    return ("{ const e = [...document.querySelectorAll('.o_action_manager *')].find(e => e.children.length === 0 &&"
            " e.textContent.trim() === " + json.dumps(text) + " && e.offsetParent); if (e) { (e.closest('a, button') || e).click(); }"
            " await w(" + str(ms) + "); }")


def menu_action(path):
    return L.action(L.menu(path))


# ---- records ---------------------------------------------------------------------------------------------------
AUDITS = menu_action('ISO Compliance ▸ Audits and Reviews ▸ Audits ▸ Audits')
AUD_FAB = rec('tk.iso.audit', 'fabrication and welding', 'title')
AUD_SAL = rec('tk.iso.audit', 'sales and order handling', 'title')
AUD_CERT = rec('tk.iso.audit', 'Surveillance audit ISO 9001', 'title')
REVIEWS = menu_action('ISO Compliance ▸ Audits and Reviews ▸ Management Reviews')
MR1 = rec('tk.iso.management.review', 'first half-year', 'title')
MR2 = rec('tk.iso.management.review', 'second half-year', 'title')
CMP_PAINT = rec('tk.iso.complaint', 'Paint damage on 6 frames')
COMPLAINTS = menu_action('ISO Compliance ▸ Quality ▸ Complaints')
NCS = menu_action('ISO Compliance ▸ Quality ▸ Nonconformities')
DASH = menu_action('ISO Compliance ▸ Dashboard')
DASH_READY = "await until('.o_action_manager .o_action'); await w(3500)"
# The quarter scale draws one column per day, so about a month fits; the year scale draws an empty grid in this build.
# GANTT scrolls the chart so the pill starting with `pill` ends at `x` px from the left.
def gantt(pill, x):
    return ("await until('.o_gantt_renderer'); await w(2000); const s = document.querySelector('.o_gantt_scroll_container');"
            " const p = [...document.querySelectorAll('.o_gantt_pill')].find(e => e.textContent.trim().startsWith("
            + json.dumps(pill) + ")); if (s && p) { s.scrollLeft += p.getBoundingClientRect().right - " + str(x)
            + "; } await w(1500)")


RUNNER = btn('Run Audit', "await until('.o_kanban_view .o_kanban_record'); await w(1200)")
LENA, JONAS = 'lena.berg@nordic-castings.example.com', 'jonas.keller@nordwerk.example.com'  # portal users (notes)
CMP_PORTAL = rec('tk.iso.complaint', 'Weld spatter on 4 frames')
SCAR = one('tk.iso.scar', [('partner_id.name', '=', 'Nordic Castings AB')], order='id')
PAGE = "await until('main, #wrap'); await w(1200)"
SHARE_LINK = '/iso/evidence/Xb4-UC5m2FTAI5BTNuI2T454s-W7yviDPf-x4OPqepY'
DOC_NEW = one('tk.iso.document', [('title', '=', 'Painting of frames')])  # made for FIG-24-05/06/07 (notes)
def UNFOLD(label):
    """Open a folder of the Documents tree (its arrow), when it is closed."""
    return ("{ const l = [...document.querySelectorAll('.o_search_panel_label')].find(e => e.dataset.tooltip === " + json.dumps(label)
            + "); const b = l && l.querySelector('.o_toggle_fold'); if (b && b.querySelector('[data-icon=arrow_right]')) { b.click(); } await w(1500); } ")


TRAIL = menu_action('ISO Compliance ▸ Reporting ▸ Audit Trail')

SHOTS = {
    # ---- 18 Audits ----
    'FIG-18-01': ('admin', L.action(menu_action('ISO Compliance ▸ Configuration ▸ Audit Checklists'),
                                     rec('tk.iso.audit.checklist', 'ISO 9001:2015 system audit')), FORM),
    'FIG-18-02': ('admin', L.action(menu_action('ISO Compliance ▸ Audits and Reviews ▸ Audit Programmes'),
                                     rec('tk.iso.audit.programme', 'Internal audit programme 2026')), FORM),
    'FIG-18-03': ('admin', AUDITS, LIST + '; ' + REMOVE_FACETS),
    'FIG-18-04': ('admin', L.action(AUDITS, AUD_SAL), FORM + "; await tab('Team')"),
    'FIG-18-07': ('admin', L.action(AUDITS, AUD_FAB), FORM + "; await tab('Findings'); await scrollTo('.o_notebook')"),
    'FIG-18-05': ('admin', L.action(AUDITS, AUD_SAL), RUNNER,
                  '1440x1000'),
    # shot after Report: the line form of a closed-for-scoring audit (see the notes)
    'FIG-18-06': ('admin', f"{L.action(AUDITS, AUD_SAL)}/tk.iso.audit.line/{one('tk.iso.audit.line', [('audit_id', '=', AUD_SAL), ('score', '=', 'nc')])}",
                  FORM, '1600x900'),
    'FIG-18-08': ('admin', L.action(menu_action('ISO Compliance ▸ Audits and Reviews ▸ Audit Findings'),
                                     one('tk.iso.audit.finding', [('audit_id', '=', AUD_SAL), ('grade', '=', 'minor')])), FORM),
    'FIG-18-09': ('admin', L.action(AUDITS, AUD_SAL), btn('Sign and Close') + '; '
                  + fill('reason', 'Audit report agreed at the closing meeting') + '; ' + fill('login', 'admin') + '; '
                  + fill('password', 'admin')),
    # ---- 19 Dashboard, KPIs, reporting ----
    'FIG-19-01': ('admin', DASH, DASH_READY),
    'FIG-19-02': ('admin', DASH, DASH_READY + "; const t = [...document.querySelectorAll('.o_action *')].find(e =>"
                  " e.children.length === 0 && e.textContent.trim() === 'Readiness by chapter');"
                  " if (t) { t.closest('section, .card, div').scrollIntoView({block: 'start'}); window.scrollBy(0, -24); } await w(1500)",
                  '1440x1400'),
    'FIG-19-09': ('admin', DASH, DASH_READY + "; " + click_text('Problem Control') + "; " + click_text('Quarter')
                  + "; await w(3000)", '1440x1500'),
    'FIG-19-04': ('admin', L.action(menu_action('ISO Compliance ▸ Audits and Reviews ▸ KPIs'),
                                     one('tk.iso.kpi', [('code', '=', 'CMP_ON_TIME'), ('company_id', '=', 1)])), FORM),
    'FIG-19-05': ('admin', L.action(menu_action('ISO Compliance ▸ Audits and Reviews ▸ KPI Snapshots'),
                                     one('tk.iso.kpi.snapshot', [('kind', '=', 'scheduled'), ('company_id', '=', 1)])),
                  FORM),
    'FIG-19-06': ('admin', menu_action('ISO Compliance ▸ Reporting ▸ CAPA Ageing'),
                  ANY + "; document.querySelector('.o_searchview_dropdown_toggler').click(); await w(900)"),
    'FIG-19-07': ('admin', menu_action('ISO Compliance ▸ Reporting ▸ Cost of Quality'), ANY),
    'FIG-19-08': ('admin', menu_action('ISO Compliance ▸ Reporting ▸ Exports'), LIST),
    # ---- 20 Management review ----
    'FIG-20-01': ('admin', REVIEWS, LIST),
    'FIG-20-02': ('admin', L.action(REVIEWS, MR2), FORM + "; await tab('Inputs (9.3.2)')", '1440x1300'),
    'FIG-20-03': ('admin', L.action(REVIEWS, MR2), FORM + "; await tab('KPIs'); await scrollTo('.o_notebook')"),
    'FIG-20-04': ('admin', L.action(REVIEWS, MR1), FORM + "; await tab('Decisions (9.3.3)'); document.querySelector('.o_notebook .o_optional_columns_dropdown_toggle').click();"
                  " await w(600); await click('.o-dropdown--menu .o-dropdown-item', 'Task', 600);"
                  " document.querySelector('.o_notebook .o_optional_columns_dropdown_toggle').click(); await w(400);"
                  " await scrollTo('.o_notebook')", '1920x1000'),
    'FIG-20-05': ('admin', L.action(REVIEWS, MR2), btn('Sign Minutes') + '; '
                  + fill('reason', 'Minutes agreed by the management team') + '; ' + fill('login', 'admin') + '; '
                  + fill('password', 'admin')),
    # ---- 21 Evidence for auditors, portal ----
    'FIG-21-01': ('admin', menu_action('ISO Compliance ▸ Reporting ▸ Evidence for Auditors ▸ Evidence Pack'),
                  DIALOG + '; ' + m2o('company_standard_id', 'ISO 9001:2015')),
    'FIG-21-02': ('admin', L.action(menu_action('ISO Compliance ▸ Reporting ▸ Exports'),
                                     one('tk.iso.job', [('state', '=', 'done')], order='id')), FORM),
    'FIG-21-03': ('admin', L.action(menu_action('ISO Compliance ▸ Configuration ▸ Standards We Run'), 1),
                  btn('Share with Auditor') + '; ' + m2o('partner_id', 'Example Certification Body')
                  + "; await click('.modal-footer button', 'Share', 2500); await until('.modal [name=url]'); await w(800);"
                  " const u = document.querySelector('.modal [name=url] input, .modal [name=url] span, .modal [name=url]');"
                  " return 'LINK ' + (u.value || u.textContent)"),
    # the link of the share made in FIG-21-03 (shown once; kept in the notes), opened without a login
    'FIG-21-05': ('-', SHARE_LINK, PAGE, '1440x1400'),
    'FIG-21-04': ('admin', L.action(menu_action('ISO Compliance ▸ Reporting ▸ Evidence Shares'),
                                     one('tk.iso.evidence.share', [('name', '=', 'Example Certification Body')])), FORM),
    'FIG-21-06': (LENA, '/my', PAGE),
    'FIG-21-07': (JONAS, f'/my/iso/complaints/{CMP_PORTAL}', PAGE, '1440x1300'),
    'FIG-21-08': (LENA, f'/my/iso/scars/{SCAR}', PAGE, '1440x1400'),
    'FIG-21-09': (LENA, f'/my/iso/scars/{SCAR}', PAGE, '390x844'),
    # ---- 22 Signatures and trail ----
    'FIG-22-01': ('admin', L.action(menu_action('ISO Compliance ▸ Resources ▸ Versions in Progress'),
                                     one('tk.iso.document.version', [('document_id.title', 'ilike', 'Purchasing and supplier'),
                                                                     ('revision', '=', 2)])),
                  btn('Approve'), '1440x1100'),
    'FIG-22-02': ('admin', L.action(COMPLAINTS, CMP_PAINT), btn('Reopen') + '; '
                  + fill('reason', 'The customer found two more damaged frames in the same delivery') + '; '
                  + fill('login', 'admin') + '; ' + fill('password', 'admin123')
                  + "; await click('.modal-footer button', 'Sign', 2000); await until('.modal .alert, .modal .text-danger'); await w(800)"),
    'FIG-22-03': ('admin', menu_action('ISO Compliance ▸ Configuration ▸ Signature Attempts'), LIST),
    'FIG-22-04': ('admin', menu_action('ISO Compliance ▸ Reporting ▸ Signatures'), LIST),
    'FIG-22-05': ('admin', L.action(menu_action('ISO Compliance ▸ Reporting ▸ Signatures'),
                                     one('tk.iso.signature', [('res_model', '=', 'tk.iso.complaint'), ('res_id', '=', CMP_PAINT)])),
                  FORM, '1440x1100'),
    'FIG-22-06': ('admin', L.action(COMPLAINTS, CMP_PAINT), FORM),
    'FIG-22-07': ('admin', L.action(COMPLAINTS, CMP_PAINT),
                  btn('Reopen') + '; ' + fill('reason', 'The customer found two more damaged frames in the same delivery')),
    'FIG-22-08': ('admin', TRAIL, LIST + '; ' + search('tk.iso.complaint', 'Search Model') + '; '
                  + search(str(CMP_PAINT), 'Search Record ID')),
    'FIG-22-09': ('admin', L.action(TRAIL, one('tk.iso.audit.log', [('res_model', '=', 'tk.iso.complaint'),
                                                                   ('res_id', '=', CMP_PAINT), ('event', '=', 'transition')])),
                  FORM),
    'FIG-22-11': ('admin', menu_action('ISO Compliance ▸ Configuration ▸ Anchors'), LIST),
    'FIG-22-10': ('admin', menu_action('ISO Compliance ▸ Configuration ▸ Seals'), LIST),
    # ---- 23 Community connections ----
    'FIG-23-02': ('admin', L.action(NCS) + '/new', FORM + '; ' + m2o('product_id', 'Drawer Black', '.o_form_view')),
    'FIG-23-03': ('admin', L.action(menu_action('Purchase ▸ Orders ▸ Requests for Quotation'),
                                     one('purchase.order', [('partner_id.name', '=', 'Baltic Steel Trading')])), FORM),
    'FIG-23-04': ('admin', L.action(menu_action('Sales ▸ Orders ▸ Orders'), 24), FORM),
    'FIG-23-05': ('admin', L.action(NCS, one('tk.iso.nonconformity', [('lot_id.name', '=', '0000000010001')])), FORM),
    'FIG-23-06': ('admin', L.action(NCS, one('tk.iso.nonconformity', [('lot_id.name', '=', '0000000010001')])),
                  FORM + "; await tab('Dispositions'); await scrollTo('.o_notebook')", '1920x1000'),
    'FIG-23-07': ('admin', L.action(menu_action('Manufacturing ▸ Operations ▸ Manufacturing Orders'), 1), FORM),
    'FIG-23-08': ('admin', menu_action('ISO Compliance ▸ Configuration ▸ Competence Catalogue'),
                  LIST + "; for (const r of document.querySelectorAll('.o_data_row')) { if (/MAG welding|Forklift/.test(r.textContent))"
                  " { r.querySelector('.o_list_record_selector input').click(); await w(400); } } await w(800)"),
    'FIG-23-09': ('admin', L.action(menu_action('Employees ▸ Employees'),
                                     one('hr.employee', [('user_id.login', '=', 'demo')])), FORM),
    'FIG-23-10': ('admin', L.action(menu_action('ISO Compliance ▸ Resources ▸ Measuring Equipment'), 1), FORM),
    'FIG-23-11': ('admin', L.action(menu_action('Maintenance ▸ Maintenance ▸ Maintenance Requests'),
                                     one('maintenance.request', [('name', 'ilike', 'Calibration: CAL-001')])), FORM),
    'FIG-23-13': ('-', '/complaint', PAGE, '1440x1500'),
    'FIG-23-14': ('-', '/complaint', PAGE + "; const v = {name: 'Anna Novak', email: 'anna.novak@example.com',"
                  " company_name: 'Novak Fabrications', phone: '+386 1 555 0123', order_ref: 'S00021',"
                  " subject: 'Two brackets with cracked welds', description: 'Two of the ten wall brackets delivered"
                  " last week have a crack along the weld seam. Photos are on their way.'};"
                  " for (const [k, x] of Object.entries(v)) { const e = document.querySelector(`[name=${k}]`); if (e) e.value = x; }"
                  " const f = document.querySelector('form [name=subject]').form; setTimeout(() => f.requestSubmit(), 50)"),
    'FIG-23-15': ('admin', L.action(L.menu('Dashboards')), ANY + "; await w(2500); " + click_text('ISO Quality', 6000),
                  '1440x1520'),
    'FIG-23-12': ('admin', L.action(COMPLAINTS, CMP_PAINT), FORM, '1440x760'),
    # ---- 24 Enterprise connections ----
    'FIG-24-02': ('admin', L.action(menu_action('Quality ▸ Quality Control ▸ Quality Checks'),
                                     one('quality.check', [('quality_state', '=', 'fail'), ('point_id.title', '=', 'Seat height of office chairs')])),
                  FORM),
    'FIG-24-03': ('admin', L.action(menu_action('Quality ▸ Quality Control ▸ Control Points'),
                                     one('quality.point', [('title', '=', 'Seat height of office chairs')])), FORM),
    'FIG-24-04': ('admin', L.action(L.ref('helpdesk.helpdesk_ticket_action_main_tree'),
                                     one('helpdesk.ticket', [('name', '=', 'Table legs are unbalanced')])), FORM),
    'FIG-24-05': ('admin', L.action(L.menu('Documents')), ANY + "; await w(2000); " + click_text('ISO Documents', 2500)
                  + "; " + click_text('Work Instruction', 3000) + "; " + UNFOLD('Company') + UNFOLD('ISO Documents'), '1440x800'),
    'FIG-24-06': ('admin', f"/knowledge/article/{rpc('tk.iso.document', 'read', [[DOC_NEW]], fields=['knowledge_article_id'])[0]['knowledge_article_id'][0]}",
                  "await until('.o_knowledge_editor, .o_knowledge_body, .o_action'); await w(3500)"),
    'FIG-24-07': ('admin', L.action(menu_action('ISO Compliance ▸ Resources ▸ Versions in Progress'),
                                     one('tk.iso.document.version', [('document_id', '=', DOC_NEW), ('revision', '=', 3)])),
                  FORM),
    'FIG-24-08': ('admin', L.action(AUDITS, AUD_CERT), FORM),
    'FIG-24-09': ('admin', menu_action('ISO Compliance ▸ Audits and Reviews ▸ Audit Schedule'),
                  gantt('AUD/2026/002', 1880), '1920x420'),
    'FIG-24-10': ('admin', menu_action('ISO Compliance ▸ Resources ▸ Calibration Schedule'),
                  gantt('[MIC-001]', 1880), '1920x360'),
    # ---- 25 Printed reports ----
    'FIG-25-03': ('admin', NCS, LIST + "; const rows = [...document.querySelectorAll('.o_data_row')].slice(0, 2);"
                  " for (const r of rows) { r.querySelector('.o_list_record_selector input').click(); await w(400); }"
                  " await w(600); await click('.o_control_panel button', 'Print', 1000)"),
    # ---- 26, 28 ----
    'FIG-26-01': ('admin', DASH,
                  "await until('.o_main_navbar'); await w(1500); await click('.o_main_navbar .o_menu_sections button, "
                  ".o_main_navbar .o_menu_sections .dropdown-toggle', 'Quality', 1200)"),
    'FIG-28-01': ('admin', '/odoo/action-base.ir_cron_act?debug=1', LIST + '; ' + search('ISO:', 'Search Scheduled Action'), '1440x1180'),
}

PDFS = {
    'FIG-18-10': (f'{M}.report_tk_iso_audit_plan', [AUD_FAB], 'admin', 0, (0, 0.6)),
    'FIG-18-11': (f'{M}.report_tk_iso_audit_report', [AUD_FAB], 'admin', 0, (0, 0.71)),
    'FIG-22-12': (f'{M}.report_tk_iso_trail_extract',
                  rpc('tk.iso.audit.log', 'search', [[('res_model', '=', 'tk.iso.complaint'), ('res_id', '=', CMP_PAINT)]]),
                  'admin', 0),
    'FIG-25-01': (f'{M}.report_tk_iso_nonconformity', [rec('tk.iso.nonconformity', 'Cracked fillet welds')], 'admin', 0,
                  (0, 0.5)),
}

BLOCKS = {'FIG-23-01': 'Connections with Odoo Apps', 'FIG-24-01': 'Odoo Enterprise'}

# figures cut to the part that matters: {fig: bottom in px} (or a (left, top, right, bottom) box)
CROP = {'FIG-18-02': 720, 'FIG-18-03': 330, 'FIG-19-05': 720, 'FIG-19-07': 480, 'FIG-20-01': 245, 'FIG-22-05': 410,
        'FIG-22-09': 430, 'FIG-22-08': 530, 'FIG-20-04': 800, 'FIG-18-06': 720, 'FIG-18-08': 480, 'FIG-22-03': 570, 'FIG-22-11': 330, 'FIG-21-06': 800, 'FIG-21-07': 940, 'FIG-21-08': 960, 'FIG-23-08': 360,
        'FIG-23-09': 700, 'FIG-25-03': 620, 'FIG-19-08': 240, 'FIG-21-02': 470,
        'FIG-19-03': 440, 'FIG-21-05': 1030, 'FIG-19-09': 1380, 'FIG-21-04': 500, 'FIG-23-03': 850, 'FIG-23-13': 1230, 'FIG-23-14': 640, 'FIG-23-15': 1430, 'FIG-24-02': 640, 'FIG-24-03': 790, 'FIG-24-04': 760}


# Shots that reload the page (switching the company is a cookie plus a reload), so the toolkit's short wait is too
# short: {fig: (login, url, js_body, size, wait_s)}. FIG-19-03 shows My Company (Chicago), which has no ISO records.
# The dashboard reads the user's default company, not the company chosen in the switcher (see the notes), so FIG-19-03
# sets Mitchell Admin's default company to My Company (Chicago) for the shot only and puts it back at once.
SLOW = {'FIG-19-03': ('admin', DASH, '', '1440x1000', '6')}


def slow_shot(fig, login, url, body, size, wait):
    result = subprocess.run([sys.executable, str(L.HERE / 'shoot.py'), L.BASE, L.DB, login, login, str(L.OUT / f'{fig}.png'),
                             url, L.js(body), wait], capture_output=True, text=True,
                            env={**os.environ, 'SIZE': size, 'SCHEME': 'light'})
    lines = (result.stdout + result.stderr).strip().splitlines()
    print(fig, '|', ' '.join(line for line in lines if line.startswith(('console:', 'Traceback', 'Error')))[:240], flush=True)


# Pages drawn here rather than by the toolkit: light grey footers fail its ink check, and a report whose capture spans
# two pages is shown as the parts stacked with a gap. {fig: (report, record id, [(page, top, bottom), ...])}
RAW_PDFS = {'FIG-25-02': (f'{M}.report_tk_iso_capa', rec('tk.iso.capa', 'Rework and scrap the 12 frames', 'title'),
                          [(-1, 0.63, 0.97)]),
            'FIG-20-06': (f'{M}.report_tk_iso_management_review', MR1, [(0, 0, 0.93), (1, 0.03, 0.31)])}


def raw_pdf(fig, report, rid, parts, dpi=130):
    import io
    import pymupdf
    from PIL import Image
    content = L.session('admin').get(f'{L.BASE}/report/pdf/{report}/{rid}', timeout=180).content
    document = pymupdf.open(stream=content, filetype='pdf')
    images = []
    for page, top, bottom in parts:
        sheet = document[page]
        rect = pymupdf.Rect(0, sheet.rect.height * top, sheet.rect.width, sheet.rect.height * bottom)
        assert sheet.get_text('words', clip=rect), f'{fig}: no text in page {page} {top}-{bottom}'
        images.append(Image.open(io.BytesIO(sheet.get_pixmap(dpi=dpi, clip=rect).tobytes('png'))))
    gap = 24 if len(images) > 1 else 0
    out = Image.new('RGB', (max(i.width for i in images), sum(i.height for i in images) + gap * (len(images) - 1)),
                    (225, 228, 232))
    y = 0
    for image in images:
        out.paste(image, (0, y))
        y += image.height + gap
    out.save(L.OUT / f'{fig}.png')
    print(fig, '| pdf', report, 'pages', [p for p, _, _ in parts], flush=True)


def crop(figs):
    from PIL import Image
    for fig, box in figs.items():
        path = L.OUT / f'{fig}.png'
        if not path.exists():
            continue
        image = Image.open(path)
        box = box if isinstance(box, tuple) else (0, 0, image.width, box)
        if image.size != (box[2] - box[0], box[3] - box[1]):
            image.crop(box).save(path)
            print(fig, '| cropped to', box, flush=True)


# Figures of a state the demo data has left (the audit, review or complaint moved on): a run without arguments
# skips them, naming one on the command line re-takes it anyway.
FROZEN = {'FIG-18-03', 'FIG-18-04', 'FIG-18-05', 'FIG-18-06', 'FIG-18-08', 'FIG-18-09', 'FIG-19-01', 'FIG-19-02',
          'FIG-20-01', 'FIG-20-02', 'FIG-20-03', 'FIG-20-05', 'FIG-24-08', 'FIG-21-03', 'FIG-22-02', 'FIG-22-03', 'FIG-23-14', 'FIG-23-03', 'FIG-24-07'}

if __name__ == '__main__':
    if not sys.argv[1:]:
        sys.argv += [f for f in [*SHOTS, *PDFS, *BLOCKS, *RAW_PDFS, *SLOW] if f not in FROZEN]
    L.run(SHOTS, PDFS, BLOCKS)
    for fig, spec in SLOW.items():
        if fig in sys.argv[1:]:
            chicago = one('res.company', [('name', '=', 'My Company (Chicago)')])
            home = rpc('res.users', 'read', [[2]], fields=['company_id'])[0]['company_id'][0]
            rpc('res.users', 'write', [[2], {'company_id': chicago}])
            try:
                slow_shot(fig, *spec)
            finally:
                rpc('res.users', 'write', [[2], {'company_id': home}])
    for fig, spec in RAW_PDFS.items():
        if fig in sys.argv[1:]:
            raw_pdf(fig, *spec)
    crop({f: b for f, b in CROP.items() if not sys.argv[1:] or f in sys.argv[1:]})
