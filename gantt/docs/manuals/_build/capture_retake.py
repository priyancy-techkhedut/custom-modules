"""Retakes: native Gantt vs Gantt Master, Apps list, ungrouped lists, reschedule preview, tooltip."""
import sys
import time

from cdp import Browser
from rpc import RPC
import capture_core_helpers as H

S = sys.argv[1]
TOWER = 7
a = RPC('admin', 'admin')
b = Browser()


def unfacet():
    b.js("document.querySelectorAll('.o_searchview_facet .o_facet_remove').forEach(e => e.click())", False)
    time.sleep(1.5)


def save(path, *hl, selector=None, pad=0):
    if hl:
        b.highlight(*hl)
    b.shot(path, selector=selector, pad=pad)
    b.unhighlight()
    print('shot', path.rsplit('/', 1)[-1], flush=True)


try:
    b.login('admin', 'admin')
    # Odoo's own Gantt (Enterprise), whole year
    b.goto(f'/odoo/action-project.open_view_project_all/{TOWER}/tasks?view_type=gantt')
    b.wait('.o_gantt_view', 60)
    time.sleep(1.5)
    unfacet()
    b.click_text('.o_gantt_view button, .o_control_panel button', 'Month')
    time.sleep(0.5)
    b.click_text('.dropdown-menu .dropdown-item, .o-dropdown--menu .dropdown-item', 'Year')
    time.sleep(2)
    save(f'{S}/enterprise/eb_native_gantt.png')
    # Gantt Master, same project collapsed to the top level
    H.open_gantt(b, TOWER)
    b.click('button[data-outline=collapse]')
    time.sleep(0.5)
    b.click('.o_gantt_neo_fit')
    H.idle(b)
    save(f'{S}/enterprise/eb_gantt_neo_collapsed.png', 'button[data-outline=collapse]')
    b.click('button[data-outline=expand]')
    H.idle(b)
    # tooltip of Formwork L1, with two summaries collapsed so the tooltip fits on screen
    b.click('.o_gantt_neo_zoom[data-zoom=week]')
    H.idle(b)
    for label in ('Pre-Construction', 'Substructure'):
        b.js(f"""(() => {{ const r = [...document.querySelectorAll('.o_gantt_neo_row')].find(e => e.textContent.includes({label!r}));
            r.querySelector('.o_gantt_neo_expander').click(); }})()""", False)
        time.sleep(0.5)
    H.idle(b)
    b.js("__m.select('Formwork L1')", False)
    H.idle(b)
    x, y = b.js("(() => { const r = document.querySelector('.o_gantt_neo_handle_move').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()", False)
    for i in range(8):
        b.send('Input.dispatchMouseEvent', type='mouseMoved', x=x - 20 + i * 5, y=y)
        time.sleep(0.15)
    time.sleep(1.2)
    save(f'{S}/core/gn_tooltip.png', '.o_gantt_neo_tooltip')
    b.send('Input.dispatchMouseEvent', type='mouseMoved', x=5, y=600)
    b.click('button[data-outline=expand]')
    H.idle(b)
    # reschedule preview with real moves: lengthen two tasks that have not started
    names = ['Formwork L2', 'Rebar L2']
    tids = a.call('project.task', 'search_read', [[['project_id', '=', TOWER], ['name', 'in', names]]], fields=['tk_duration'])
    for t in tids:
        a.call('project.task', 'write', [[t['id']], {'tk_duration': t['tk_duration'] + 3}], context={'tk_gantt_no_schedule': True})
    try:
        b.click('.o_gantt_neo_reschedule')
        b.wait('.modal .modal-content')
        time.sleep(1.5)
        save(f'{S}/core/gn_reschedule.png', selector='.modal .modal-content', pad=8)
        H.close_modal(b)
    finally:
        for t in tids:
            a.call('project.task', 'write', [[t['id']], {'tk_duration': t['tk_duration']}], context={'tk_gantt_no_schedule': True})
    # ungrouped lists
    for name, url in (('gn_dependencies', '/odoo/action-tk_gantt_neo.tk_gantt_neo_link_action'),
                      ('gn_evm_snapshots', '/odoo/action-tk_gantt_neo.tk_gantt_evm_snapshot_action'),
                      ('gn_evm_graph', '/odoo/action-tk_gantt_neo.tk_gantt_evm_snapshot_action?view_type=graph')):
        b.goto(url)
        b.wait('.o_view_controller', 60)
        time.sleep(1)
        unfacet()
        if name == 'gn_evm_snapshots':
            b.js("""(() => { const i = document.querySelector('.o_searchview_input'); i.value = 'Riverside';
                i.dispatchEvent(new Event('input', {bubbles: true})); })()""", False)
            time.sleep(1)
            b.click('.o_searchview_autocomplete .o-dropdown-item, .o_searchview_autocomplete li')
            time.sleep(1.5)
        save(f'{S}/core/{name}.png')
    # Apps: the four Gantt Master modules
    b.goto('/odoo/action-base.open_module_tree?view_type=list')
    b.wait('.o_list_view', 60)
    time.sleep(1)
    unfacet()
    b.js("""(() => { const i = document.querySelector('.o_searchview_input'); i.value = 'Gantt Master';
        i.dispatchEvent(new Event('input', {bubbles: true})); })()""", False)
    time.sleep(1)
    b.click('.o_searchview_autocomplete .o-dropdown-item, .o_searchview_autocomplete li')
    time.sleep(1.5)
    b.click('.o_searchview_dropdown_toggler')
    time.sleep(0.6)
    b.click_text('.o-dropdown--menu .o_filter_menu .dropdown-item, .o_filter_menu .o-dropdown-item, .o-dropdown--menu span', 'Installed')
    time.sleep(1.5)
    b.key('Escape')
    b.js("document.body.click()", False)
    time.sleep(0.8)
    save(f'{S}/enterprise/eb_apps.png', '.o_list_renderer')
finally:
    b.close()
