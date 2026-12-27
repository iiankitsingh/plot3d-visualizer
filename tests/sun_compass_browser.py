"""Optional isolated browser regression for illustrative solar readouts."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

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
        context = browser.new_context(viewport={"width": 1300, "height": 1200})
        context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url, wait_until="domcontentloaded")
        slider = page.get_by_role("slider", name="Illustrative sun time")
        expect(slider).to_be_visible()
        expect(page.get_by_text("Illustrative solar arc; not location- or date-specific daylight analysis.")).to_be_visible()
        for preset, time, azimuth in [("Sunrise","6:30 AM",98),("Noon","12:00 PM",180),("Golden Hr","5:12 PM",258)]:
            page.get_by_role("button", name=preset, exact=True).click()
            expect(slider).to_have_attribute("aria-valuetext", time)
            expect(page.get_by_text(f"Azimuth: {azimuth}°", exact=True)).to_be_visible()
        slider.focus()
        slider.press("Home")
        expect(slider).to_have_attribute("aria-valuetext", "6:00 AM")
        expect(page.get_by_text("Azimuth: 90°", exact=True)).to_be_visible()
        expect(page.get_by_text("Elevation: 2°", exact=True)).to_be_visible()
        slider.press("ArrowRight")
        expect(slider).to_have_attribute("aria-valuetext", "6:03 AM")
        slider.press("End")
        expect(slider).to_have_attribute("aria-valuetext", "6:00 PM")
        expect(page.get_by_text("Azimuth: 270°", exact=True)).to_be_visible()
        assert not errors, errors
        print(f"Chrome {browser.version}: preset readouts, accessible time and keyboard endpoints passed.")
        browser.close()
finally:
    server.shutdown()
    server.server_close()
