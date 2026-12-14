"""Shared helpers for the manual screenshots (manual 1.4.0) on the manual server: port 8097, database
claude_iso20_manual (Odoo Enterprise, every connection, demo data). Output: docs/screenshots/manual-1.4.0/FIG-xx-yy.png.

Each chapter group has its own script (shots_ch_*.py) with a SHOTS map and calls run(SHOTS); set CDP_PORT per script
so several can run at once. Logins: admin/admin (ISO Administrator), demo/demo (Process Owner).

    shot(fig, login, url, js_body, size)   a screen: url from action()/menu()/record(); js_body runs after load
    pdf(fig, report, ids, login, page)     a page of a printed report, drawn with pymupdf (retried until every word has ink)
    settings(figs)                         Settings blocks cropped from one tall shot by their h2 title
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pymupdf
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'docs' / 'screenshots' / 'manual-1.4.0'
BASE, DB = 'http://127.0.0.1:8097', 'claude_iso20_manual'
M = 'tk_iso_compliance'

HELP = """
const w = ms => new Promise(r => setTimeout(r, ms));
const until = async (s, n = 80) => { for (let i = 0; i < n; i++) { const e = document.querySelector(s); if (e) return e; await w(100); } return null; };
const byText = (s, t) => [...document.querySelectorAll(s)].find(e => e.textContent.trim() === t);
const click = async (s, t, ms = 900) => { const e = byText(s, t); if (e) { e.click(); await w(ms); } return !!e; };
const tab = async t => click('.o_notebook .nav-link', t);
const scrollTo = async s => { const e = typeof s === 'string' ? document.querySelector(s) : s; if (e) { e.scrollIntoView({block: 'start'}); await w(600); } return !!e; };
"""
FORM = "await until('.o_form_view .o_form_sheet, .o_form_view .o_form_sheet_bg'); await w(400)"
LIST = "await until('.o_list_view .o_data_row, .o_kanban_view .o_kanban_record, .o_view_nocontent'); await w(400)"
ANY = "await until('.o_action_manager .o_action, .o_action_manager > div'); await w(800)"

_sessions = {}


def session(login='admin'):
    if login not in _sessions:
        s = requests.Session()
        r = s.post(f'{BASE}/web/session/authenticate', json={'jsonrpc': '2.0', 'method': 'call', 'params': {
            'db': DB, 'login': login, 'password': login}})
        r.raise_for_status()
        assert r.json().get('result'), r.text[:300]
        _sessions[login] = s
    return _sessions[login]


def rpc(model, method, args=(), login='admin', **kw):
    r = session(login).post(f'{BASE}/web/dataset/call_kw', json={'jsonrpc': '2.0', 'method': 'call', 'params': {
        'model': model, 'method': method, 'args': list(args), 'kwargs': kw}})
    r.raise_for_status()
    body = r.json()
    if 'error' in body:
        raise RuntimeError(body['error']['data'].get('message', body['error']))
    return body['result']


def ref(xmlid):
    """Database id of an xml id (module.name)."""
    module, name = xmlid.split('.', 1)
    found = rpc('ir.model.data', 'search_read', [[('module', '=', module), ('name', '=', name)]], fields=['res_id'])
    assert found, xmlid
    return found[0]['res_id']


def menu(path):
    """Action of a menu given as 'ISO Compliance ▸ Quality ▸ Nonconformities' (section levels in between may be skipped)."""
    parts = [p.strip() for p in path.split('▸')]
    menus = rpc('ir.ui.menu', 'search_read', [[('name', '=', parts[-1]), ('action', '!=', False)]],
                fields=['complete_name', 'action'])
    hits = [m for m in menus if all(p in m['complete_name'].split('/') for p in parts)]
    assert hits, f'no menu {path}: {[m["complete_name"] for m in menus]}'
    return int(hits[0]['action'].split(',')[1])


def action(xmlid_or_id, rec_id=None, view=None):
    """URL of an action (xml id, or database id), optionally on one record."""
    key = xmlid_or_id if isinstance(xmlid_or_id, int) else xmlid_or_id
    url = f'/odoo/action-{key}' + (f'/{rec_id}' if rec_id else '')
    return url + (f'?view_type={view}' if view else '')


def record(model, name, field='display_name'):
    """Database id of the first record whose name contains `name`."""
    ids = rpc(model, 'search', [[(field if field != 'display_name' else 'display_name', 'ilike', name)]], limit=1,
              context={'active_test': False})
    assert ids, f'no {model} named {name!r}'
    return ids[0]


def js(body):
    return '(async () => {' + HELP + body + '; return document.title; })()'


def shot(fig, login, url, body=ANY, size='1440x1000', scheme='light'):
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, 'SIZE': size, 'SCHEME': scheme}
    result = subprocess.run([sys.executable, str(HERE / 'shoot.py'), BASE, DB, login, login, str(OUT / f'{fig}.png'),
                             url, js(body), '1.5'], capture_output=True, text=True, env=env)
    lines = (result.stdout + result.stderr).strip().splitlines()
    print(fig, '|', ' '.join(line for line in lines if line.startswith(('js:', 'console:', 'Traceback', 'Error')))[:240],
          flush=True)


def pdf(fig, report, ids, login='admin', page=0, clip=None, dpi=130):
    """Page `page` of report `report` (xml id of the report template name) for record ids, as a PNG.
    clip=(top, bottom) as fractions of the page height crops it (e.g. (0, 0.45) for the top)."""
    OUT.mkdir(parents=True, exist_ok=True)
    ids = ','.join(str(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids]))
    for attempt in range(12):
        response = session(login).get(f'{BASE}/report/pdf/{report}/{ids}', timeout=180)
        response.raise_for_status()
        document = pymupdf.open(stream=response.content, filetype='pdf')
        sheet = document[page]
        rect = sheet.rect if not clip else pymupdf.Rect(0, sheet.rect.height * clip[0], sheet.rect.width,
                                                         sheet.rect.height * clip[1])
        pix = sheet.get_pixmap(dpi=dpi, clip=rect)
        scale = pix.width / rect.width
        blank, words = 0, [w for w in sheet.get_text('words', clip=rect) if any(c.isalnum() for c in w[4])]
        for word in words:
            x0, y0, x1, y1 = (int(v * scale) for v in (word[0] - rect.x0, word[1] - rect.y0, word[2] - rect.x0,
                                                         word[3] - rect.y0))
            dark = any(sum(pix.pixel(min(max(x, 0), pix.width - 1), min(max(y, 0), pix.height - 1))[:3]) < 450
                       for x in range(x0, x1 + 1, 2) for y in range(y0, y1 + 1, 2))
            blank += not dark
        if blank <= max(2, len(words) * 0.03):  # light grey and white-on-colour words read as 'no ink'
            pix.save(OUT / f'{fig}.png')
            print(fig, f'| pdf {report} page {page + 1} of {len(document)}, attempt {attempt + 1}', flush=True)
            return
    print(fig, '| PDF stayed without ink', flush=True)


def settings(blocks, login='admin'):
    """{fig: h2 title} of the ISO Compliance Settings page, each cropped from one tall shot."""
    from PIL import Image
    if not blocks:
        return
    tall = OUT / f"_settings_tall_{os.environ.get('CDP_PORT', '9377')}.png"
    body = ("await until('.app_settings_block h2'); await w(1500);"
            " const hs = [...document.querySelectorAll('.app_settings_block[data-key=\"tk_iso_compliance\"] h2, "
            ".app_settings_block h2')];"
            " return JSON.stringify(Object.fromEntries(" + json.dumps(sorted(set(blocks.values())))
            + ".map(t => { const i = hs.findIndex(h => h.textContent.trim() === t); if (i < 0) return [t, null];"
            " const h = hs[i]; const n = hs[i + 1];"
            " const end = n && n.closest('.app_settings_block') === h.closest('.app_settings_block')"
            " ? n.getBoundingClientRect().top : h.closest('.app_settings_block').getBoundingClientRect().bottom;"
            " return [t, [h.getBoundingClientRect().top, end]]; })))")
    script = '(async () => {' + HELP + body + '})()'
    result = subprocess.run([sys.executable, str(HERE / 'shoot.py'), BASE, DB, login, login, str(tall),
                             action(f'{M}.action_tk_iso_config_settings'), script, '2'],
                            capture_output=True, text=True, env={**os.environ, 'SIZE': '1440x9000'})
    line = next(line for line in result.stdout.splitlines() if line.startswith('js: '))
    rects = json.loads(line[4:])
    image = Image.open(tall)
    for fig, title in blocks.items():
        if not rects.get(title):
            print(fig, '| settings block not found:', title, flush=True)
            continue
        top, bottom = rects[title]
        image.crop((0, max(0, int(top) - 8), image.width, min(image.height, int(bottom) + 8))).save(OUT / f'{fig}.png')
        print(fig, '| settings block', title, int(top), int(bottom), flush=True)
    tall.unlink()


def run(shots, pdfs=(), blocks=None):
    """shots: {fig: (login, url, js_body[, size])}; pdfs: {fig: (report, ids[, login, page, clip])}; argv filters."""
    wanted = set(sys.argv[1:])
    for fig, spec in shots.items():
        if not wanted or fig in wanted:
            try:
                shot(fig, *spec)
            except Exception as error:  # one bad figure must not stop the rest
                print(fig, '| FAILED', error, flush=True)
    for fig, spec in dict(pdfs).items():
        if not wanted or fig in wanted:
            try:
                pdf(fig, *spec)
            except Exception as error:
                print(fig, '| FAILED', error, flush=True)
    settings({f: t for f, t in (blocks or {}).items() if not wanted or f in wanted})
