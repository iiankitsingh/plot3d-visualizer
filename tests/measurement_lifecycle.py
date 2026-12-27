"""Optional isolated browser regression for unfinished measurement lifecycle."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import json
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

handler=partial(SimpleHTTPRequestHandler,directory=str(Path("dist").resolve()))
server=ThreadingHTTPServer(("127.0.0.1",0),handler)
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as pw:
        options=dict(headless=True,chromium_sandbox=True,args=["--disable-background-networking","--no-first-run"])
        if os.environ.get("CHROME_EXECUTABLE"):options["executable_path"]=os.environ["CHROME_EXECUTABLE"]
        browser=pw.chromium.launch(**options)
        context=browser.new_context(viewport={"width":1300,"height":1200})
        context.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
        page=context.new_page();errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url,wait_until="domcontentloaded")
        activate=page.get_by_role("button",name="Activate Tape Measure",exact=True)
        deactivate=page.get_by_role("button",name="Click 2 Points to Measure...",exact=True)
        preview=page.get_by_text("Measuring:",exact=False)
        completed=page.get_by_title("Remove measurement")
        activate.click()
        page.locator("canvas").click(position={"x":920,"y":835})
        expect(preview).to_have_count(1,timeout=10000)
        deactivate.click()
        expect(preview).to_have_count(0,timeout=2000)
        activate.click()
        page.locator("canvas").click(position={"x":930,"y":810})
        expect(preview).to_have_count(1)
        expect(completed).to_have_count(0)
        page.locator("canvas").click(position={"x":1030,"y":840})
        expect(completed).to_have_count(1)
        expect(preview).to_have_count(0)
        # Deactivating retains completed markers.
        deactivate.click()
        expect(completed).to_have_count(1)
        activate.click()
        page.locator("canvas").click(position={"x":1000,"y":850})
        expect(preview).to_have_count(1)
        page.get_by_role("button",name="Metropolitan Commercial Block").click()
        expect(activate).to_be_visible()
        expect(preview).to_have_count(0)
        expect(completed).to_have_count(0)
        # Clearing completed measurements also cancels an active draft.
        activate.click()
        page.locator("canvas").click(position={"x":930,"y":810})
        page.locator("canvas").click(position={"x":1030,"y":840})
        expect(completed).to_have_count(1)
        page.locator("canvas").click(position={"x":1000,"y":850})
        expect(preview).to_have_count(1)
        page.get_by_title("Clear all measurements").click()
        expect(activate).to_be_visible()
        expect(preview).to_have_count(0)
        expect(completed).to_have_count(0)
        # A successful local upload swaps the scene and cancels the draft.
        activate.click()
        page.locator("canvas").click(position={"x":930,"y":810})
        expect(preview).to_have_count(1)
        fixture={"type":"FeatureCollection","properties":{"coordinateSpace":"meters"},"features":[{"type":"Feature","geometry":{"type":"Polygon","coordinates":[[[0,0],[5,0],[5,5],[0,5],[0,0]]]}}]}
        page.locator("input[type=file]").set_input_files({"name":"measurement-demo.geojson","mimeType":"application/json","buffer":json.dumps(fixture).encode()})
        expect(page.get_by_text("measurement-demo",exact=True)).to_be_visible()
        expect(activate).to_be_visible()
        expect(preview).to_have_count(0)
        expect(completed).to_have_count(0)
        assert not errors,errors
        print(f"Chrome {browser.version}: cancel, new draft, complete, preserve completed, switch sample, clear and upload passed.")
        browser.close()
finally:
    server.shutdown();server.server_close()
