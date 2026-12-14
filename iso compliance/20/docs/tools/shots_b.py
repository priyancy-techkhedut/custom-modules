"""Manual 1.4.0 screenshots, group b: chapters 10 to 17 (FIG-10-* to FIG-17-*).

    python3 shots_b.py [FIG-..]            screens, PDFs and Settings blocks on the demo data as it is
    python3 shots_b.py --extra [FIG-..]    figures that need data made during the test (EXTRA below; it makes the
                                           data first, see shots_b_NOTES.md for what it changed)
FIG-13-09 must be taken before --extra: it shows both demo concerns still Received.
"""
import os; os.environ.setdefault('CDP_PORT', '9382')
import shots_lib as L
from shots_lib import FORM, LIST, ANY

M = L.menu
NC, CAPA, RCA = M('Quality ▸ Nonconformities'), M('Quality ▸ Corrective Actions'), M('Quality ▸ Root Cause Analyses')
CMP, CON = M('Quality ▸ Complaints'), M('Quality ▸ Concerns')
SUP, CERT, EVAL, SCAR = (M('Quality ▸ Approved Suppliers'), M('Quality ▸ Certificates'), M('Quality ▸ Evaluations'),
                         M('Quality ▸ Corrective Action Requests'))
EQ, CALI, OOT = M('Resources ▸ Measuring Equipment'), M('Resources ▸ Calibrations'), M('Resources ▸ Out-of-Tolerance Assessments')
OBL, CEV = M('Safety and Environment ▸ Compliance Obligations'), M('Safety and Environment ▸ Compliance Evaluations')
EMP, DRL = M('Safety and Environment ▸ Emergency Plans'), M('Safety and Environment ▸ Drills and Real Events')
ASP, HAZ = M('Safety and Environment ▸ Environmental Aspects'), M('Safety and Environment ▸ Hazards')
INC, WCO = M('Safety and Environment ▸ Incidents'), M('Safety and Environment ▸ Worker Consultation')
A, R = L.action, L.record


def rec(act, model, name, field='display_name'):
    return A(act, R(model, name, field))


NC1 = R('tk.iso.nonconformity', 'Cracked fillet welds on frame type B', 'title')
NC2 = R('tk.iso.nonconformity', 'Cracked weld on frame FR-B12', 'title')
NOCHATTER = "document.querySelector('.o-mail-Form-chatter')?.remove(); await w(500)"  # tab tables get the full width
NOFILTER = "document.querySelectorAll('.o_searchview_facet .o_facet_remove').forEach(e => e.click()); await w(1200)"

SHOTS = {
    # 10 Measuring equipment
    'FIG-10-01': ('admin', A(EQ), LIST),
    'FIG-10-02': ('admin', rec(EQ, 'tk.iso.equipment', 'PG-001'), FORM, '1440x1200'),
    'FIG-10-03': ('admin', A(CALI, R('tk.iso.calibration', 'TH-001', 'equipment_id')), FORM, '1440x700'),
    'FIG-10-04': ('admin', A(OOT, R('tk.iso.oot.assessment', 'WG-001', 'equipment_id')), FORM, '1440x720'),
    # 11 Nonconformities
    'FIG-11-01': ('admin', A(NC), LIST),
    'FIG-11-02': ('admin', A(NC, view='kanban'), LIST, '1840x1000'),
    'FIG-11-12': ('admin', A(NC, NC1), FORM, '1440x605'),
    'FIG-11-03': ('admin', A(NC, NC1), FORM, '1440x1300'),
    'FIG-11-04': ('admin', A(NC, NC2), FORM, '1440x1300'),
    'FIG-11-05': ('admin', A(NC, NC1), FORM + ';' + NOCHATTER + "; await tab('Dispositions'); await scrollTo('.o_notebook')", '1440x900'),
    'FIG-11-07': ('admin', A(NC, NC1), FORM + "; await tab('Costs'); await scrollTo('.o_notebook')"),
    'FIG-11-10': ('admin', A(M('Reporting ▸ Nonconformity Analysis')), ANY),
    'FIG-11-11': ('admin', A(M('Reporting ▸ Nonconformity Analysis'), view='pivot'), ANY),
    # 12 Root causes, actions, costs
    'FIG-12-01': ('admin', A(RCA), LIST),
    'FIG-12-02': ('admin', A(RCA, R('tk.iso.rca', 'RCA/2026/0001', 'name')),
                  FORM + "; await tab('Fishbone'); await scrollTo('.o_notebook')", '1440x1200'),
    'FIG-12-03': ('admin', A(RCA, R('tk.iso.rca', 'RCA/2026/0001', 'name')),
                  FORM + "; await tab('5 Whys'); document.querySelectorAll('.o_tk_iso_five_whys .o_tk_iso_cause')[3].click();"
                  " await w(800); await scrollTo('.o_notebook')", '1440x1000'),
    'FIG-12-05': ('admin', A(CAPA), LIST),
    'FIG-12-06': ('admin', rec(CAPA, 'tk.iso.capa', 'Preheat plates over 25 mm', 'title'), FORM, '1440x1300'),
    'FIG-12-10': ('admin', A(M('Reporting ▸ CAPA Ageing')), ANY),
    'FIG-12-11': ('admin', A(M('Reporting ▸ CAPA Ageing'), view='list'), LIST, '1600x600'),
    'FIG-12-12': ('admin', A(M('Reporting ▸ Cost of Quality')), ANY),
    'FIG-12-13': ('admin', A(NC, NC1), FORM + "; document.querySelector('.o-form-buttonbox button[name=action_open_costs]')"
                  ".click(); await w(1500); " + LIST, '1440x600'),
    # 13 Complaints and concerns
    'FIG-13-02': ('admin', A(CMP), LIST + ';' + NOFILTER),
    'FIG-13-03': ('admin', rec(CMP, 'tk.iso.complaint', 'Missing material certificates', 'subject'), FORM, '1440x1200'),
    'FIG-13-04': ('admin', rec(CMP, 'tk.iso.complaint', 'Paint damage on 6 frames', 'subject'),
                  FORM + "; await tab('Investigation')", '1440x1200'),
    'FIG-13-06': ('-', '/iso/speak-up', "await w(4500)", '1440x975'),  # the page fades in
    'FIG-13-09': ('admin', A(CON), LIST),
    # 14 Suppliers
    'FIG-14-02': ('admin', A(SUP), LIST),
    'FIG-14-03': ('admin', rec(SUP, 'tk.iso.supplier.approval', 'Nordic Castings AB'),
                  FORM + "; await tab('Certificates')", '1440x1200'),
    'FIG-14-04': ('admin', rec(SUP, 'tk.iso.supplier.approval', 'Baltic Steel Trading'),
                  FORM + "; await tab('Evaluations')", '1440x1200'),
    'FIG-14-05': ('admin', f"/odoo/res.partner/{R('res.partner', 'Nordic Castings AB', 'name')}",  # no Contacts app here
                  FORM + "; await click('.o-form-buttonbox button', 'More')", '1440x700'),  # the ISO buttons sit under More
    'FIG-14-06': ('admin', A(CERT), LIST),
    'FIG-14-07': ('admin', A(CERT, R('tk.iso.supplier.certificate', 'ISO 9001')), FORM),
    'FIG-14-08': ('admin', A(EVAL, R('tk.iso.supplier.evaluation', 'Nordic Castings AB', 'partner_id')), FORM, '1440x1200'),
    'FIG-14-09': ('admin', A(SCAR), LIST),
    'FIG-14-10': ('admin', A(SCAR, R('tk.iso.scar', 'Nordic Castings AB', 'partner_id')), FORM, '1440x1200'),
    'FIG-14-11': ('admin', A(M('Reporting ▸ Supplier Scorecards')), ANY),
    # 15 Obligations and emergencies
    'FIG-15-01': ('admin', A(OBL), LIST),
    'FIG-15-02': ('admin', rec(OBL, 'tk.iso.compliance.obligation', 'Air emission permit', 'title'), FORM, '1440x1200'),
    'FIG-15-03': ('admin', A(CEV), LIST),
    'FIG-15-04': ('admin', A(CEV, R('tk.iso.compliance.evaluation', 'Hazardous waste', 'obligation_id.title')), FORM, '1700x620'),
    'FIG-15-05': ('admin', A(EMP), LIST),
    'FIG-15-06': ('admin', rec(EMP, 'tk.iso.emergency.plan', 'Fire in the paint store', 'title'),
                  FORM + "; await tab('Response')", '1440x1200'),
    'FIG-15-07': ('admin', A(DRL, R('tk.iso.emergency.drill', 'Hydraulic oil spill', 'plan_id.title')),
                  FORM + "; await tab('Lessons and Actions')", '1440x1200'),
    # 16 Environmental aspects
    'FIG-16-02': ('admin', A(ASP), LIST),
    'FIG-16-03': ('admin', A(ASP, view='pivot'), ANY),
    'FIG-16-04': ('admin', rec(ASP, 'tk.iso.env.aspect', 'VOC emissions', 'title'), FORM + "; await tab('Controls')", '1440x1200'),
    # 17 Health and safety
    'FIG-17-01': ('admin', A(HAZ), LIST),
    'FIG-17-02': ('admin', rec(HAZ, 'tk.iso.ohs.hazard', 'Crushing of hands', 'title'), FORM, '1440x1200'),
    'FIG-17-03': ('admin', rec(HAZ, 'tk.iso.ohs.hazard', 'Welding fumes', 'title'),
                  FORM + "; await tab('Risk Matrix'); await scrollTo('.o_notebook')", '1440x1200'),
    'FIG-17-04': ('admin', rec(HAZ, 'tk.iso.ohs.hazard', 'Manual handling', 'title'),
                  FORM + "; await tab('Controls'); await scrollTo('.o_notebook')"),
    'FIG-17-05': ('admin', A(INC), LIST),
    'FIG-17-06': ('admin', A(INC, view='graph'), ANY + ';' + NOFILTER),
    'FIG-17-07': ('admin', rec(INC, 'tk.iso.ohs.incident', 'Back strain', 'title'), FORM, '1440x1200'),
    'FIG-17-08': ('admin', A(WCO, R('tk.iso.ohs.consultation', 'light curtains', 'topic')), FORM, '1440x1200'),
}
PDFS = {
    'FIG-10-05': ('tk_iso_compliance.report_tk_iso_calibration_log', [R('tk.iso.equipment', 'WG-001')], 'admin', 0, (0, 0.57)),
    'FIG-11-09': ('tk_iso_compliance.report_tk_iso_nonconformity', [NC1]),
    'FIG-12-09': ('tk_iso_compliance.report_tk_iso_capa', [R('tk.iso.capa', 'Rework and scrap the 12 frames', 'title')],
                  'admin', 0, (0, 0.71)),
    'FIG-14-12': ('tk_iso_compliance.report_tk_iso_supplier_scorecard', [R('tk.iso.supplier.approval', 'Nordic Castings')],
                  'admin', 0, (0, 0.74)),
    'FIG-16-05': ('tk_iso_compliance.report_tk_iso_env_aspect_register',
                  L.rpc('tk.iso.env.aspect', 'search', [[('state', '=', 'evaluated')]]), 'admin', 0, (0, 0.68)),
}
BLOCKS = {'FIG-13-01': 'Nonconformities and Complaints', 'FIG-14-01': 'Suppliers', 'FIG-16-01': 'Management Systems'}


# ----------------------------------------------------------------------------------------------------------------------
# Figures that need data made during the test. Each step looks its record up first, so a re-run does not duplicate it.
# ----------------------------------------------------------------------------------------------------------------------
import contextlib
import io
import re
import sys
from datetime import date, timedelta

import requests

ADMIN = 2
TODAY = date.today().isoformat()
# fill an Odoo field (input, textarea or select) by its name, inside a dialog when there is one
SET = """
const setf = async (name, value) => {
  const root = document.querySelector('.modal .o_form_view') || document;
  const e = root.querySelector(`[name="${name}"] select, [name="${name}"] textarea, [name="${name}"] input`);
  e.value = e.tagName === 'SELECT' ? JSON.stringify(value) : value;
  e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true}));
  await w(400);
};
"""
DIALOG = "await until('.modal .o_form_view'); await w(800)"


def find(model, domain):
    ids = L.rpc(model, 'search', [domain], context={'active_test': False}, limit=1, order='id desc')
    return ids[0] if ids else None


def sign(action, reason):
    """Fill in the Sign window a button opened, as admin, and press Sign."""
    assert isinstance(action, dict) and action.get('res_model') == 'tk.iso.sign.wizard', action
    wizard = L.rpc('tk.iso.sign.wizard', 'create', [{'reason': reason}], context=action['context'])
    L.rpc('tk.iso.sign.wizard', 'action_sign', [[wizard]], context={'login': 'admin', 'password': 'admin'})
    error = L.rpc('tk.iso.sign.wizard', 'read', [[wizard]], fields=['error_message'])
    assert not (error and error[0]['error_message']), error


def call(model, rid, *methods):
    for method in methods:
        L.rpc(model, method, [[rid]])


def shot_value(fig, login, url, body, size='1440x1000'):
    """L.shot, returning what the page script returned (printed as 'js: ...')."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        L.shot(fig, login, url, body, size)
    print(out.getvalue(), end='', flush=True)
    found = re.search(r'js: (\S+)', out.getvalue())
    return found.group(1) if found else None


def disposition():
    """FIG-11-06: a rework line on NCR/2026/0002, proposed and approved (signed)."""
    rid = find('tk.iso.nc.disposition', [('nc_id', '=', NC2), ('decision', '=', 'rework')])
    if not rid:
        rid = L.rpc('tk.iso.nc.disposition', 'create', [{
            'nc_id': NC2, 'item_description': 'Frame FR-B12, lot 2618', 'qty': 1, 'decision': 'rework',
            'reason': 'The crack is local at the gusset weld: grind it out and weld again with preheat.'}])
    if L.rpc('tk.iso.nc.disposition', 'read', [[rid]], fields=['state'])[0]['state'] == 'proposed':
        sign(L.rpc('tk.iso.nc.disposition', 'action_approve', [[rid]]), 'Rework is safe for a local crack')
    return rid


def rca_is_not():
    """FIG-12-04: an analysis with the Is / Is not method (no demo record uses it)."""
    rid = find('tk.iso.rca', [('method', '=', 'is_is_not')])
    return rid or L.rpc('tk.iso.rca', 'create', [{
        'method': 'is_is_not', 'owner_id': ADMIN, 'problem': 'Paint blisters on the top beam of frames from paint line 2.',
        'what_is': 'Blisters on frames painted RAL 7016', 'what_is_not': 'Frames in other colours',
        'where_is': 'Paint line 2, oven zone 3', 'where_is_not': 'Paint line 1',
        'when_is': 'Since 10 November, first two hours of the morning shift',
        'when_is_not': 'Afternoon shift; before 10 November',
        'extent_is': 'About 1 frame in 8, up to 3 blisters each', 'extent_is_not': 'Never the whole batch',
        'distinction': 'Oven zone 3 of line 2 starts cold in the morning, and the powder batch delivered on '
                       '10 November needs 180 °C to cure.'}])


def correction():
    """FIG-12-07: a correction on NCR/2026/0002, carried out and checked: in Checking, waiting for Effective."""
    rid = find('tk.iso.capa', [('nc_id', '=', NC2), ('action_type', '=', 'correction')])
    if not rid:
        rid = L.rpc('tk.iso.capa', 'create', [{
            'title': 'Grind out and weld again the cracked gusset', 'action_type': 'correction', 'nc_id': NC2,
            'owner_id': ADMIN, 'due_date': TODAY,
            'description': 'Grind out the crack, preheat to 100 °C, weld again and test with dye penetrant.'}])
        call('tk.iso.capa', rid, 'action_plan', 'action_start', 'action_implemented', 'action_check')
        L.rpc('tk.iso.capa', 'write', [[rid], {'effectiveness_result': 'Dye penetrant test after welding: no crack.'}])
    return rid


def iteration():
    """FIG-12-08: an action checked Not Effective and planned again (iteration 2)."""
    rid = find('tk.iso.capa', [('title', '=', 'Retrain the night-shift welders on the preheat step')])
    if not rid:
        rid = L.rpc('tk.iso.capa', 'create', [{
            'title': 'Retrain the night-shift welders on the preheat step', 'action_type': 'corrective',
            'owner_id': ADMIN, 'due_date': TODAY, 'effectiveness_check_on': TODAY,
            'description': 'One-hour training on WI-PRD-001 for the six night-shift welders.',
            'effectiveness_criterion': 'No traveller without a preheat entry in the next four weeks',
            'effectiveness_direction': 'at_most', 'effectiveness_target': 0, 'effectiveness_unit': 'travellers'}])
        call('tk.iso.capa', rid, 'action_plan', 'action_start', 'action_implemented', 'action_check')
        L.rpc('tk.iso.capa', 'write', [[rid], {'effectiveness_value': 3,
                                               'effectiveness_result': 'Three travellers of week 47 had no preheat entry.'}])
        call('tk.iso.capa', rid, 'action_not_effective')
        later = (date.today() + timedelta(days=28)).isoformat()
        L.rpc('tk.iso.capa', 'write', [[rid], {
            'due_date': (date.today() + timedelta(days=7)).isoformat(), 'effectiveness_check_on': later,
            'description': 'Train the night shift again and add a preheat sign-off box to the welding traveller.'}])
        call('tk.iso.capa', rid, 'action_plan')
    return rid


def fume_concern():
    """FIG-13-10/11: the demo fume extraction concern after triage and Investigate."""
    rid = R('tk.iso.concern', 'Fume extraction', 'description')
    if L.rpc('tk.iso.concern', 'read', [[rid]], fields=['state'])[0]['state'] == 'received':
        call('tk.iso.concern', rid, 'action_triage')
        L.rpc('tk.iso.concern', 'write', [[rid], {'triage_level': 'high', 'assignee_id': 5}])
        call('tk.iso.concern', rid, 'action_investigate')
    return rid


def speak_up_follow_up(code):
    """FIG-13-08: the anonymous report of FIG-13-07 answered by the team, by the reporter, then resolved."""
    rid = find('tk.iso.concern', [('channel', '=', 'speak_up'), ('description', 'like', 'Final inspection, late shift')])
    concern = L.rpc('tk.iso.concern', 'read', [[rid]], fields=['state', 'dialogue_ids'])[0]
    if concern['state'] == 'received':
        call('tk.iso.concern', rid, 'action_triage')
        L.rpc('tk.iso.concern', 'write', [[rid], {'triage_level': 'medium', 'assignee_id': ADMIN}])
        call('tk.iso.concern', rid, 'action_investigate')
    if not concern['dialogue_ids']:
        L.rpc('tk.iso.concern.dialogue', 'create', [{'concern_id': rid, 'author': 'team', 'body':
              'Thank you for telling us. We are checking the stamp log of week 47. At which inspection station did '
              'you see it?'}])
        public = requests.Session()  # the reporter, not logged in
        page = public.get(f'{L.BASE}/iso/speak-up/follow-up', timeout=60).text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        answer = public.post(f'{L.BASE}/iso/speak-up/follow-up', timeout=60, data={
            'csrf_token': token, 'code': code, 'reply': 'Station 2 at final inspection, mostly at the end of the shift.'})
        assert 'Your reply was sent' in answer.text, answer.text[:500]
        L.rpc('tk.iso.concern', 'write', [[rid], {'outcome': 'Two inspectors applied the stamp before the last check. '
                                                             'Both were retrained; the stamp is now checked at the '
                                                             'shift handover.'}])
        call('tk.iso.concern', rid, 'action_resolve')
    return rid


SPEAK_UP_SEND = """await w(3500);
const f = document.querySelector('form[action="/iso/speak-up"]');
f.querySelector('#tk_iso_category_quality').checked = true;
f.querySelector('textarea[name=description]').value = 'Final inspection, late shift: inspection stamps are applied before '
  + 'the last dimensional check, so frames that were never measured look approved.';
const html = await (await fetch('/iso/speak-up', {method: 'POST', body: new FormData(f)})).text();
const answer = new DOMParser().parseFromString(html, 'text/html');
const code = answer.querySelector('.o_tkp_code').textContent.trim();
document.querySelector('#wrap').replaceWith(answer.querySelector('#wrap'));  // the page the browser would show
await w(1500);
return code"""
FOLLOW_UP_OPEN = """await w(3000);
const f = document.querySelector('form[action="/iso/speak-up/follow-up"]');
f.querySelector('#tk_iso_code').value = %s;
const html = await (await fetch('/iso/speak-up/follow-up', {method: 'POST', body: new FormData(f)})).text();
document.querySelector('#wrap').replaceWith(new DOMParser().parseFromString(html, 'text/html').querySelector('#wrap'));
await w(1500);
return 'opened'"""
SIGN_CLOSE = ("const env = odoo.__WOWL_DEBUG__.root.env; env.services.action.doAction({type: 'ir.actions.act_window', "
              "name: 'Sign', res_model: 'tk.iso.sign.wizard', views: [[false, 'form']], target: 'new', context: "
              "{default_res_model: 'tk.iso.nonconformity', default_res_id: %d, default_meaning_code: 'closed', "
              "default_target_state: 'closed'}}); " % NC1 + DIALOG)


def extra(wanted):
    def take(fig, *spec):
        if not wanted or fig in wanted:
            L.shot(fig, *spec)

    disposition()
    take('FIG-11-06', 'admin', A(NC, NC2), FORM + "; await tab('Dispositions'); await click('.o_notebook button', "
         "'Record Execution'); " + DIALOG)
    # Close needs CAPA/2026/0002 Effective (its check is due Dec 15); the Sign window is opened with the context the
    # Close button gives it, so the demo actions stay as FIG-11-03, 11-12, 12-06 and 12-11 show them.
    take('FIG-11-08', 'admin', A(NC, NC1), FORM + '; ' + SIGN_CLOSE)
    take('FIG-12-04', 'admin', A(RCA, rca_is_not()), FORM + "; await tab('Is / Is Not'); await scrollTo('.o_notebook')")
    take('FIG-12-07', 'admin', A(CAPA, correction()), FORM + "; await click('.o_form_statusbar button', 'Effective'); "
         + DIALOG)
    take('FIG-12-08', 'admin', A(CAPA, iteration()), FORM + "; await tab('Earlier Iterations')", '1700x860')
    if not wanted or 'FIG-13-05' in wanted:
        L.shot('FIG-13-05', 'admin', A(M('Quality ▸ Raise a Concern')), DIALOG + ';' + SET +
               "await setf('category', 'safety'); await setf('description', 'Guard missing on press 2: the left side "
               "guard was taken off for maintenance on Monday and is still not back.'); "
               "await click('.modal-footer button', 'Send', 1500)")
    if not wanted or {'FIG-13-07', 'FIG-13-08'} & set(wanted):
        code = shot_value('FIG-13-07', '-', '/iso/speak-up', SPEAK_UP_SEND, '1440x470')
        assert code and len(code) > 8, code
        speak_up_follow_up(code)
        L.shot('FIG-13-08', '-', '/iso/speak-up/follow-up', FOLLOW_UP_OPEN % repr(code), '1440x895')
    fume = fume_concern()
    take('FIG-13-10', 'admin', A(CON, fume), FORM + "; await tab('Outcome')")
    take('FIG-13-11', 'admin', A(CON, fume), FORM + "; await click('.o_form_statusbar button', 'Reply to Reporter'); "
         + DIALOG)
    # archive the test records again, so the lists, reports and dashboards of the other chapters show the demo data
    L.rpc('tk.iso.capa', 'action_archive', [[correction(), iteration()]])
    L.rpc('tk.iso.rca', 'action_archive', [[rca_is_not()]])
    L.rpc('tk.iso.concern', 'action_archive', [L.rpc('tk.iso.concern', 'search', [[
        '|', ('description', 'like', 'Guard missing on press 2'), ('description', 'like', 'Final inspection, late shift')]])])


if __name__ == '__main__':
    if '--extra' in sys.argv:
        extra([a for a in sys.argv[1:] if a.startswith('FIG-')])
    else:
        L.run(SHOTS, PDFS, BLOCKS)
