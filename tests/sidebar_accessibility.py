"""Isolated keyboard regression for the Plot3D collapsed control panel."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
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
        context=browser.new_context(viewport={"width":1300,"height":1000})
        context.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
        page=context.new_page()
        page.goto(url,wait_until="domcontentloaded")
        close=page.get_by_role("button",name="Collapse Sidebar")
        open_panel=page.get_by_role("button",name="Open Control Panel")
        aside=page.locator("aside")
        close.focus()
        page.keyboard.press("Enter")
        expect(open_panel).to_be_visible()
        expect(aside).to_have_attribute("inert","")
        expect(aside).to_have_attribute("aria-hidden","true")
        expect(open_panel).to_be_focused()
        # Hidden content must be skipped even when navigating both directions.
        for key in ("Tab","Tab","Shift+Tab","Shift+Tab"):
            page.keyboard.press(key)
            assert not aside.evaluate("(el)=>el.contains(document.activeElement)")
        open_panel.focus()
        page.keyboard.press("Space")
        expect(close).to_be_focused()
        expect(aside).not_to_have_attribute("inert","")
        expect(aside).to_have_attribute("aria-hidden","false")
        page.keyboard.press("Tab")
        expect(page.get_by_role("button",name="Suburban Villa & Lot")).to_be_focused()
        # A pointer operation follows the same focus lifecycle.
        close.click()
        expect(open_panel).to_be_focused()
        open_panel.click()
        expect(close).to_be_focused()
        print(f"Chrome {browser.version}: collapsed controls inert, keyboard/pointer focus restored and controls reachable.")
        browser.close()
finally:
    server.shutdown();server.server_close()
