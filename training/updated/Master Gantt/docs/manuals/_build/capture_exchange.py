"""Screenshots for the MS Project & Primavera manual (EE manual DB, admin)."""
import base64
import os
import sys
import time

from cdp import Browser
from rpc import RPC

OUT = sys.argv[1]
FIX = '/Users/apple/Workspace/odoo-19.0/dev-19/tk_gantt/tk_gantt_neo_exchange/tests/fixtures/'
ACTION = '/odoo/action-tk_gantt_neo_exchange.tk_gantt_exchange_job_action'
os.makedirs(OUT, exist_ok=True)

a = RPC('admin', 'admin')
a.call('res.users', 'write', [[2], {'tz': 'Europe/Paris'}])
if not a.call('res.users', 'search', [[['login', '=', 'ana.ruiz@example.com']]]):
    a.call('res.users', 'create', [{'name': 'Ana Ruiz', 'login': 'ana.ruiz@example.com', 'email': 'ana.ruiz@example.com'}])


def job(path, name):
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    return a.call('tk.gantt.exchange.job', 'create', [{'name': name, 'file': data,
        'filename': os.path.basename(path), 'tz': 'Europe/Paris'}])


b = Browser()


def shot(name, *hl, selector=None, pad=0, wait=0.8):
    time.sleep(wait)
    if hl:
        b.highlight(*hl)
    b.shot(f'{OUT}/{name}.png', selector=selector, pad=pad)
    b.unhighlight()
    print('shot', name)


try:
    b.login('admin', 'admin')
    # 1. empty list
    a.call('tk.gantt.exchange.job', 'unlink', [a.call('tk.gantt.exchange.job', 'search', [[]])])
    b.goto(ACTION)
    b.wait('.o_view_nocontent, .o_list_view')
    shot('ex_list_empty', '.o_list_button_add')
    # 2. new empty form
    b.click('.o_list_button_add')
    b.wait('.o_tk_exchange_form')
    shot('ex_form_new', '.o_field_widget[name=file]')
    # 3. a job with the MS Project file, Upload state
    jid = job(FIX + 'office_fitout.xml', 'Office Fit-Out (MS Project)')
    b.goto(f'{ACTION}/{jid}')
    b.wait('.o_tk_exchange_form button[name=action_analyse]')
    shot('ex_form_upload', 'button[name=action_analyse]')
    b.click('button[name=action_analyse]')
    b.wait('button[name=action_preview]')
    # make the lift a material resource, as the store test does
    res = a.call('tk.gantt.exchange.resource', 'search_read', [[['job_id', '=', jid]]], fields=['name'])
    lift = [r['id'] for r in res if r['name'] == 'Scissor Lift']
    if lift:
        a.call('tk.gantt.exchange.resource', 'write', [lift, {'resource_type': 'material'}])
    b.goto(f'{ACTION}/{jid}')
    b.wait('button[name=action_preview]')
    shot('ex_mapping_calendars', '.o_field_widget[name=calendar_ids]')
    b.click('.o_notebook a[name=resources]')
    b.wait('.o_field_widget[name=resource_ids] .o_data_row')
    shot('ex_mapping_resources', '.o_field_widget[name=resource_ids]')
    if b.exists('.o_notebook a[name=notes]'):
        b.click('.o_notebook a[name=notes]')
        shot('ex_mapping_notes')
    # 4. preview
    b.click('button[name=action_preview]')
    b.wait('.o_tk_exchange_report', 120)
    b.settle(1)
    shot('ex_preview', '.o_tk_exchange_cards')
    b.scroll_into('.o_tk_exchange_report', 'start')
    shot('ex_preview_report')
    # 5. import
    b.click('button[name=action_import]')
    b.wait('button[name=action_open_gantt]', 120)
    b.settle(1)
    b.js('window.scrollTo(0,0); document.querySelector(".o_content") && (document.querySelector(".o_content").scrollTop = 0)', False)
    shot('ex_done', '.o_statusbar_status', 'button[name=action_open_gantt]')
    # 6. Gantt of the imported project + export menu
    b.click('button[name=action_open_gantt]')
    b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
    b.settle(1.5)
    if b.exists('.o_gantt_neo_fit'):
        b.click('.o_gantt_neo_fit')
    shot('ex_gantt_imported', wait=1.5)
    b.click('.o_gantt_neo_export')
    b.wait('.o_gantt_neo_export_mspdi')
    shot('ex_export_menu', '.o_gantt_neo_export_mspdi', '.o_gantt_neo_export_ical', '.o_gantt_neo_import')
    b.click('.o_gantt_neo_export_mspdi')
    b.wait('.o_gantt_neo[data-exported=mspdi]', 60)
    # 7. XER with two projects
    xid = job(FIX + 'pipeline_station.xer', 'Pipeline Station (Primavera P6)')
    b.goto(f'{ACTION}/{xid}')
    b.wait('button[name=action_analyse]')
    b.click('button[name=action_analyse]')
    b.wait('button[name=action_preview]')
    b.settle(1)
    shot('ex_xer_mapping', '.o_field_widget[name=source_id]')
    # 8. list with imports and exports
    b.goto(ACTION)
    b.wait('.o_list_view .o_data_row')
    shot('ex_list_jobs')
    # 9. unsupported file error
    with open(OUT + '/plan.csv', 'w') as f:
        f.write('Task,Start,Finish\nDesign,2026-11-02,2026-11-06\n')
    cid = job(OUT + '/plan.csv', 'Spreadsheet plan')
    b.goto(f'{ACTION}/{cid}')
    b.wait('button[name=action_analyse]')
    b.click('button[name=action_analyse]')
    b.wait('.modal .modal-body')
    shot('ex_error_format', selector='.modal .modal-content', pad=12)
    b.click('.modal .btn-primary, .modal .btn-close')
    os.remove(OUT + '/plan.csv')
    # 10. milestone calendar feed on the project form
    pid = a.call('tk.gantt.exchange.job', 'read', [[jid]], fields=['project_id'])[0]['project_id'][0]
    b.goto(f'/odoo/action-project.open_view_project_all/{pid}')
    b.wait('.o_form_view .o_notebook')
    b.click_text('.o_notebook .nav-link', 'Settings')
    b.wait('button[name=action_tk_ical_enable]')
    b.scroll_into('button[name=action_tk_ical_enable]')
    shot('ex_feed_off', 'button[name=action_tk_ical_enable]')
    b.click('button[name=action_tk_ical_enable]')
    b.wait('button[name=action_tk_ical_disable]')
    b.scroll_into('button[name=action_tk_ical_disable]')
    shot('ex_feed_on', '.o_field_widget[name=tk_ical_url]')
    # 11. the confirmation before an undo (cancelled)
    b.goto(f'{ACTION}/{jid}')
    b.wait('button[name=action_undo]')
    time.sleep(0.8)
    b.click('button[name=action_undo]')
    b.wait('.modal .modal-content')
    shot('ex_undo_confirm')
    b.click_text('.modal .modal-footer button', 'Cancel')
    time.sleep(0.8)
    # 12. a preview stopped by a link loop: the sample with Draw layout also before Survey site
    src = open(FIX + 'office_fitout.xml').read()
    anchor = "Check the sockets.</Notes>\n"
    loop = anchor + """            <PredecessorLink>
                <PredecessorUID>3</PredecessorUID>
                <Type>1</Type>
                <CrossProject>0</CrossProject>
                <LinkLag>0</LinkLag>
                <LagFormat>7</LagFormat>
            </PredecessorLink>
"""
    loop_path = OUT + '/office_fitout_loop.xml'
    with open(loop_path, 'w') as f:
        f.write(src.replace(anchor, loop, 1))
    lid = job(loop_path, 'Office Fit-Out (link loop)')
    os.remove(loop_path)
    b.goto(f'{ACTION}/{lid}')
    b.wait('button[name=action_analyse]')
    b.click('button[name=action_analyse]')
    b.wait('button[name=action_preview]', 60)
    b.click('button[name=action_preview]')
    b.wait('.o_form_view .alert-danger', 120)
    shot('ex_preview_stopped', '.o_form_view .alert-danger')
    print('IMPORT_JOB', jid, 'PROJECT', pid)
finally:
    b.close()
