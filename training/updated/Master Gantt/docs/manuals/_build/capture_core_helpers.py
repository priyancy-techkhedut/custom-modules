"""Shared Gantt Master screen helpers for the capture scripts."""
import time

HELPERS = r"""
window.__m = {
  root: () => document.querySelector('.o_gantt_neo'),
  idle: () => { const r = document.querySelector('.o_gantt_neo');
      return r && r.dataset.status === 'ready' && r.dataset.pending === '0' && r.dataset.reloading === '0'; },
  gantt: () => { let found = null; const walk = (n) => { if (!n || found) return;
      if (n.component?.constructor?.name === 'GanttNeoAction') { found = n.component; return; }
      Object.values(n.children || {}).forEach(walk); }; walk(odoo.__WOWL_DEBUG__.root.__owl__); return found; },
  select: (name) => { const g = __m.gantt(); g.select(g.store.tasks.find((t) => t.name === name).id, {reveal: true}); },
  theme: (name) => { const s = document.querySelector('select.o_gantt_neo_theme');
      s.value = [...s.options].find((o) => o.text.includes(name)).value; s.dispatchEvent(new Event('change', {bubbles: true})); },
  active: (sel) => !!document.querySelector(sel + '.active'),
};
"""


def idle(b):
    b.wait_js('window.__m && __m.idle()', 60)
    time.sleep(0.7)


def toggle(b, name, on=True):
    sel = f'[data-toggle={name}]'
    if b.js(f'__m.active({sel!r})', False) != on:
        b.click(sel)
        time.sleep(0.4)


def close_modal(b):
    b.js("(document.querySelector('.modal .modal-footer button[special=cancel]') || document.querySelector('.modal .btn-close')).click()", False)
    b.wait_js('!document.querySelector(".modal")')


def open_gantt(b, project):
    b.goto(f'/odoo/action-project.open_view_project_all/{project}')
    b.js("localStorage.removeItem('tk_gantt_neo.direction'); localStorage.removeItem('tk_gantt_neo.panels')", False)
    b.wait('button[name=action_tk_open_gantt]')
    b.click('button[name=action_tk_open_gantt]')
    b.wait('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 60)
    b.js(HELPERS, False)
    idle(b)
    b.js("__m.theme('Sky')", False)
    idle(b)
    for t, on in (('critical', True), ('links', True), ('baseline', False), ('float', False), ('workload', False), ('driving', False)):
        toggle(b, t, on)
    b.click('.o_gantt_neo_zoom[data-zoom=week]')
    idle(b)
