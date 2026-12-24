"""Form / list screenshots for the core, AI and Enterprise Bridge manuals (EE manual DB)."""
import os
import sys
import time
import urllib.request

from cdp import Browser
from rpc import RPC, BASE

OUT = sys.argv[1]
ONLY = set(sys.argv[2:])
for d in ('core', 'ai', 'enterprise'):
    os.makedirs(f'{OUT}/{d}', exist_ok=True)
TOWER, PILE, PRACTICAL, ROOF, CURTAIN = 7, 90, 121, 109, 112

a = RPC('admin', 'admin')
b = Browser()


def act(xmlid, rec=None, view=None):
    url = f'/odoo/action-{xmlid}' + (f'/{rec}' if rec else '')
    return url + (f'?view_type={view}' if view else '')


def page(url, wait='.o_action_manager .o_view_controller, .o_action_manager .o_form_view', settle=1.0):
    b.goto(url)
    b.wait(wait, 60)
    time.sleep(settle)


def shot(app, name, *hl, selector=None, pad=0, scroll=None):
    if ONLY and name not in ONLY:
        return
    if scroll:
        b.scroll_into(scroll, 'start')
        time.sleep(0.4)
    if hl:
        b.highlight(*hl)
    b.shot(f'{OUT}/{app}/{name}.png', selector=selector, pad=pad)
    b.unhighlight()
    print('shot', app, name, flush=True)


def tab(text):
    b.click_text('.o_notebook .nav-link', text)
    time.sleep(0.6)


try:
    b.login('admin', 'admin')
    SETUP = not os.environ.get('NOSETUP')
    # --- change log rows: move Curtain wall two working days in the Gantt, keep it (delay narrative input)
    if SETUP:
      b.goto(f'/odoo/action-project.open_view_project_all/{TOWER}')
      b.wait('button[name=action_tk_open_gantt]')
      b.click('button[name=action_tk_open_gantt]')
      b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
      b.js("""(() => { let f = null; const w = (n) => { if (!n || f) return; if (n.component?.constructor?.name === 'GanttNeoAction') { f = n.component; return; }
        Object.values(n.children || {}).forEach(w); }; w(odoo.__WOWL_DEBUG__.root.__owl__);
        f.select(f.store.tasks.find((t) => t.name === 'Curtain wall').id, {reveal: true});
        const s = document.querySelector('.o_gantt_neo_scroller'); s.focus();
        for (const i of [0, 1]) setTimeout(() => s.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})), 600 * i); })()""", False)
      time.sleep(3)
      b.wait_js("document.querySelector('.o_gantt_neo').dataset.pending === '0'", 60)
    # --- Enterprise bridge: a move in Odoo's own Gantt = a write of the planned dates
    roof = a.call('project.task', 'read', [[ROOF]], fields=['planned_date_begin', 'date_deadline'])[0]
    from datetime import datetime, timedelta
    fmt = '%Y-%m-%d %H:%M:%S'
    nb = (datetime.strptime(roof['planned_date_begin'], fmt) + timedelta(days=1)).strftime(fmt)
    ne = (datetime.strptime(roof['date_deadline'], fmt) + timedelta(days=1)).strftime(fmt)
    if SETUP:
        a.call('project.task', 'write', [[ROOF], {'planned_date_begin': nb, 'date_deadline': ne}])

    # ================= CORE =================
    page(act('tk_gantt_neo.tk_gantt_neo_change_log_action'))
    shot('core', 'gn_change_log')
    b.click_text('.o_menu_sections .dropdown-toggle, .o_menu_sections button', 'Schedule')
    time.sleep(0.6)
    shot('core', 'gn_menu_schedule', '.o_menu_sections .dropdown-menu, .o-dropdown--menu')
    b.key('Escape')
    page(f'/odoo/action-project.open_view_project_all/{TOWER}')
    shot('core', 'gn_project_form', '.o_form_statusbar .o_statusbar_buttons', '.oe_button_box')
    tab('Settings')
    b.scroll_into('div[name=tk_calendar_id], .o_field_widget[name=tk_calendar_id]')
    time.sleep(0.4)
    shot('core', 'gn_project_settings', '.o_field_widget[name=tk_status_date]')
    tab('Earned Value')
    b.wait('.o_tk_evm_scurve[data-loaded="1"] svg', 60)
    time.sleep(1)
    shot('core', 'gn_project_evm', scroll='.o_notebook')
    page(f'/odoo/action-project.open_view_project_all/{TOWER}/tasks/{PILE}')
    tab('Schedule')
    shot('core', 'gn_task_schedule', scroll='.o_notebook')
    b.scroll_into('.o_field_widget[name=tk_assignment_ids]')
    time.sleep(0.4)
    shot('core', 'gn_task_schedule_links')
    page(act('tk_gantt_neo.tk_gantt_neo_link_action'))
    shot('core', 'gn_dependencies')
    page(act('tk_gantt_neo.tk_gantt_neo_assignment_action'))
    shot('core', 'gn_assignments')
    page(act('tk_gantt_neo.tk_gantt_neo_baseline_action'))
    shot('core', 'gn_baselines')
    page(act('tk_gantt_neo.tk_gantt_neo_baseline_action', 1))
    shot('core', 'gn_baseline_form')
    page(act('tk_gantt_neo.tk_gantt_evm_snapshot_action'))
    shot('core', 'gn_evm_snapshots')
    page(act('tk_gantt_neo.tk_gantt_evm_snapshot_action', view='graph'), wait='.o_graph_view, .o_view_controller')
    shot('core', 'gn_evm_graph')
    page(act('tk_gantt_neo.tk_gantt_neo_settings_action'), wait='.o_setting_container, .settings, .o_form_view', settle=2)
    shot('core', 'gn_settings')
    page(act('tk_gantt_neo.tk_gantt_neo_theme_action'))
    shot('core', 'gn_themes')
    sky = a.call('tk.gantt.theme', 'search', [[['code', '=', 'sky']]])[0]
    page(act('tk_gantt_neo.tk_gantt_neo_theme_action', sky))
    shot('core', 'gn_theme_form')
    page(act('tk_gantt_neo.tk_gantt_neo_column_action'))
    shot('core', 'gn_columns')
    page(act('tk_gantt_neo.tk_gantt_neo_view_config_action'))
    shot('core', 'gn_saved_views')
    page('/odoo/action-resource.action_resource_resource_tree/4')
    shot('core', 'gn_resource_form', '.o_field_widget[name=tk_hourly_cost]')
    page('/odoo/action-base.action_res_users/8')
    if b.exists('.o_notebook'):
        tab('Access Rights') if b.js("[...document.querySelectorAll('.o_notebook .nav-link')].some(e => e.textContent.includes('Access Rights'))", False) else None
    b.js("""(() => { const l = [...document.querySelectorAll('label, .o_form_label, span')].find(e => e.textContent.trim() === 'Gantt Master');
        if (l) l.scrollIntoView({block: 'center'}); })()""", False)
    time.sleep(0.6)
    shot('core', 'gn_user_rights')

    # ================= ENTERPRISE BRIDGE =================
    page(f'/odoo/action-project.open_view_project_all/{TOWER}/tasks/{PRACTICAL}')
    shot('enterprise', 'eb_task_main', '.o_field_widget[name=planned_date_begin], .o_field_widget[name=date_deadline]')
    tab('Schedule')
    b.scroll_into('.o_notebook', 'start')
    time.sleep(0.4)
    shot('enterprise', 'eb_task_schedule', '.o_field_widget[name=tk_deadline]')
    page(f'/odoo/action-project.open_view_project_all/{TOWER}/tasks?view_type=gantt', wait='.o_gantt_view, .o_view_controller', settle=2)
    shot('enterprise', 'eb_native_gantt')
    page(act('tk_gantt_neo.tk_gantt_neo_change_log_action'))
    shot('enterprise', 'eb_change_log', '.o_data_row')
    page('/odoo/action-base.open_module_tree?view_type=list', wait='.o_list_view, .o_kanban_view', settle=1)
    b.js("""(() => { const i = document.querySelector('.o_searchview_input'); i.value = 'Gantt Master';
        i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); })()""", False)
    time.sleep(2)
    shot('enterprise', 'eb_apps')

    # ================= AI =================
    page(act('tk_gantt_neo_ai.tk_ai_provider_action'))
    shot('ai', 'ai_providers')
    page(act('tk_gantt_neo_ai.tk_ai_provider_action', 1))
    shot('ai', 'ai_provider_form', 'button[name=action_test]', '.o_field_widget[name=key_source]')
    page(act('tk_gantt_neo_ai.tk_ai_prompt_action'))
    shot('ai', 'ai_prompts')
    page(act('tk_gantt_neo_ai.tk_ai_prompt_action', 1))
    shot('ai', 'ai_prompt_form')
    page(act('tk_gantt_neo_ai.tk_ai_budget_action'))
    shot('ai', 'ai_budgets')
    page(act('tk_gantt_neo_ai.tk_ai_usage_action'), wait='.o_view_controller, .o_view_nocontent')
    shot('ai', 'ai_usage')
    page(act('tk_gantt_neo_ai.tk_gantt_ai_report_action'))
    shot('ai', 'ai_reports')
    page(f'/odoo/action-project.open_view_project_all/{TOWER}')
    shot('ai', 'ai_project_buttons', 'button[name=action_tk_ai_ask]', 'button[name=action_tk_ai_reports]')
    # Ask dialog without a ready provider (templates)
    b.click('button[name=action_tk_ai_ask]')
    b.wait('.modal .o_field_widget[name=preview] .alert', 60)
    time.sleep(0.8)
    shot('ai', 'ai_ask_templates', selector='.modal .modal-content', pad=8)
    b.click('.modal .o_field_widget[name=kind] input[data-value=question]')
    time.sleep(0.8)
    shot('ai', 'ai_ask_question', selector='.modal .modal-content', pad=8)
    # write a Delay Narrative from templates (no provider: nothing leaves the server)
    b.click('.modal .o_field_widget[name=kind] input[data-value=delay]')
    time.sleep(0.8)
    b.click('.modal button[name=action_run]')
    b.wait('.o_tk_ai_report .o_tk_ai_figure', 120)
    time.sleep(1)
    shot('ai', 'ai_report_delay')
    # Ask dialog with a provider key (estimate only; the report is never written with it)
    a.call('tk.ai.provider', 'write', [[1], {'api_key': 'sk-ant-manual-screenshot-only'}])
    try:
        page(f'/odoo/action-project.open_view_project_all/{TOWER}')
        b.click('button[name=action_tk_open_gantt]')
        b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
        time.sleep(1)
        shot('ai', 'ai_toolbar', '.o_gantt_neo_ai', selector='.o_gantt_neo_toolbar', pad=6)
        b.click('.o_gantt_neo_ai')
        b.wait('.modal .o_field_widget[name=preview] .alert', 60)
        b.click('.modal .o_field_widget[name=kind] input[data-value=risk]')
        time.sleep(1)
        shot('ai', 'ai_ask_estimate', '.modal .o_field_widget[name=preview]', selector='.modal .modal-content', pad=8)
        b.js("document.querySelector('.modal .btn-close, .modal button[special=cancel]').click()", False)
    finally:
        a.call('tk.ai.provider', 'write', [[1], {'api_key': False}])
    # the demo risk analysis
    page(act('tk_gantt_neo_ai.tk_gantt_ai_report_action', 11), wait='.o_tk_ai_report .o_tk_ai_figure')
    shot('ai', 'ai_report_risk', '.o_tk_ai_figures')
    b.scroll_into('.o_tk_ai_drivers', 'center')
    time.sleep(0.5)
    shot('ai', 'ai_report_drivers', '.o_tk_ai_drivers')
    b.scroll_into('.o_field_widget[name=next_question], .o_tk_ai_conversation_block', 'center')
    time.sleep(0.5)
    shot('ai', 'ai_report_followup')
finally:
    b.close()

# the AI report PDF, through the report URL with an admin session
import http.cookiejar, json
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
req = urllib.request.Request(BASE + '/web/session/authenticate', json.dumps({'jsonrpc': '2.0', 'method': 'call',
    'params': {'db': '19_gantt_neo_ee_manual', 'login': 'admin', 'password': 'admin'}}).encode(), {'Content-Type': 'application/json'})
op.open(req)
with open(f'{OUT}/ai/_ai_report.pdf', 'wb') as f:
    f.write(op.open(BASE + '/report/pdf/tk_gantt_neo_ai.report_ai_report/11').read())
print('pdf saved')
