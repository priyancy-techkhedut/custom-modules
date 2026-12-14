"""Screenshots of Odoo pages through headless Chrome (CDP). Usage: python3 shots.py <out_dir> <spec.json>

spec: [{"name": "...", "url": "/odoo/...", "js": "optional JS run after load", "wait": 3, "width": 1440, "height": 1000}]
SHOTS_SCALE=2 takes sharp (2x) images, as the store page needs.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import requests
import websocket

BASE = "http://127.0.0.1:8095"
SCALE = float(os.environ.get("SHOTS_SCALE", 1))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9333

out_dir, spec_path = sys.argv[1], sys.argv[2]
spec = json.load(open(spec_path))
os.makedirs(out_dir, exist_ok=True)

session = requests.Session()
response = session.post(f"{BASE}/web/session/authenticate", json={
    "jsonrpc": "2.0", "params": {"db": os.environ.get("SHOTS_DB", "iso18_p4d"), "login": os.environ.get("SHOTS_LOGIN", "admin"),
                                 "password": os.environ.get("SHOTS_PASSWORD", os.environ.get("SHOTS_LOGIN", "admin"))}})
response.raise_for_status()
sid = session.cookies.get("session_id")
assert sid, response.text[:300]

profile = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(__file__)))
chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                           "--window-size=1440,1000", "--hide-scrollbars", "--no-first-run", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            pages = requests.get(f"http://localhost:{PORT}/json/list").json()
            page = next(p for p in pages if p["type"] == "page")
            break
        except Exception:
            time.sleep(0.2)
    ws = websocket.create_connection(page["webSocketDebuggerUrl"], suppress_origin=True)
    counter = [0]

    def call(method, **params):
        counter[0] += 1
        ws.send(json.dumps({"id": counter[0], "method": method, "params": params}))
        while True:
            message = json.loads(ws.recv())
            if message.get("id") == counter[0]:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})

    call("Network.enable")
    call("Network.setCookie", name="session_id", value=sid, domain="127.0.0.1", path="/")
    call("Emulation.setDeviceMetricsOverride", width=1440, height=1000, deviceScaleFactor=1, mobile=False)
    for item in spec:
        height = item.get("height", 1900 if item.get("full") else 1000)
        call("Emulation.setDeviceMetricsOverride", width=item.get("width", 1440), height=height, deviceScaleFactor=SCALE,
             mobile=False)
        call("Page.navigate", url=BASE + item["url"])
        time.sleep(item.get("wait", 4))
        if item.get("js"):
            result = call("Runtime.evaluate", expression=item["js"], awaitPromise=True)
            if result.get("exceptionDetails"):
                print(item["name"], "JS error", result["exceptionDetails"].get("text"))
            time.sleep(item.get("js_wait", 2))
        errors = call("Runtime.evaluate", expression="Array.from(document.querySelectorAll('.o_error_dialog, .o_notification.border-danger')).map(e => e.innerText.slice(0, 200)).join(' | ')")
        text = errors.get("result", {}).get("value")
        if text:
            print(item["name"], "UI ERROR:", text)
        shot = call("Page.captureScreenshot", format="png")
        path = os.path.join(out_dir, f"{item['name']}.png")
        open(path, "wb").write(base64.b64decode(shot["data"]))
        print("saved", path)
    ws.close()
finally:
    chrome.terminate()
    chrome.wait()
    shutil.rmtree(profile, ignore_errors=True)
