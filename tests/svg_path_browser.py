"""Isolated browser regression for ordinary closed linear SVG demo paths."""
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
def svg(path):
    return f'<svg xmlns="http://www.w3.org/2000/svg"><path d="{path}"/></svg>'
try:
    with sync_playwright() as pw:
        args=dict(headless=True,chromium_sandbox=True,args=["--disable-background-networking","--no-first-run"])
        if os.environ.get("CHROME_EXECUTABLE"):args["executable_path"]=os.environ["CHROME_EXECUTABLE"]
        browser=pw.chromium.launch(**args)
        context=browser.new_context(viewport={"width":1300,"height":1000},locale="en-US")
        context.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url) else r.abort())
        page=context.new_page();errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url,wait_until="domcontentloaded")
        def upload(name,content):
            page.locator('input[type=file]').set_input_files({"name":name+".svg","mimeType":"image/svg+xml","buffer":content.encode()})
        def metric(label,expected):
            expect(page.get_by_text(label,exact=True).locator("..").get_by_text(expected,exact=True)).to_be_visible()
        upload("implicit-path",svg("M 0 0 L 10 0 10 10 0 10 Z"))
        expect(page.get_by_text("implicit-path",exact=True)).to_be_visible()
        metric("Footprint","100 m²")
        metric("Perimeter","40.0 m")
        upload("relative-path",svg("M0 0 h10 v10 h-10 z"))
        expect(page.get_by_text("relative-path",exact=True)).to_be_visible()
        metric("Footprint","100 m²")
        metric("Perimeter","40.0 m")
        for name,content,error in [
            ("curve-path",svg("M0 0 C1 2 3 4 10 10 L0 10Z"),"Unsupported SVG path command"),
            ("multiple-subpaths",svg("M0 0 L10 0 L10 10Z M20 20 L30 20 L30 30Z"),"Multiple SVG subpaths"),
            ("transformed-path",'<svg xmlns="http://www.w3.org/2000/svg"><g transform="translate(10 20)"><path d="M0 0 H10 V10 H0 Z"/></g></svg>',"SVG transforms are not supported"),
        ]:
            upload(name,content)
            expect(page.get_by_text(error,exact=False)).to_be_visible()
            expect(page.get_by_text("relative-path",exact=True)).to_be_visible()
            metric("Footprint","100 m²")
        upload("ordinary-rect",'<svg xmlns="http://www.w3.org/2000/svg"><rect x="0" y="0" width="6" height="5"/></svg>')
        expect(page.get_by_text("ordinary-rect",exact=True)).to_be_visible()
        metric("Footprint","30 m²")
        metric("Perimeter","22.0 m")
        assert not errors,errors
        print(f"Chrome {browser.version}: absolute/relative valid linear imports, three explicit unsupported errors and rect control passed.")
        browser.close()
finally:
    server.shutdown();server.server_close()
