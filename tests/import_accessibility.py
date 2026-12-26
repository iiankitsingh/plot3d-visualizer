"""Optional real-browser import keyboard/click/drop regression on local synthetic data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
from threading import Thread
from playwright.sync_api import sync_playwright

# Local built frontend only. No survey data, external requests, or geometry claims.
fixture = {"type": "FeatureCollection", "properties": {"coordinateSpace": "meters"},
           "features": [{"type": "Feature", "geometry": {"type": "Polygon",
                        "coordinates": [[[0,0],[5,0],[5,5],[0,5],[0,0]]]}}]}
data = json.dumps(fixture)
def file(name):
    return {"name": name+".geojson","mimeType": "application/json","buffer": data.encode()}

handler = partial(SimpleHTTPRequestHandler, directory=str(Path("dist").resolve()))
server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as pw:
        options = dict(headless=True, chromium_sandbox=True,
                       args=["--disable-background-networking", "--no-first-run"])
        if os.environ.get("CHROME_EXECUTABLE"):
            options["executable_path"] = os.environ["CHROME_EXECUTABLE"]
        browser = pw.chromium.launch(**options)
        context = browser.new_context(viewport={"width": 1300, "height": 1000})
        requests = []
        def route(r):
            requests.append(r.request.url)
            if r.request.url.startswith(url): r.continue_()
            else: r.abort()
        context.route("**/*", route)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="domcontentloaded")
        button = page.get_by_role("button", name=re.compile("^Import GeoJSON or SVG"))
        button.wait_for()
        # The preceding button is keyboard-focusable; the hidden input is skipped.
        page.get_by_role("button", name="Penthouse Floor Plan").focus()
        page.keyboard.press("Tab")
        assert button.evaluate("(el)=>document.activeElement===el")
        assert button.evaluate("(el)=>el.matches(':focus-visible')")
        with page.expect_file_chooser() as info:
            page.keyboard.press("Enter")
        info.value.set_files(file("keyboard-enter"))
        page.get_by_text("keyboard-enter", exact=True).wait_for()
        button.focus()
        with page.expect_file_chooser() as info:
            page.keyboard.press("Space")
        info.value.set_files(file("keyboard-space"))
        page.get_by_text("keyboard-space", exact=True).wait_for()
        with page.expect_file_chooser() as info:
            button.click()
        info.value.set_files(file("mouse-import"))
        page.get_by_text("mouse-import", exact=True).wait_for()
        # Synthetic local drop; original drag/drop callback stays on the control.
        transfer = page.evaluate_handle("(text)=>{const d=new DataTransfer();d.items.add(new File([text],'drop-import.geojson',{type:'application/json'}));return d;}", data)
        button.dispatch_event("dragover", {"dataTransfer": transfer})
        button.dispatch_event("drop", {"dataTransfer": transfer})
        page.get_by_text("drop-import", exact=True).wait_for()
        assert not errors, errors
        assert all(u.startswith(url) for u in requests), requests
        print(f"Chrome {browser.version}: Tab+visible focus, Enter/Space file chooser, mouse chooser and local drop all pass.")
        browser.close()
finally:
    server.shutdown()
    server.server_close()
