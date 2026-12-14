"""Manual 1.4.0: re-take the figures whose screen changed with the plain-words release (2026-11-25, see
shots_retake_NOTES.md). Uses the specs of shots_a/b/c; only states that are gone are rebuilt here.

    CDP_PORT=9384 python3 shots_retake.py [FIG-…]
"""
import os; os.environ.setdefault('CDP_PORT', '9384')
import sys

import shots_lib as L
import shots_a as A
import shots_b as B
import shots_c as C
from shots_lib import FORM

SIGN = ("const env = odoo.__WOWL_DEBUG__.root.env; env.services.action.doAction({type: 'ir.actions.act_window', "
        "name: 'Sign', res_model: 'tk.iso.sign.wizard', views: [[false, 'form']], target: 'new', context: "
        "{default_res_model: '%s', default_res_id: %d, default_meaning_code: '%s', default_target_state: '%s'}}); "
        "await until('.modal .o_form_view'); await w(1200)")


def spec(module, fig):
    return tuple(v() if callable(v) else v for v in module.SHOTS[fig])


def draft_policy():
    """FIG-06-05: a draft copy of the Quality Policy (the demo one is Communicated); deleted after the shot."""
    p = L.rpc('tk.iso.policy', 'read', [[1]], fields=['name', 'kind', 'statement'])[0]
    return L.rpc('tk.iso.policy', 'create', [{'name': p['name'], 'kind': p['kind'], 'statement': p['statement'],
                                              'owner_id': 2, 'company_id': 1}])


def new_disposal():
    """FIG-08-18: a new request on the rule set to 1 year, requested by the Manager, approved once by admin."""
    A.setup_retention()
    dsp = L.rpc('tk.iso.retention.rule', 'action_request_disposal', [[1]], login='manager')['res_id']
    A.step('tk.iso.disposal.request', dsp, 'action_submit', login='manager')
    A.step('tk.iso.disposal.request', dsp, 'action_approve', 'Old revisions, past retention.')
    print(L.rpc('tk.iso.disposal.request', 'read', [[dsp]], fields=['name', 'state', 'reason', 'approver_ids']))
    return dsp


def run(wanted):
    want = lambda f: not wanted or f in wanted
    take = lambda fig, *s: want(fig) and L.shot(fig, *s)
    # ---- group a
    for fig in ('FIG-01-01', 'FIG-04-07'):
        take(fig, *spec(A, fig))
    if want('FIG-04-06'):
        take('FIG-04-06', *spec(A, 'FIG-04-06'))
        A.setup_settings_cancel_pending()
    if want('FIG-06-05'):
        pid = draft_policy()
        try:
            take('FIG-06-05', 'admin', A.R('Planning ▸ Policies', pid), A.DIALOG('Approve')
                 + A.REASON('Approved at the management meeting.'))
        finally:
            L.rpc('tk.iso.policy', 'unlink', [[pid]])
    if want('FIG-07-08'):
        take('FIG-07-08', *spec(A, 'FIG-07-08'))
        A.setup_risk2_restore()
    if want('FIG-08-08'):
        A.setup_version_review()
        try:
            take('FIG-08-08', *spec(A, 'FIG-08-08'))
        finally:
            A.setup_version_back()
    if want('FIG-08-18'):
        dsp = new_disposal()
        try:
            take('FIG-08-18', 'admin', A.R('Resources ▸ Disposal Requests', dsp), FORM, '1440x1100')
        finally:
            A.setup_disposal_cancel()
            A.setup_retention_restore()
    # ---- group b
    for fig in ('FIG-10-03', 'FIG-16-04'):
        take(fig, *spec(B, fig))
    if want('FIG-16-05'):  # the register prints the stored reasons ('score 20, at or above 12')
        L.pdf('FIG-16-05', *B.PDFS['FIG-16-05'])
    take('FIG-11-08', 'admin', B.A(B.NC, B.NC1), FORM + '; ' + B.SIGN_CLOSE)
    take('FIG-12-07', 'admin', B.A(B.CAPA, B.correction()), FORM + "; await click('.o_form_statusbar button', "
         "'Effective'); " + B.DIALOG)
    # ---- group c (22-03 before 22-02: 22-02 adds a failed attempt)
    for fig in ('FIG-19-01', 'FIG-19-02', 'FIG-19-09', 'FIG-19-04', 'FIG-20-05', 'FIG-22-01', 'FIG-22-03', 'FIG-22-02',
                'FIG-22-04', 'FIG-22-05', 'FIG-22-07', 'FIG-22-09', 'FIG-22-10', 'FIG-26-01'):
        take(fig, *spec(C, fig))
    # the trail search is now by Kind of Record (plain name), not the technical model
    take('FIG-22-08', 'admin', C.TRAIL, C.LIST + '; ' + C.search('complaint', 'Search Kind of Record') + '; '
         + C.search(str(C.CMP_PAINT), 'Search Record ID'))
    # AUD/2026/002 is Closed now: the Sign window is opened with the context Sign and Close gives it
    take('FIG-18-09', 'admin', L.action(C.AUDITS, C.AUD_SAL), FORM + '; ' + SIGN % ('tk.iso.audit', C.AUD_SAL, 'approved',
         'closed') + '; ' + C.fill('reason', 'Audit report agreed at the closing meeting') + '; ' + C.fill('login', 'admin')
         + '; ' + C.fill('password', 'admin'))
    if want('FIG-19-03'):  # Mitchell Admin's default company is Chicago for the shot only (as shots_c.py does)
        chicago = C.one('res.company', [('name', '=', 'My Company (Chicago)')])
        L.rpc('res.users', 'write', [[2], {'company_id': chicago}])
        try:
            C.slow_shot('FIG-19-03', *C.SLOW['FIG-19-03'])
        finally:
            L.rpc('res.users', 'write', [[2], {'company_id': 1}])
    C.crop({f: b for f, b in C.CROP.items() if f.startswith(('FIG-19', 'FIG-22')) and want(f)})


if __name__ == '__main__':
    run([a for a in sys.argv[1:] if a.startswith('FIG-')])
