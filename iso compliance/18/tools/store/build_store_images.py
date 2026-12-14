# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Render the store page of tk_iso_compliance from store.html through headless Chrome (CDP).

Each <section id="n"> becomes static/description/img/n.webp (2000 px wide); the banner section becomes
static/description/banner.png (1760 × 880). The screenshots are taken first, at 2x, from a demo database:

    SHOTS_SCALE=2 SHOTS_DB=<demo db> python3 tools/dev/shots.py <shots dir> tools/store/shots.json
    python3 tools/store/build_store_images.py <shots dir> [section ...]

Naming sections (e.g. 13 14) renders only those, and needs only their screenshots.
"""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import requests
import websocket
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DESCRIPTION = os.path.join(HERE, "..", "..", "tk_iso_compliance", "static", "description")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9334
SCALE = 2


def main(shots_dir, only=()):
    html = open(os.path.join(HERE, "store.html")).read()
    html = html.replace("<head>", f'<head>\n<base href="file://{HERE}/">\n'
                                  f'<script>window.SHOTS = "file://{os.path.abspath(shots_dir)}";</script>', 1)
    work = tempfile.mkdtemp()
    page_path = os.path.join(work, "store.html")
    open(page_path, "w").write(html)
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={work}/profile",
                               "--allow-file-access-from-files", "--hide-scrollbars", "--no-first-run", "about:blank"],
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

        def evaluate(expression):
            return call("Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True)["result"].get("value")

        call("Emulation.setDeviceMetricsOverride", width=1000, height=1000, deviceScaleFactor=SCALE, mobile=False)
        call("Page.navigate", url=f"file://{page_path}")
        time.sleep(2)
        evaluate("document.fonts.ready.then(() => Promise.all(Array.from(document.images).map("
                 "img => img.complete ? 1 : new Promise(done => img.onload = img.onerror = done))))")
        scope = ", ".join(f"section.slide[id='{section}'] [data-shot]" for section in only) or "[data-shot]"
        missing = evaluate(f"""Promise.all(Array.from(document.querySelectorAll({json.dumps(scope)})).map(el => new Promise(done => {{
            const img = new Image(); img.onload = () => done(null); img.onerror = () => done(el.dataset.shot);
            img.src = getComputedStyle(el).backgroundImage.slice(5, -2); }}))).then(names => names.filter(Boolean))""")
        if missing:
            sys.exit(f"missing screenshots: {sorted(set(missing))}")
        os.makedirs(os.path.join(DESCRIPTION, "img"), exist_ok=True)
        for section in only or evaluate("Array.from(document.querySelectorAll('section.slide')).map(s => s.id)"):
            box = evaluate(f"""(() => {{ document.querySelectorAll('section.slide').forEach(s =>
                s.style.display = s.id === {json.dumps(section)} ? '' : 'none');
                const r = document.getElementById({json.dumps(section)}).getBoundingClientRect();
                return [Math.ceil(r.width), Math.ceil(r.height)]; }})()""")
            call("Emulation.setDeviceMetricsOverride", width=box[0], height=box[1], deviceScaleFactor=SCALE, mobile=False)
            time.sleep(0.5)
            image = Image.open(io.BytesIO(base64.b64decode(call("Page.captureScreenshot", format="png")["data"])))
            if section == "banner":
                path = os.path.join(DESCRIPTION, "banner.png")
                image.convert("RGB").save(path, optimize=True)
            else:
                path = os.path.join(DESCRIPTION, "img", f"{section}.webp")
                image.convert("RGB").save(path, "WEBP", quality=88, method=6)
            print(f"{path}: {image.size[0]} × {image.size[1]}, {os.path.getsize(path) // 1024} KB")
        ws.close()
    finally:
        chrome.terminate()
        chrome.wait()
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
