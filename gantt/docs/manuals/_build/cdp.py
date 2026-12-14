"""Minimal headless-Chrome driver over CDP for capturing Odoo manual screenshots."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request

import websocket

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
BASE = 'http://localhost:8099'
DB = '19_gantt_neo_ee_manual'


class Browser:
    def __init__(self, width=1600, height=1000, port=9333):
        self.width, self.height, self.port = width, height, port
        self.profile = tempfile.mkdtemp(prefix='manual_chrome_')
        self.proc = subprocess.Popen([
            CHROME, '--headless=new', f'--remote-debugging-port={port}',
            f'--user-data-dir={self.profile}', f'--window-size={width},{height}',
            '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
            '--force-device-scale-factor=1', '--lang=en-US', 'about:blank',
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))
                page = next(t for t in tabs if t['type'] == 'page')
                break
            except Exception:
                time.sleep(0.2)
        self.ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=120, suppress_origin=True)
        self.msg_id = 0
        self.send('Page.enable')
        self.send('Runtime.enable')
        self.send('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'light'}])
        self.send('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1, mobile=False)

    def send(self, method, **params):
        self.msg_id += 1
        my_id = self.msg_id
        self.ws.send(json.dumps({'id': my_id, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == my_id:
                if 'error' in msg:
                    raise RuntimeError(f'{method}: {msg["error"]}')
                return msg.get('result', {})

    def js(self, expr, await_promise=True):
        res = self.send('Runtime.evaluate', expression=expr, awaitPromise=await_promise, returnByValue=True)
        if res.get('exceptionDetails'):
            raise RuntimeError(f'JS error: {res["exceptionDetails"].get("exception", {}).get("description") or res["exceptionDetails"]}')
        return res.get('result', {}).get('value')

    def goto(self, url):
        self.send('Page.navigate', url=url if url.startswith('http') else BASE + url)
        self.wait_js('document.readyState === "complete"')

    def wait_js(self, cond, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.js(f'!!({cond})', await_promise=False):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.25)
        raise TimeoutError(cond)

    def wait(self, selector, timeout=30):
        return self.wait_js(f'document.querySelector({json.dumps(selector)})', timeout)

    def click(self, selector, index=0):
        self.wait(selector)
        self.js(f'document.querySelectorAll({json.dumps(selector)})[{index}].click()', await_promise=False)

    def click_text(self, selector, text):
        """Click the first element matching selector whose trimmed text contains text."""
        cond = (f'[...document.querySelectorAll({json.dumps(selector)})]'
                f'.find(e => e.textContent.trim().includes({json.dumps(text)}))')
        self.wait_js(cond)
        self.js(f'{cond}.click()', await_promise=False)

    def key(self, key, code=None, selector=None):
        target = f'document.querySelector({json.dumps(selector)})' if selector else 'document.activeElement || document.body'
        self.js(f"""(() => {{ const t = {target};
            for (const type of ['keydown', 'keyup'])
                t.dispatchEvent(new KeyboardEvent(type, {{key: {json.dumps(key)}, code: {json.dumps(code or key)}, bubbles: true}}));
        }})()""", await_promise=False)

    def login(self, login, password=None):
        self.goto('/web/login')
        self.js(f"""fetch('/web/session/authenticate', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
            body: JSON.stringify({{jsonrpc: '2.0', method: 'call', params: {{db: {json.dumps(DB)},
            login: {json.dumps(login)}, password: {json.dumps(password or login)}}}}})}}).then(r => r.json())""")

    def settle(self, seconds=1.0):
        time.sleep(seconds)
        self.wait_js('!document.querySelector(".o_loading_indicator, .o_blockUI")', 20)

    def shot(self, path, selector=None, pad=0, full=False):
        params = {'format': 'png'}
        if selector:
            r = self.js(f"""(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect();
                return [r.left, r.top, r.width, r.height]; }})()""", await_promise=False)
            x, y, w, h = r
            params['clip'] = {'x': max(0, x - pad), 'y': max(0, y - pad), 'width': w + 2 * pad, 'height': h + 2 * pad, 'scale': 1}
        elif full:
            params['captureBeyondViewport'] = True
        data = self.send('Page.captureScreenshot', **params)['data']
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(base64.b64decode(data))
        return path

    def close(self):
        try:
            self.ws.close()
        finally:
            self.proc.terminate()
            self.proc.wait(10)
            shutil.rmtree(self.profile, ignore_errors=True)


def _hl_js(selectors, color):
    return f"""(() => {{ for (const sel of {json.dumps(selectors)}) {{
        for (const el of [...document.querySelectorAll(sel)].slice(0, 1)) {{
            const r = el.getBoundingClientRect(); const d = document.createElement('div');
            d.className = 'manual_hl';
            Object.assign(d.style, {{position: 'fixed', left: (r.left - 4) + 'px', top: (r.top - 4) + 'px',
                width: (r.width + 8) + 'px', height: (r.height + 8) + 'px', border: '3px solid {color}',
                borderRadius: '6px', zIndex: 100000, pointerEvents: 'none', boxShadow: '0 0 0 2px rgba(255,255,255,.8)'}});
            document.body.appendChild(d);
        }} }} }})()"""


def highlight(self, *selectors, color='#F2B200'):
    self.js(_hl_js(list(selectors), color), await_promise=False)


def unhighlight(self):
    self.js("document.querySelectorAll('.manual_hl').forEach(e => e.remove())", await_promise=False)


def scroll_into(self, selector, block='center'):
    self.js(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block: {json.dumps(block)}}})", await_promise=False)


def exists(self, selector):
    return self.js(f'!!document.querySelector({json.dumps(selector)})', await_promise=False)


def text(self, selector):
    return self.js(f'(document.querySelector({json.dumps(selector)}) || {{}}).innerText', await_promise=False)


Browser.highlight = highlight
Browser.unhighlight = unhighlight
Browser.scroll_into = scroll_into
Browser.exists = exists
Browser.text = text
