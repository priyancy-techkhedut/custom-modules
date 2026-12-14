"""Manual 1.4.0 screenshots, group a: chapters 1 to 9 (FIG-01-* to FIG-09-*).

    python3 shots_a.py [FIG-…]        take all (or the named) figures
    python3 shots_a.py setup_<name>   run one data step (each one is listed in shots_a_NOTES.md)

Figures that need a data state (the order used on 2026-11-25; the steps are already done in claude_iso20_manual):
    setup_users → FIG-02-01
    setup_quickstart_raise → FIG-03-01 → setup_quickstart_correction → FIG-03-02 → setup_quickstart_close → FIG-03-03
    setup_verify_trail → FIG-04-03;  setup_settings_lockout → FIG-04-07
    FIG-04-06 → setup_settings_cancel_pending   (every FIG-04-06 run leaves a change Waiting for Signature)
    setup_iso14001 → FIG-05-10 → setup_iso14001_remove
    FIG-06-05 → setup_policy_communicate → FIG-06-06   (FIG-06-05 needs the policy in Draft: cannot be retaken)
    setup_risk_task → FIG-07-07;  FIG-07-08 → setup_risk2_restore   (FIG-07-08 saves Treatment = Accept)
    setup_version_review → FIG-08-08 → setup_version_back
    setup_import → FIG-08-16 → setup_import_remove
    setup_retention → FIG-08-17 → setup_disposal → FIG-08-18 → setup_disposal_cancel → setup_retention_restore
        (FIG-08-18 cannot be retaken: one disposal request per test; a new one needs setup_disposal again)
    setup_qualification_evidence → FIG-09-05
"""
import os; os.environ.setdefault('CDP_PORT', '9381')
import datetime
import json
import subprocess
import sys

import shots_lib as L
from shots_lib import FORM, LIST, ANY

A = lambda path, view=None: L.action(L.menu(path), view=view)
R = lambda path, rec_id: L.action(L.menu(path), rec_id)  # demo ids of claude_iso20_manual (display names are not searchable)
TAB = lambda name: FORM + f"; await tab({json.dumps(name)}); await w(600)"
GROUPS = "await until('.o_group_header'); await w(400)"
OPEN = lambda *names: GROUPS + "; for (const n of %s) { const g = [...document.querySelectorAll('.o_group_header')]" \
    ".find(e => e.textContent.includes(n)); if (g) { g.click(); await w(900); } }" % json.dumps(names)
PANEL = "; document.querySelector('.o_searchview_dropdown_toggler').click(); await w(900)"
# a header button that opens a dialog (the Sign window, a wizard)
DIALOG = lambda button: FORM + f"; await click('.o_statusbar_buttons button', {json.dumps(button)}, 300);" \
    " await until('.modal .o_form_view'); await w(1200)"
SET = "const set = (name, v) => { const e = document.querySelector(`.modal [name=\"${name}\"] input, .modal [name=\"${name}\"] textarea`);" \
      " if (e) { e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); } }; "
REASON = lambda text: "; " + SET + f"set('reason', {json.dumps(text)}); await w(500)"

NC_QS = lambda: L.rpc('tk.iso.nonconformity', 'search', [[('title', '=', 'Burrs on bracket mounting holes'),
                                                          ('state', '!=', 'cancelled'), ('process_id', '!=', 4)]], limit=1)[0]
CAPA_QS = lambda: L.rpc('tk.iso.capa', 'search', [[('nc_id', '=', NC_QS())]], limit=1)[0]
SETTINGS = L.action(f'{L.M}.action_tk_iso_config_settings')

SHOTS = {
    'FIG-01-01': ('admin', A('ISO Compliance ▸ Dashboard'), ANY + "; await w(2500)"),
    'FIG-02-01': ('reader', A('ISO Compliance ▸ Quality ▸ Nonconformities'), LIST + "; [...document.querySelectorAll("
                  "'.o_menu_sections .dropdown-toggle, .o_menu_sections button')].find(e => e.textContent.trim() === "
                  "'Quality').click(); await w(1200)"),
    'FIG-02-02': ('admin', L.action('base.action_res_users', 5), TAB('Access Rights'), '1440x1300'),
    'FIG-03-01': ('admin', lambda: R('Quality ▸ Nonconformities', NC_QS()), FORM),
    'FIG-03-02': ('admin', lambda: R('Quality ▸ Corrective Actions', CAPA_QS()), DIALOG('Effective')
                  + REASON('Brackets deburred and checked with a go gauge.')),
    'FIG-03-03': ('admin', lambda: R('Quality ▸ Nonconformities', NC_QS()), FORM, '1440x1200'),
    'FIG-04-01': ('admin', L.action('base.open_module_tree'), "await until('.o_searchview_input'); "
                  "const i = document.querySelector('.o_searchview_input'); i.value = 'ISO Compliance';"
                  " i.dispatchEvent(new Event('input', {bubbles: true})); await w(600);"
                  " i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); await w(2500)"),
    'FIG-04-06': ('admin', SETTINGS, "await until('.app_settings_block h2'); await w(1500);"
                  " const m = document.querySelector('[name=\"tk_iso_audit_profile\"] input[data-value=\"minimal\"]')"
                  " || [...document.querySelectorAll('[name=\"tk_iso_audit_profile\"] label')].find(l =>"
                  " l.textContent.trim().startsWith('Minimal')); if (m) { m.click(); await w(800); }"
                  " await click('.o_control_panel button, .o_form_buttons_edit button', 'Save', 300);"
                  " await until('.modal .o_form_view'); await w(1500)" + REASON('Field history is reduced while the archive is moved.')),
    'FIG-04-07': ('admin', lambda: R('Configuration ▸ Signed Settings Changes', L.rpc(
                  'tk.iso.settings.change', 'search', [[('state', '=', 'applied')]], limit=1)[0]), FORM),
    'FIG-05-01': ('admin', R('Configuration ▸ Standards Library', 1), FORM),
    'FIG-05-02': ('admin', R('Configuration ▸ Editions', 2), FORM),
    'FIG-05-03': ('admin', R('Configuration ▸ Clauses', 93), TAB('Guidance')),
    'FIG-05-04': ('admin', A('Configuration ▸ Crosswalk'), OPEN('ISO 9001:2026')),
    'FIG-05-05': ('admin', R('Configuration ▸ Standards We Run', 1), FORM),
    'FIG-05-07': ('admin', R('Configuration ▸ Standards We Run', 1), TAB('Clauses') + "; for (const t of ['Owner', 'Owner', 'Applicable']) {"
                  " const th = [...document.querySelectorAll('.o_notebook th')].find(e => (e.dataset.name || '') === "
                  "(t === 'Owner' ? 'owner_id' : 'applicable')); if (th) { th.click(); await w(1200); } }"
                  " await scrollTo('.o_notebook')", '1800x760'),
    'FIG-05-08': ('admin', A('Audits and Reviews ▸ Readiness'), ANY + "; await w(1500)"),
    'FIG-05-09': ('admin', R('Planning ▸ Context Issues', 2), TAB('Clauses') + "; await click('button', 'Link Clauses');"
                  " await w(1200); const sel = document.querySelector('.o_tk_iso_clause_picker select');"
                  " const opt = sel && [...sel.options].find(o => o.textContent.includes('2026'));"
                  " if (opt) { sel.value = opt.value; sel.dispatchEvent(new Event('change', {bubbles: true})); }"
                  " await w(1200)", '1440x1100'),
    'FIG-05-10': ('admin', lambda: R('Configuration ▸ Standards We Run', L.rpc('tk.iso.company.standard', 'search',
                  [[('standard_id', '=', 2)]], limit=1)[0]), DIALOG('Start Transition')),
    'FIG-05-11': ('admin', R('Audits and Reviews ▸ Transitions', 1), FORM),
    'FIG-06-01': ('admin', A('Planning ▸ Context Issues'), LIST),
    'FIG-06-02': ('admin', R('Planning ▸ Context Issues', 2), TAB('Risks and Opportunities')),
    'FIG-06-03': ('admin', R('Planning ▸ Interested Parties', 1), FORM),
    'FIG-06-04': ('admin', R('Planning ▸ Processes', 3), FORM, '1440x1450'),
    'FIG-06-05': ('admin', R('Planning ▸ Policies', 1), DIALOG('Approve') + REASON('Approved at the management meeting.')),
    'FIG-06-06': ('admin', R('Planning ▸ Policies', 1), TAB('Communication')),
    'FIG-07-01': ('admin', R('Configuration ▸ Risk Matrix', 2), FORM),
    'FIG-07-02': ('admin', R('Configuration ▸ Risk Matrix', 2), TAB('Score Bands')),
    'FIG-07-04': ('admin', A('Planning ▸ Risks'), ANY + "; await w(1500)"),
    'FIG-07-05': ('admin', A('Planning ▸ Risks', 'list'), LIST),
    'FIG-07-06': ('admin', R('Planning ▸ Risks', 3), TAB('Assessment') + "; await scrollTo('.o_notebook')", '1440x1300'),
    'FIG-07-07': ('admin', R('Planning ▸ Risks', 1), TAB('Treatment') + "; await scrollTo('.o_notebook')", '1440x1100'),
    'FIG-07-08': ('admin', R('Planning ▸ Risks', 2), TAB('Treatment') + "; const acc = [...document.querySelectorAll("
                  "'[name=\"treatment\"] label')].find(l => l.textContent.trim() === 'Accept'); if (acc) { acc.click(); await w(600); }"
                  " await click('.o_statusbar_buttons button', 'Monitor', 300); await until('.modal .o_form_view'); await w(1500)"
                  + REASON('Defects are caught at final inspection; the remaining risk is accepted.')),
    'FIG-07-09': ('admin', A('Planning ▸ Opportunities'), LIST),
    'FIG-07-10': ('admin', R('Planning ▸ Opportunities', 1), FORM),
    'FIG-07-11': ('admin', A('Planning ▸ Objectives'), LIST),
    'FIG-07-12': ('admin', R('Planning ▸ Objectives', 1), FORM),
    'FIG-07-13': ('admin', A('Planning ▸ Changes', 'kanban'), "await until('.o_kanban_record'); await w(600)"),
    'FIG-07-14': ('admin', R('Planning ▸ Changes', 1), FORM),
    'FIG-08-01': ('admin', A('Configuration ▸ Document Types'), LIST),
    'FIG-08-02': ('admin', R('Configuration ▸ Approval Routes', 2), FORM),
    'FIG-08-03': ('admin', A('Configuration ▸ Approval Delegations'), LIST),
    'FIG-08-04': ('admin', A('Resources ▸ Documents ▸ Documents'), LIST + PANEL),
    'FIG-08-05': ('admin', R('Resources ▸ Documents ▸ Documents', 3), FORM),
    'FIG-08-06': ('admin', R('Resources ▸ Versions in Progress', 8), TAB('Content'), '1440x1200'),
    'FIG-08-07': ('admin', A('Resources ▸ Versions in Progress'), LIST + PANEL + "; await click('.o-dropdown-item,"
                  " .o_menu_item', 'Status'); document.querySelector('.o_searchview_dropdown_toggler').click(); await w(600);"
                  + OPEN('Draft', 'In Approval') + PANEL),
    'FIG-08-08': ('admin', R('Resources ▸ Versions in Progress', 8), DIALOG('Review OK') + REASON('Checked against the new line layout.')),
    'FIG-08-09': ('admin', R('Resources ▸ Versions in Progress', 4), TAB('Approvals'), '1440x1150'),
    'FIG-08-10': ('demo', A('Resources ▸ My Reading'), LIST),
    'FIG-08-11': ('admin', R('Resources ▸ Documents ▸ Documents', 3), FORM + "; await click('.o_statusbar_buttons button',"
                  " 'Open Effective Version', 1500); await until('.o_form_view .o_form_sheet');" + DIALOG('Compare')[len(FORM):],
                  '1440x1100'),
    'FIG-08-12': ('admin', R('Resources ▸ Documents ▸ Documents', 3), TAB('Controlled Copies') + "; await scrollTo('.o_notebook')"),
    'FIG-08-13': ('admin', R('Resources ▸ Documents ▸ Documents', 6), FORM),
    'FIG-08-16': ('admin', lambda: L.action(L.menu('Configuration ▸ Import Documents'), L.rpc(
                  'tk.iso.document.import.wizard', 'search', [[('created_count', '>', 0)]], order='id desc', limit=1)[0]),
                  "await until('.o_form_view [name=\"result\"]'); await w(800)"),
    'FIG-08-17': ('admin', R('Configuration ▸ Retention Rules', 1), FORM),
    'FIG-08-18': ('admin', lambda: R('Resources ▸ Disposal Requests', L.rpc('tk.iso.disposal.request', 'search', [[]],
                  limit=1)[0]), FORM, '1440x1100'),
    'FIG-09-01': ('admin', A('Configuration ▸ Competence Catalogue'), LIST),
    'FIG-09-02': ('admin', R('Resources ▸ Roles', 1), FORM),
    'FIG-09-04': ('admin', A('Resources ▸ Qualifications'), LIST),
    'FIG-09-05': ('admin', R('Resources ▸ Qualifications', 2), FORM),
    'FIG-09-06': ('admin', A('Resources ▸ Competence ▸ Competence Matrix'), OPEN('Final inspector', 'Welder')),
    'FIG-09-07': ('admin', A('Resources ▸ Competence ▸ Competence Matrix', 'pivot'), "await until('.o_pivot'); await w(1000);"
                  # the menu groups rows by role (columns are statuses): regroup the rows by person
                  " const total = [...document.querySelectorAll('.o_pivot tbody th')].find(e => e.textContent.trim() === 'Total');"
                  " if (total) { total.click(); await w(800); total.click(); await w(800);"
                  " await click('.o-dropdown-item, .dropdown-item', 'Person'); await w(1500); }"),
    'FIG-09-08': ('admin', A('Resources ▸ Training Sessions'), LIST),
    'FIG-09-09': ('admin', R('Resources ▸ Training Sessions', 2), FORM),
    'FIG-09-10': ('admin', R('Resources ▸ Training Sessions', 1), TAB('Effectiveness')),
    'FIG-09-11': ('admin', A('Resources ▸ Auditor Qualifications'), LIST),
    'FIG-09-12': ('admin', A('Resources ▸ Communication Plan'), LIST),
}
M = L.M
PDFS = {
    'FIG-05-12': (f'{M}.report_tk_iso_transition', [1], 'admin', 0, (0, 0.62)),
    'FIG-07-03': (f'{M}.report_tk_iso_risk_register', [2], 'admin', 0),
    'FIG-08-14': (f'{M}.report_tk_iso_document_print', [2], 'admin', 0),
    'FIG-08-15': (f'{M}.report_tk_iso_document_history', [1], 'admin', 0, (0, 0.35)),
    'FIG-09-03': (f'{M}.report_tk_iso_competence_matrix', [1, 2], 'admin', 0),
}
# PDF figures made of slices of several pages, stacked: {fig: (report, ids, [(page, (top, bottom)), ...])}
PDF_STACKS = {
    # page 1 down to the clause table, then the rows around the excluded 8.3.1 from page 2
    'FIG-05-06': (f'{M}.report_tk_iso_readiness', [1], [(0, (0, 0.62)), (1, (0.545, 0.625))]),
}


def pdf_stacks(stacks):
    from PIL import Image
    for fig, (report, ids, parts) in stacks.items():
        names = [f'_{fig}_{n}' for n in range(len(parts))]
        try:
            for name, (page, clip) in zip(names, parts):
                L.pdf(name, report, ids, 'admin', page, clip)
            images = [Image.open(L.OUT / f'{name}.png') for name in names]
        except Exception as error:
            print(fig, '| FAILED', error, flush=True)
            continue
        out = Image.new('RGB', (images[0].width, sum(i.height for i in images) + 12 * (len(images) - 1)), 'white')
        y = 0
        for image in images:
            out.paste(image, (0, y))
            y += image.height + 12
        out.save(L.OUT / f'{fig}.png')
        for name in names:
            (L.OUT / f'{name}.png').unlink()
        print(fig, '| stacked', len(parts), 'pdf slices', flush=True)


# settings figures: a range of blocks (first h2 title, last h2 title), cropped from one tall shot
BLOCK_RANGES = {
    'FIG-04-02': ('Management Systems', 'Electronic Signatures'),
    'FIG-04-03': ('Audit Trail', 'Audit Trail'),
    'FIG-04-04': ('Nonconformities and Complaints', 'Suppliers'),
    'FIG-04-05': ('Connections with Odoo Apps', 'Odoo Enterprise'),
    'FIG-04-08': ('Look', 'Look'),
}


def settings_ranges(ranges):
    from PIL import Image
    if not ranges:
        return
    titles = sorted({t for pair in ranges.values() for t in pair})
    tall = L.OUT / '_settings_tall_a.png'
    body = ("await until('.app_settings_block h2'); await w(1500);"
            " const hs = [...document.querySelectorAll('.app_settings_block h2')];"
            " return JSON.stringify(Object.fromEntries(" + json.dumps(titles)
            + ".map(t => { const i = hs.findIndex(h => h.textContent.trim() === t); if (i < 0) return [t, null];"
            " const h = hs[i], n = hs[i + 1];"  # a block ends where the next title starts
            " return [t, [h.getBoundingClientRect().top, n ? n.getBoundingClientRect().top - 16"
            " : h.closest('.app_settings_block').getBoundingClientRect().bottom]]; })))")
    result = subprocess.run([sys.executable, str(L.HERE / 'shoot.py'), L.BASE, L.DB, 'admin', 'admin', str(tall),
                             SETTINGS, '(async () => {' + L.HELP + body + '})()', '2'],
                            capture_output=True, text=True, env={**os.environ, 'SIZE': '1440x9000'})
    out = (result.stdout + result.stderr).splitlines()
    rects = json.loads(next(line for line in out if line.startswith('js: '))[4:])
    print('settings |', next((line for line in out if line.startswith('console:')), ''), flush=True)
    image = Image.open(tall)
    for fig, (first, last) in ranges.items():
        if not rects.get(first) or not rects.get(last):
            print(fig, '| settings block not found:', first, last, flush=True)
            continue
        top, bottom = rects[first][0], rects[last][1]
        image.crop((0, max(0, int(top) - 8), image.width, min(image.height, int(bottom) + 8))).save(L.OUT / f'{fig}.png')
        print(fig, '| settings', first, '→', last, int(top), int(bottom), flush=True)
    tall.unlink()


# ---------------------------------------------------------------- data steps (each one is in the notes file)
def step(model, rec_id, method, reason='Done for the manual screenshots.', login='admin'):
    """Press a button by RPC; when it opens the Sign window, sign it with the user's own login and password."""
    res = L.rpc(model, method, [[rec_id]], login=login)
    if isinstance(res, dict) and res.get('res_model') == 'tk.iso.sign.wizard':
        vals = {k[8:]: v for k, v in res['context'].items() if k.startswith('default_')}
        wizard = L.rpc('tk.iso.sign.wizard', 'create', [dict(vals, reason=reason)], login=login)
        done = L.rpc('tk.iso.sign.wizard', 'action_sign', [[wizard]], login=login,
                     context={'login': login, 'password': login})
        assert isinstance(done, dict) and done.get('type') == 'ir.actions.act_window_close', done
    return res


def setup_users():
    """Reader test user (FIG-02-01) and a Manager who requests the disposal (FIG-08-18)."""
    for login, name, group in (('reader', 'Rita Reader', 'tk_iso_compliance.group_iso_reader'),
                               ('manager', 'Paul Manager', 'tk_iso_compliance.group_iso_manager')):
        if not L.rpc('res.users', 'search', [[('login', '=', login)]]):
            uid = L.rpc('res.users', 'create', [{'name': name, 'login': login, 'password': login,
                                                 'company_id': 1, 'company_ids': [(6, 0, [1])],
                                                 'group_ids': [(6, 0, [L.ref('base.group_user'), L.ref(group)])]}])
            print('created user', login, uid)


def setup_quickstart_raise():
    """FIG-03-01: the quick start nonconformity (3.3). Process [MGT]: with [PUR] Purchasing (the manual's example) the
    demo NCR/2026/0003 makes it a repeat, which raises it to Major and requires a root cause analysis."""
    if not L.rpc('tk.iso.nonconformity', 'search', [[('title', '=', 'Burrs on bracket mounting holes'),
                                                     ('process_id', '=', 1)]]):
        print('NC', L.rpc('tk.iso.nonconformity', 'create', [{
            'title': 'Burrs on bracket mounting holes', 'severity': 'minor', 'process_id': 1, 'owner_id': 2,
            'description': '3 of 50 brackets from the last delivery have burrs on the mounting hole.'}]))


def setup_quickstart_cancel_first():
    """The first try (process Purchasing, NCR/2026/0008) became a repeat; it cannot be cancelled from Investigating,
    so it is archived."""
    for nc in L.rpc('tk.iso.nonconformity', 'search', [[('title', '=', 'Burrs on bracket mounting holes'),
                                                         ('process_id', '=', 4), ('state', '!=', 'cancelled')]]):
        L.rpc('tk.iso.nonconformity', 'action_archive', [[nc]])
        print(L.rpc('tk.iso.nonconformity', 'read', [[nc]], fields=['name', 'state', 'active']))


def setup_quickstart_correction():
    """FIG-03-02: steps 3.4 to 3.6 up to the Effective button."""
    nc = NC_QS()
    L.rpc('tk.iso.nonconformity', 'write', [[nc], {'containment': 'The 3 brackets are set aside in the quarantine rack.'}])
    step('tk.iso.nonconformity', nc, 'action_contain')
    step('tk.iso.nonconformity', nc, 'action_verify_containment')
    step('tk.iso.nonconformity', nc, 'action_investigate')
    L.rpc('tk.iso.nonconformity', 'write', [[nc], {'no_rca_reason': 'Single minor occurrence, no repeat.'}])
    capa = L.rpc('tk.iso.capa', 'create', [{
        'nc_id': nc, 'title': 'Burrs on bracket mounting holes', 'action_type': 'correction', 'owner_id': 2,
        'process_id': 1, 'due_date': datetime.date.today().isoformat(),
        'description': 'Deburr the 3 brackets and return them to stock.'}])
    step('tk.iso.nonconformity', nc, 'action_plan')
    for method in ('action_plan', 'action_start', 'action_implemented', 'action_check'):
        step('tk.iso.capa', capa, method)
    L.rpc('tk.iso.capa', 'write', [[capa], {'effectiveness_result': 'Brackets deburred and checked with a go gauge.'}])
    print('capa', L.rpc('tk.iso.capa', 'read', [[capa]], fields=['name', 'state'])[0])


def setup_quickstart_close():
    """FIG-03-03: steps 3.6 (sign Effective) and 3.7 (close with a signature)."""
    nc, capa = NC_QS(), CAPA_QS()
    step('tk.iso.capa', capa, 'action_effective', 'Brackets deburred and checked with a go gauge.')
    step('tk.iso.nonconformity', nc, 'action_verify')
    L.rpc('tk.iso.nonconformity', 'write', [[nc], {'cost_waived': True}])
    step('tk.iso.nonconformity', nc, 'action_close', 'Correction effective; no repeat expected.')
    print(L.rpc('tk.iso.nonconformity', 'read', [[nc]], fields=['name', 'state'])[0])


def company_settings():
    """The company's current ISO settings as res.config.settings values (a bare create leaves them empty)."""
    mine = L.rpc('res.config.settings', 'fields_get', [], attributes=['type'])
    theirs = L.rpc('res.company', 'fields_get', [], attributes=['type'])
    names = [n for n in mine if n.startswith('tk_iso_') and n in theirs and mine[n]['type'] == theirs[n]['type']]
    values = L.rpc('res.company', 'read', [[1]], fields=names)[0]
    for n in names:
        if mine[n]['type'] == 'many2one':
            values[n] = values[n] and values[n][0]
        elif mine[n]['type'] in ('many2many', 'one2many'):
            values[n] = [(6, 0, values[n])]
    values.pop('id', None)
    return values


def setup_settings_lockout():
    """FIG-04-07: sign one relaxing change (lockout 3 → 5), then set it back to 3 (stricter: no signature)."""
    for value in (5, 3):
        sid = L.rpc('res.config.settings', 'create', [dict(company_settings(), tk_iso_lockout_attempts=value)])
        res = L.rpc('res.config.settings', 'execute', [[sid]])
        if isinstance(res, dict) and res.get('res_model') == 'tk.iso.sign.wizard':
            vals = {k[8:]: v for k, v in res['context'].items() if k.startswith('default_')}
            wizard = L.rpc('tk.iso.sign.wizard', 'create', [dict(vals, reason='Fewer lockouts during the audit week.')])
            print('sign', L.rpc('tk.iso.sign.wizard', 'action_sign', [[wizard]], context={'login': 'admin', 'password': 'admin'}))
        print(value, L.rpc('res.company', 'read', [[1]], fields=['tk_iso_lockout_attempts']))


def setup_settings_cancel_pending():
    """After FIG-04-06: cancel the Field History change left waiting by the closed Sign window."""
    for change in L.rpc('tk.iso.settings.change', 'search', [[('state', '=', 'pending')]]):
        L.rpc('tk.iso.settings.change', 'action_cancel', [[change]])
        print('cancelled', change)
    print(L.rpc('res.company', 'read', [[1]], fields=['tk_iso_audit_profile']))


def setup_verify_trail():
    """FIG-04-03: Verify Now once."""
    sid = L.rpc('res.config.settings', 'create', [{}])
    print(L.rpc('res.config.settings', 'action_tk_iso_verify_now', [[sid]]))


def setup_iso14001():
    """FIG-05-10: an ISO 14001:2015 standard as in procedure 5.6.1 (removed again by setup_iso14001_remove)."""
    if not L.rpc('tk.iso.company.standard', 'search', [[('standard_id', '=', 2)]]):
        cs = L.rpc('tk.iso.company.standard', 'create', [{'company_id': 1, 'standard_id': 2, 'edition_id': 3, 'owner_id': 2}])
        print('standard', cs, L.rpc('tk.iso.company.standard', 'read', [[cs]], fields=['state']))


def setup_iso14001_remove():
    for cs in L.rpc('tk.iso.company.standard', 'search', [[('standard_id', '=', 2)]]):
        print(L.rpc('tk.iso.company.standard', 'read', [[cs]], fields=['state']))
        L.rpc('tk.iso.company.standard', 'unlink', [[cs]])
        print('removed', cs)


def setup_policy_communicate():
    """FIG-06-06: approve (signed) and communicate the demo Quality Policy (procedures 6.5.1 and 6.5.2)."""
    if L.rpc('tk.iso.policy', 'read', [[1]], fields=['state'])[0]['state'] == 'draft':
        step('tk.iso.policy', 1, 'action_approve', 'Approved at the management meeting.')
    L.rpc('tk.iso.policy', 'write', [[1], {'document_id': 1, 'communicated_on': datetime.date.today().isoformat(),
                                          'audience_note': 'Intranet, notice boards in both halls, induction pack, supplier portal'}])
    step('tk.iso.policy', 1, 'action_communicated')
    print(L.rpc('tk.iso.policy', 'read', [[1]], fields=['state', 'signature_status']))


def setup_risk_task():
    """FIG-07-07: one treatment action (project task) on the risk 'Single supplier of castings fails to deliver'."""
    if not L.rpc('tk.iso.risk', 'read', [[1]], fields=['task_ids'])[0]['task_ids']:
        task = L.rpc('project.task', 'create', [{
            'name': 'Audit Foundry B and approve it as second casting supplier', 'project_id': 9, 'user_ids': [(6, 0, [2])],
            'date_deadline': (datetime.date.today() + datetime.timedelta(days=45)).isoformat()}])
        L.rpc('tk.iso.risk', 'write', [[1], {'task_ids': [(4, task)]}])
        print('task', task)


def setup_risk2_restore():
    """After FIG-07-08: the Sign window was closed; put Treatment of 'Weld defects reach customers' back to empty."""
    print(L.rpc('tk.iso.risk', 'read', [[2]], fields=['state', 'treatment']))
    L.rpc('tk.iso.risk', 'write', [[2], {'treatment': False}])
    print(L.rpc('tk.iso.risk', 'read', [[2]], fields=['state', 'treatment']))


def setup_version_review():
    """FIG-08-08: Final inspection Rev. 2 sent for review by its author Marc Demo."""
    step('tk.iso.document.version', 8, 'action_submit_review', login='demo')
    print(L.rpc('tk.iso.document.version', 'read', [[8]], fields=['state']))


def setup_version_back():
    """After FIG-08-08: back to Draft, as the demo data had it."""
    step('tk.iso.document.version', 8, 'action_back_to_draft')
    print(L.rpc('tk.iso.document.version', 'read', [[8]], fields=['state']))


def setup_retention(years=1):
    """FIG-08-17/18: Keep (Years) of 'Document versions' to 1 (setup_retention_restore puts 10 back)."""
    print('before', L.rpc('tk.iso.retention.rule', 'read', [[1]], fields=['years', 'due_count'])[0])
    L.rpc('tk.iso.retention.rule', 'write', [[1], {'years': years}])
    print('after', L.rpc('tk.iso.retention.rule', 'read', [[1]], fields=['years', 'due_count'])[0])


def setup_retention_restore():
    setup_retention(10)


def setup_disposal():
    """FIG-08-18: request made by the Manager, asked for approvals, approved (signed) once by Mitchell Admin."""
    if not L.rpc('tk.iso.disposal.request', 'search', [[]]):
        dsp = L.rpc('tk.iso.retention.rule', 'action_request_disposal', [[1]], login='manager')['res_id']
        step('tk.iso.disposal.request', dsp, 'action_submit', login='manager')
        step('tk.iso.disposal.request', dsp, 'action_approve', 'Old revisions, past retention.')
    print(L.rpc('tk.iso.disposal.request', 'search_read', [[]], fields=['name', 'state', 'approver_ids']))


def setup_disposal_cancel():
    for dsp in L.rpc('tk.iso.disposal.request', 'search', [[('state', 'not in', ('done', 'cancelled'))]]):
        step('tk.iso.disposal.request', dsp, 'action_cancel')
    print(L.rpc('tk.iso.disposal.request', 'search_read', [[]], fields=['name', 'state']))


def setup_import():
    """FIG-08-16: import a zip with documents.csv and three PDFs, one line with an unknown type prefix."""
    import base64, csv, io, zipfile
    import pymupdf
    rows = [('QP-SAL-002.pdf', 'Order review', 'QP', 'SAL'), ('WI-PRD-010.pdf', 'Painting of frames', 'WI', 'PRD'),
            ('REC-014.pdf', 'Delivery checklist', 'REC', 'SAL')]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        text = io.StringIO()
        writer = csv.writer(text)
        writer.writerow(['file', 'title', 'type', 'process'])
        writer.writerows(rows)
        archive.writestr('documents.csv', text.getvalue())
        for name, title, *_ in rows:
            pdf = pymupdf.open()
            pdf.new_page().insert_text((72, 72), title, fontsize=18)
            archive.writestr(name, pdf.tobytes())
    wizard = L.rpc('tk.iso.document.import.wizard', 'create', [{
        'zip_file': base64.b64encode(buffer.getvalue()).decode(), 'zip_name': 'documents.zip'}])
    L.rpc('tk.iso.document.import.wizard', 'action_import', [[wizard]])
    print(L.rpc('tk.iso.document.import.wizard', 'read', [[wizard]], fields=['result', 'created_count']))


def setup_import_remove():
    """After FIG-08-16: delete the imported draft documents again."""
    for title in ('Order review', 'Painting of frames'):
        for doc in L.rpc('tk.iso.document', 'search', [[('title', '=', title)]]):
            versions = L.rpc('tk.iso.document.version', 'search', [[('document_id', '=', doc)]])
            L.rpc('tk.iso.document.version', 'unlink', [versions])
            L.rpc('tk.iso.document', 'unlink', [[doc]])
            print('removed document', doc, title)


def setup_qualification_evidence():
    """FIG-09-05: a sample PDF certificate as evidence on Jon Berg's MAG welding qualification."""
    import base64
    import pymupdf
    if not L.rpc('tk.iso.qualification', 'read', [[2]], fields=['evidence_ids'])[0]['evidence_ids']:
        pdf = pymupdf.open()
        pdf.new_page().insert_text((72, 72), 'Welder qualification certificate ISO 9606-1, Jon Berg', fontsize=14)
        att = L.rpc('ir.attachment', 'create', [{'name': 'MAG welding certificate Jon Berg.pdf', 'res_model':
                    'tk.iso.qualification', 'res_id': 2, 'mimetype': 'application/pdf',
                    'datas': base64.b64encode(pdf.tobytes()).decode()}])
        L.rpc('tk.iso.qualification', 'write', [[2], {'evidence_ids': [(4, att)]}])
        print('attachment', att)


SETUP = {name: fn for name, fn in globals().items() if name.startswith('setup_') and callable(fn)}

if __name__ == '__main__':
    steps = [a for a in sys.argv[1:] if a in SETUP]
    figs = [a for a in sys.argv[1:] if a.startswith('FIG-')]
    for name in steps:
        SETUP[name]()
    if steps and not figs:
        sys.exit()
    sys.argv[1:] = figs
    shots = {}
    for fig, spec in SHOTS.items():
        if not figs or fig in figs:
            try:  # a record made by a data step may not exist yet
                shots[fig] = tuple(v() if callable(v) else v for v in spec)
            except Exception as error:
                print(fig, '| FAILED', error, flush=True)
    L.run(shots, PDFS, {})
    pdf_stacks({f: v for f, v in PDF_STACKS.items() if not figs or f in figs})
    settings_ranges({f: r for f, r in BLOCK_RANGES.items() if not figs or f in figs})
