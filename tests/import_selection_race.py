"""Optional browser regression: overlapping local file reads and sample selection."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

# Invented model units; no real property, survey, or external requests.
fixture = {"type": "FeatureCollection", "properties": {"coordinateSpace": "meters"},
           "features": [{"type": "Feature", "geometry": {"type": "Polygon",
                        "coordinates": [[[0,0],[5,0],[5,5],[0,5],[0,0]]]}}]}
data = json.dumps(fixture)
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
        context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
        # Pause only synthetic race fixtures at the browser FileReader boundary.
        context.add_init_script("""(() => {
          const original = FileReader.prototype.readAsText;
          const pending = new Map();
          FileReader.prototype.readAsText = function(file, ...args) {
            if (!file.name.startsWith('race-')) return original.call(this,file,...args);
            pending.set(file.name,{reader:this,file});
          };
          window.pendingLocalRead = name => pending.has(name);
          window.finishLocalRead = async (name, failed=false) => {
            const item = pending.get(name);
            if (!item) throw new Error('No pending synthetic read: '+name);
            pending.delete(name);
            if (failed) item.reader.onerror?.(new Event('error'));
            else item.reader.onload?.({target:{result:await item.file.text()}});
          };
        })()""")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="domcontentloaded")
        control = page.get_by_role("button", name="Import GeoJSON or SVG", exact=False)
        control.wait_for()
        sample = page.get_by_role("button", name="Penthouse Floor Plan")
        def start(name, content=data):
            with page.expect_file_chooser() as chooser:
                control.click()
            chooser.value.set_files({"name":name+".geojson","mimeType":"application/json","buffer":content.encode()})
            page.wait_for_function("(n)=>window.pendingLocalRead(n)",arg=name+".geojson")
        def finish(name, failed=False):
            page.evaluate("([name,failed])=>window.finishLocalRead(name,failed)",[name+".geojson",failed])
            # React state is committed on the following animation frames.
            page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        def visible_name():
            return page.locator("span.text-xs.font-semibold.text-white.tracking-wide").inner_text()
        start("race-before-sample")
        sample.click()
        expected = visible_name()
        assert expected != "race-before-sample"
        finish("race-before-sample")
        assert visible_name() == expected, f"Earlier file wrongly superseded newer sample: {visible_name()}"
        start("race-older")
        start("race-newer")
        finish("race-newer")
        page.get_by_text("race-newer", exact=True).wait_for()
        finish("race-older")
        assert visible_name() == "race-newer", "Earlier import superseded newer import"
        start("race-stale-error")
        start("race-latest")
        finish("race-latest")
        page.get_by_text("race-latest", exact=True).wait_for()
        finish("race-stale-error", True)
        assert visible_name() == "race-latest"
        assert page.get_by_text('Error reading file.', exact=True).count() == 0, "Stale error replaced latest status"
        start("race-pending-success")
        start("race-current-error")
        finish("race-current-error", True)
        page.get_by_text('Error reading file.', exact=True).wait_for()
        assert visible_name() == "race-latest", "Failed current import should preserve the visible model"
        finish("race-pending-success")
        assert visible_name() == "race-latest", "Superseded success must not override newer failure"
        assert page.locator('input[type=file]').evaluate("(el)=>el.value") == "", "File input should allow retry"
        # A repeated filename is valid, and its new toast gets a full lifetime.
        page.wait_for_timeout(2200)
        start("race-current-error")
        finish("race-current-error")
        page.get_by_text("race-current-error", exact=True).wait_for()
        fresh_toast = page.get_by_text('Successfully imported "race-current-error"!', exact=True)
        fresh_toast.wait_for()
        page.wait_for_timeout(2100)
        assert fresh_toast.is_visible(), "Earlier timer dismissed the fresh notification"
        fresh_toast.wait_for(state="hidden", timeout=3500)
        assert not errors, errors
        print(f"Chrome {browser.version}: sample wins over delayed import, newer import wins over older, stale error ignored, current error preserves model, same-file retry and notification lifetime pass.")
        browser.close()
finally:
    server.shutdown()
    server.server_close()
