"""Screenshots of the Gantt Master screen for the core manual (EE manual DB)."""
import glob
import os
import sys
import time

from cdp import Browser
from rpc import RPC

OUT = sys.argv[1]
ONLY = set(sys.argv[2:])
os.makedirs(OUT, exist_ok=True)
TOWER = 7

HELPERS = r"""
window.__m = {
  root: () => document.querySelector('.o_gantt_neo'),
  idle: () => { const r = document.querySelector('.o_gantt_neo');
      return r && r.dataset.status === 'ready' && r.dataset.pending === '0' && r.dataset.reloading === '0'; },
  gantt: () => { let found = null; const walk = (n) => { if (!n || found) return;
      if (n.component?.constructor?.name === 'GanttNeoAction') { found = n.component; return; }
      Object.values(n.children || {}).forEach(walk); }; walk(odoo.__WOWL_DEBUG__.root.__owl__); return found; },
  select: (name) => { const g = __m.gantt(); g.select(g.store.tasks.find((t) => t.name === name).id, {reveal: true}); },
  key: (k, o = {}) => { const s = document.querySelector('.o_gantt_neo_scroller'); s.focus();
      s.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true, cancelable: true, ...o})); },
  widen: (extra = 12) => { const g = __m.gantt(); g.state.gridWidth = g.visibleColumns.reduce((a, c) => a + c.width, 0) + extra; },
  column: (code, on) => { const g = __m.gantt(); g.store.columns.find((c) => c.code === code).visible = on; g.state.revision++; },
  theme: (name) => { const s = document.querySelector('select.o_gantt_neo_theme');
      s.value = [...s.options].find((o) => o.text.includes(name)).value; s.dispatchEvent(new Event('change', {bubbles: true})); },
  project: (id) => { const s = document.querySelector('select.o_gantt_neo_project'); s.value = String(id);
      s.dispatchEvent(new Event('change', {bubbles: true})); },
  active: (sel) => !!document.querySelector(sel + '.active'),
};
"""

b = Browser()


def idle():
    b.wait_js('window.__m && __m.idle()', 60)
    time.sleep(0.7)


def shot(name, *hl, selector=None, pad=0):
    if ONLY and name not in ONLY:
        return
    idle()
    if hl:
        b.highlight(*hl)
    b.shot(f'{OUT}/{name}.png', selector=selector, pad=pad)
    b.unhighlight()
    print('shot', name, flush=True)


def toggle(name, on=True):
    sel = f'[data-toggle={name}]'
    if b.js(f'__m.active({repr(sel)})', False) != on:
        b.click(sel)
        time.sleep(0.4)


def panel(name, on=True):
    sel = f'[data-panel={name}]'
    if b.js(f'__m.active({repr(sel)})', False) != on:
        b.click(sel)
        time.sleep(0.4)


def close_modal():
    b.js("(document.querySelector('.modal .modal-footer button[special=cancel]') || document.querySelector('.modal .btn-close')).click()", False)
    b.wait_js('!document.querySelector(".modal")')


def open_gantt(project=TOWER, login='admin'):
    b.goto(f'/odoo/action-project.open_view_project_all/{project}')
    b.js("localStorage.removeItem('tk_gantt_neo.direction'); localStorage.removeItem('tk_gantt_neo.panels')", False)
    b.wait('button[name=action_tk_open_gantt]')
    b.click('button[name=action_tk_open_gantt]')
    b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
    b.js(HELPERS, False)
    idle()
    b.js("__m.theme('Sky')", False)
    idle()
    for t, on in (('critical', True), ('links', True), ('baseline', False), ('float', False), ('workload', False), ('driving', False)):
        toggle(t, on)
    b.click('.o_gantt_neo_zoom[data-zoom=week]')
    idle()


def standard():
    b.js("__m.widen()", False)
    b.js("__m.select('Formwork L1')", False)
    time.sleep(0.4)


try:
    a = RPC('admin', 'admin')
    b.login('admin', 'admin')
    open_gantt()
    standard()
    shot('gn_overview')
    shot('gn_toolbar', selector='.o_gantt_neo_toolbar', pad=4)
    shot('gn_critical', '[data-toggle=critical]')
    # float columns
    b.js("__m.column('free_float', true); setTimeout(() => __m.widen(), 150)", False)
    time.sleep(0.6)
    shot('gn_float_columns', '[data-column=total_float]', '[data-column=free_float]')
    b.js("__m.column('free_float', false); __m.gantt().state.gridWidth = 470", False)
    time.sleep(0.5)
    toggle('float')
    shot('gn_float_bars', '[data-toggle=float]')
    toggle('float', False)
    toggle('baseline')
    shot('gn_baseline', '[data-toggle=baseline]')
    toggle('baseline', False)
    # zoom levels
    for z in ('day', 'month'):
        b.click(f'.o_gantt_neo_zoom[data-zoom={z}]')
        shot(f'gn_zoom_{z}', f'.o_gantt_neo_zoom[data-zoom={z}]')
    b.click('.o_gantt_neo_fit')
    shot('gn_fit', '.o_gantt_neo_fit')
    b.click('.o_gantt_neo_zoom[data-zoom=week]')
    idle()
    # hover tooltip on the selected bar
    b.js("__m.select('Formwork L1')", False)
    idle()
    if b.exists('.o_gantt_neo_handle_move'):
        x, y = b.js("(() => { const r = document.querySelector('.o_gantt_neo_handle_move').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()", False)
        for dx in (0, 1, 2):
            b.send('Input.dispatchMouseEvent', type='mouseMoved', x=x + dx, y=y)
            time.sleep(0.2)
        time.sleep(0.8)
        shot('gn_tooltip', '.o_gantt_neo_tooltip')
        b.send('Input.dispatchMouseEvent', type='mouseMoved', x=5, y=500)
    # summary and driving path
    panel('summary')
    b.wait('.o_gantt_neo_summary[data-loaded="1"]', 60)
    shot('gn_summary', '.o_gantt_neo_summary')
    b.js("__m.select('Foundation inspection')", False)
    toggle('driving')
    shot('gn_driving', '[data-toggle=driving]')
    toggle('driving', False)
    # S-curve dialog from the summary
    if b.exists('.o_kpi_evm .o_tk_evm_open'):
        b.click('.o_kpi_evm .o_tk_evm_open')
        b.wait('.modal .o_tk_evm_scurve[data-loaded="1"] svg', 60)
        time.sleep(1)
        shot('gn_scurve_dialog', selector='.modal .modal-content', pad=8)
        b.click('.modal .btn-close')
        b.wait_js('!document.querySelector(".modal")')
    panel('summary', False)
    # details panel
    panel('inspector')
    b.js("__m.select('Pile driving')", False)
    shot('gn_details', '.o_gantt_neo_inspector')
    shot('gn_details_panel', selector='.o_gantt_neo_side', pad=0)
    # link mode
    b.js("__m.key('l')", False)
    time.sleep(0.3)
    b.js("__m.key('ArrowDown')", False)
    time.sleep(0.3)
    b.js("__m.key('ArrowDown')", False)
    time.sleep(0.5)
    shot('gn_link_mode', '.o_gantt_neo_link_banner')
    b.js("__m.key('Escape')", False)
    panel('inspector', False)
    # workload
    toggle('workload')
    b.wait('.o_gantt_neo_workload_row')
    shot('gn_workload', '.o_gantt_neo_workload')
    b.click_text('.o_gantt_neo_workload_row', 'Kabir')
    time.sleep(0.5)
    shot('gn_workload_person')
    toggle('workload', False)
    # export menu
    b.click('.o_gantt_neo_export')
    b.wait('.o_gantt_neo_export_menu')
    time.sleep(0.4)
    shot('gn_export_menu', '.o_gantt_neo_export_menu')
    b.click('.o_gantt_neo_capture')
    b.wait('.modal .modal-content')
    time.sleep(0.8)
    shot('gn_capture_baseline', selector='.modal .modal-content', pad=8)
    close_modal()
    # levelling
    b.click('.o_gantt_neo_level')
    b.wait('.modal .modal-content')
    time.sleep(1.2)
    shot('gn_level', selector='.modal .modal-content', pad=8)
    close_modal()
    # reschedule: make two tasks longer without scheduling, so the preview lists moves
    names = ['Pile caps', 'Ground beams']
    tids = a.call('project.task', 'search_read', [[['project_id', '=', TOWER], ['name', 'in', names]]], fields=['tk_duration'])
    for t in tids:
        a.call('project.task', 'write', [[t['id']], {'tk_duration': t['tk_duration'] + 3}], context={'tk_gantt_no_schedule': True})
    b.click('.o_gantt_neo_reschedule')
    b.wait('.modal .modal-content')
    time.sleep(1.5)
    shot('gn_reschedule', selector='.modal .modal-content', pad=8)
    close_modal()
    for t in tids:   # put them back
        a.call('project.task', 'write', [[t['id']], {'tk_duration': t['tk_duration']}], context={'tk_gantt_no_schedule': True})
    b.click('.o_gantt_neo_toolbar button[aria-label=Reload]')
    idle()
    # themes
    b.js("__m.theme('High Contrast')", False)
    shot('gn_theme_high_contrast', '.o_gantt_neo_theme')
    b.js("__m.theme('Dark')", False)
    shot('gn_theme_dark', '.o_gantt_neo_theme')
    b.js("__m.theme('Construction Site')", False)
    shot('gn_theme_construction', '.o_gantt_neo_theme')
    b.js("__m.theme('Sky')", False)
    idle()
    # variance list
    b.click('.o_gantt_neo_export')
    b.wait('.o_gantt_neo_export_menu .o_gantt_neo_variance')
    b.click('.o_gantt_neo_export_menu .o_gantt_neo_variance')
    b.wait('.o_list_view .o_data_row', 60)
    time.sleep(0.8)
    shot_v = b.shot(f'{OUT}/gn_variance.png') if (not ONLY or 'gn_variance' in ONLY) else None
    print('shot gn_variance')
    # PDF export: let the browser download it and keep page 1
    b.goto(f'/odoo/action-project.open_view_project_all/{TOWER}')
    open_gantt()
    standard()
    dl = OUT + '/_dl'
    os.makedirs(dl, exist_ok=True)
    b.send('Page.setDownloadBehavior', behavior='allow', downloadPath=dl)
    b.click('.o_gantt_neo_export')
    b.wait('.o_gantt_neo_export_menu .o_gantt_neo_export_pdf')
    b.click('.o_gantt_neo_export_menu .o_gantt_neo_export_pdf')
    b.wait('.o_gantt_neo[data-exported=pdf][data-exporting="0"]', 120)
    time.sleep(3)
    print('downloads', glob.glob(dl + '/*'))
    # unscheduled inbox: Odoo's demo project Office Design has only unscheduled tasks
    b.js("__m.project(1)", False)
    b.wait_js("__m.root().dataset.project === '1'", 60)
    idle()
    panel('inbox')
    b.wait('.o_gantt_neo_inbox')
    shot('gn_inbox', '.o_gantt_neo_inbox')
    panel('inbox', False)
    # right to left
    b.goto(f'/odoo/action-project.open_view_project_all/{TOWER}')
    b.wait('button[name=action_tk_open_gantt]')
    b.js("localStorage.setItem('tk_gantt_neo.direction', 'rtl')", False)
    b.click('button[name=action_tk_open_gantt]')
    b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
    b.js(HELPERS, False)
    b.js("__m.select('Formwork L1')", False)
    shot('gn_rtl')
    b.js("localStorage.removeItem('tk_gantt_neo.direction')", False)
    # viewer
    b.close()
    b = Browser()
    b.login('gantt.viewer')
    open_gantt()
    standard()
    shot('gn_viewer', '.o_gantt_neo_toolbar')
finally:
    b.close()
