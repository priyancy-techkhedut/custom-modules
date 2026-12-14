"""Screenshot Odoo pages as a given user with headless Chrome (CDP).

usage: python3 shoot.py <base_url> <db> <login> <password> <out.png> <path> [js_after_load] [wait_s]
SCHEME=light (default) or dark sets the colour scheme; the 'system' scheme follows the Mac otherwise.
TZ_ID=America/Chicago draws times in that zone instead of the Mac's.
Prints the page's console errors after "console:", so a screen that only looks right is caught.
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time

import requests
import websocket

base, db, login, password, out, path = sys.argv[1:7]
js_after = sys.argv[7] if len(sys.argv) > 7 else ''
wait_s = float(sys.argv[8]) if len(sys.argv) > 8 else 4.0
port = int(os.environ.get('CDP_PORT', '9377'))
scheme = os.environ.get('SCHEME', 'light')
width, height = (int(v) for v in os.environ.get('SIZE', '1440x1000').split('x'))

session = requests.Session()
if login != '-':
    r = session.post(f'{base}/web/session/authenticate', json={
        'jsonrpc': '2.0', 'method': 'call',
        'params': {'db': db, 'login': login, 'password': password}})
    r.raise_for_status()
    assert r.json().get('result'), r.text[:300]
sid = session.cookies.get('session_id')

chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
profile = tempfile.mkdtemp(prefix='shoot_')
proc = subprocess.Popen([chrome, '--headless=new', f'--remote-debugging-port={port}',
                         '--remote-allow-origins=*', f'--user-data-dir={profile}',
                         f'--window-size={width},{height}', '--hide-scrollbars',
                         '--no-first-run', '--no-default-browser-check',
                         '--use-mock-keychain',  # cookies without the macOS keychain (secd can stall)
                         'about:blank'],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            tabs = requests.get(f'http://127.0.0.1:{port}/json', timeout=1).json()
            page = next(t for t in tabs if t['type'] == 'page')
            break
        except Exception:
            time.sleep(0.2)
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=60)
    msg_id = [0]
    problems = []

    def call(method, **params):
        msg_id[0] += 1
        ws.send(json.dumps({'id': msg_id[0], 'method': method, 'params': params}))
        while True:
            data = json.loads(ws.recv())
            if data.get('method') == 'Runtime.exceptionThrown':
                problems.append(data['params']['exceptionDetails'].get('text', ''))
            elif data.get('method') == 'Runtime.consoleAPICalled' and data['params']['type'] == 'error':
                problems.append(' '.join(str(arg.get('value', '')) for arg in data['params']['args'])[:200])
            if data.get('id') == msg_id[0]:
                return data.get('result', {})

    call('Page.enable')
    call('Network.enable')
    call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=1,
         mobile=False)
    call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': scheme}])
    if os.environ.get('TZ_ID'):  # the web client shows times in the browser's zone, not the user's
        call('Emulation.setTimezoneOverride', timezoneId=os.environ['TZ_ID'])
    call('Runtime.enable')
    if sid:
        host = base.split('//')[1].split(':')[0]
        call('Network.setCookie', name='session_id', value=sid, domain=host, path='/')
        call('Network.setCookie', name='color_scheme', value=scheme, domain=host, path='/')
    call('Page.navigate', url=base + path)

    def evaluate(expr):
        res = call('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)
        return res.get('result', {}).get('value')

    # the blank start page is 'complete' too: wait for the requested page, then for its fonts (icons)
    for _ in range(150):
        if evaluate("location.href.startsWith(%s) && document.readyState === 'complete'" % json.dumps(base)):
            break
        time.sleep(0.2)
    evaluate('document.fonts.ready.then(() => true)')
    time.sleep(wait_s)
    if js_after:
        print('js:', evaluate(js_after))
        time.sleep(wait_s)
    shot = call('Page.captureScreenshot', format='png')
    with open(out, 'wb') as fh:
        fh.write(base64.b64decode(shot['data']))
    print('saved', out)
    print('console:', problems or 'clean')
finally:
    proc.terminate()
