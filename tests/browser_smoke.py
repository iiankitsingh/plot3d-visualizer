from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json, os
handler=partial(SimpleHTTPRequestHandler,directory=str(Path('dist').resolve()))
server=ThreadingHTTPServer(('127.0.0.1',0),handler)
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
try:
 with sync_playwright() as pw:
  options=dict(headless=True,chromium_sandbox=True,args=['--disable-background-networking','--no-first-run'])
  if os.environ.get('CHROME_EXECUTABLE'): options['executable_path']=os.environ['CHROME_EXECUTABLE']
  browser=pw.chromium.launch(**options)
  context=browser.new_context(viewport={'width':1300,'height':1000},locale='en-US')
  context.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url) else route.abort())
  page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url,wait_until='domcontentloaded')
  def metric(name,value):
   loc=page.get_by_text(name,exact=True).locator('..')
   loc.get_by_text(value,exact=True).wait_for(timeout=15000)
   return loc.inner_text().replace('\n',' ')
  cases=[(None,'372 m²','744 m²','84.0 m'),('Metropolitan Commercial Block','668 m²','5,344 m²','112.0 m'),('Penthouse Floor Plan','354 m²','354 m²','84.0 m'),('Suburban Villa & Lot','372 m²','744 m²','84.0 m')]
  for button,f,g,p in cases:
   if button:page.get_by_role('button',name=button).click()
   print(button or 'initial default',metric('Footprint',f),metric('Gross Floor Area',g),metric('Perimeter',p))
  fixture={'type':'FeatureCollection','properties':{'coordinateSpace':'meters'},'features':[{'type':'Feature','properties':{},'geometry':{'type':'Polygon','coordinates':[[[0,0],[10,0],[10,10],[0,10],[0,0]],[[4,4],[6,4],[6,6],[4,6],[4,4]]]}}]}
  page.locator('input[type=file]').set_input_files({'name':'courtyard.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
  print('uploaded courtyard',metric('Footprint','96 m²'),metric('Gross Floor Area','192 m²'),metric('Perimeter','40.0 m'))
  assert page.locator('canvas').count()==1
  b=page.locator('canvas').bounding_box();assert b['width']>0 and b['height']>0
  assert not errors,errors
  print('Chrome',browser.version,'canvas',b['width'],b['height'],'and zero page errors')
  browser.close()
finally:
 server.shutdown();server.server_close()
