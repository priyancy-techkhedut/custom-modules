"""Offline audit runner check (D86): headless Chrome, Odoo 20 offline mode, a running audit's checklist line.

Usage: python3 offline_check.py <audit id>   (server on 8095; env OFFLINE_DB, OFFLINE_LOGIN, OFFLINE_PASSWORD)

1. Online: open the audit's runner and the first line's form, so Odoo keeps them available offline.
2. Cut the network: set the line's score with the status bar and type an evidence note; Odoo queues the save.
3. Reconnect: Odoo replays the save. The script reads the line back over JSON-RPC and prints what it finds,
   plus whether the photo upload was usable while offline.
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
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9335
DB = os.environ.get("OFFLINE_DB", "claude_test_iso20_demo")
LOGIN = os.environ.get("OFFLINE_LOGIN", "admin")
PASSWORD = os.environ.get("OFFLINE_PASSWORD", LOGIN)
NOTE = "Checked offline: torque log of shift 2 seen."


def jsonrpc(session, model, method, args, kwargs=None):
    response = session.post(f"{BASE}/web/dataset/call_kw/{model}/{method}", json={
        "jsonrpc": "2.0", "params": {"model": model, "method": method, "args": args, "kwargs": kwargs or {}}})
    data = response.json()
    if "error" in data:
        raise RuntimeError(data["error"]["data"]["message"])
    return data["result"]


def main(audit_id):
    session = requests.Session()
    session.post(f"{BASE}/web/session/authenticate", json={
        "jsonrpc": "2.0", "params": {"db": DB, "login": LOGIN, "password": PASSWORD}}).raise_for_status()
    lines = jsonrpc(session, "tk.iso.audit.line", "search_read", [[("audit_id", "=", audit_id)]],
                    {"fields": ["id", "score"], "order": "sequence, id", "limit": 1})
    line_id = lines[0]["id"]
    jsonrpc(session, "tk.iso.audit.line", "write", [[line_id], {"score": "not_scored", "evidence_note": False}])

    profile = tempfile.mkdtemp()
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                               "--use-mock-keychain", "--window-size=420,900", "--no-first-run", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                page = next(p for p in requests.get(f"http://localhost:{PORT}/json/list").json() if p["type"] == "page")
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

        def js(expression, wait=0):
            value = call("Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True)
            time.sleep(wait)
            return value.get("result", {}).get("value")

        def wait_for(selector, timeout=60):
            """The first page load of a fresh database builds the asset bundles: wait, do not sleep a fixed time."""
            for _ in range(timeout * 2):
                if js(f"!!document.querySelector({json.dumps(selector)})"):
                    return True
                time.sleep(0.5)
            return False

        def network(offline):
            call("Network.emulateNetworkConditions", offline=offline, latency=0, downloadThroughput=-1,
                 uploadThroughput=-1)

        def shot(name):
            data = call("Page.captureScreenshot", format="png")["data"]
            path = os.path.join(tempfile.gettempdir(), f"iso_offline_{name}.png")
            open(path, "wb").write(base64.b64decode(data))
            return path

        call("Network.enable")
        call("Network.setCookie", name="session_id", value=session.cookies.get("session_id"), domain="127.0.0.1", path="/")
        call("Emulation.setDeviceMetricsOverride", width=420, height=900, deviceScaleFactor=1, mobile=True)
        # 1. online: the runner, then the line's form (both kept for offline use)
        call("Page.navigate", url=f"{BASE}/odoo/action-tk_iso_compliance.action_tk_iso_audit/{audit_id}")
        wait_for("button[name=action_run]")
        js("document.querySelector('button[name=action_run]').click()")
        wait_for(".o_kanban_record")
        js("document.querySelector('.o_kanban_record').click()")
        print("online form:", wait_for("div[name=evidence_note]", timeout=20))
        bar_disabled = "Array.from(document.querySelectorAll('.o_statusbar_status button')).filter(b => b.offsetParent).every(b => b.disabled)"
        print("status bar disabled online:", js(bar_disabled))
        # 2. offline: score with the status bar, write the note, save
        network(True)
        js("window.dispatchEvent(new Event('offline'))", wait=6)
        print("offline mode:", js("!!document.querySelector('.o_offline_systray, .o_navbar_offline, [class*=offline]')"))
        # a phone shows the status bar as one dropdown (the current score); a desktop shows the scores inline
        clicked = js("""(() => { const bar = document.querySelector('.o_statusbar_status');
            const inline = Array.from(bar.querySelectorAll('button[role=radio]'))
                .find(b => b.textContent.trim() === 'Compliant' && b.offsetParent);
            if (inline) { if (inline.disabled) return 'disabled'; inline.click(); return true; }
            const toggle = Array.from(bar.querySelectorAll('.dropdown-toggle')).find(b => b.offsetParent);
            if (!toggle) return 'no status bar'; if (toggle.disabled) return 'disabled'; toggle.click(); return 'opened';
            })()""", wait=1)
        if clicked == "opened":
            clicked = js("""(() => { const item = Array.from(document.querySelectorAll('.dropdown-item'))
                .find(i => i.textContent.trim() === 'Compliant'); if (!item) return 'no item'; item.click(); return true; })()""")
        time.sleep(2)
        print("status bar usable offline:", clicked)
        typed = js(f"""(() => {{ const t = document.querySelector('div[name=evidence_note] textarea');
            if (!t || t.disabled || t.readOnly) return false; t.focus(); t.value = {json.dumps(NOTE)};
            t.dispatchEvent(new Event('input', {{bubbles: true}})); t.dispatchEvent(new Event('change', {{bubbles: true}}));
            return true; }})()""", wait=1)
        print("evidence note editable offline:", typed)
        js("(document.querySelector('.o_form_button_save') || {click() {}}).click()", wait=3)
        upload = js("""(() => { const i = document.querySelector('div[name=attachment_ids] input[type=file], '
            + 'div[name=attachment_ids] button'); return i ? !(i.disabled || i.closest('.o_disabled_offline')) : null; })()""")
        print("photo upload usable offline:", upload)
        print("offline screenshot:", shot("form"))
        print("server before reconnect:", jsonrpc(session, "tk.iso.audit.line", "read", [[line_id], ["score", "evidence_note"]]))
        # 3. reconnect: Odoo replays the queued save
        network(False)
        js("window.dispatchEvent(new Event('online'))", wait=12)
        after = jsonrpc(session, "tk.iso.audit.line", "read", [[line_id], ["score", "evidence_note"]])[0]
        findings = jsonrpc(session, "tk.iso.audit.finding", "search_count", [[("line_id", "=", line_id)]])
        print("server after reconnect:", after, "findings:", findings)
        ok = after["score"] == "compliant" and after["evidence_note"] == NOTE
        print("RESULT", "OK" if ok else "NOT SYNCED")
        ws.close()
    finally:
        chrome.terminate()
        chrome.wait()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main(int(sys.argv[1]))
