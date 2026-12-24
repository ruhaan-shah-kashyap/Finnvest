import importlib.util, pathlib, os, threading, socket, sys
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient
import uvicorn
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('public_site',root/'app/public_site.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
app=FastAPI();app.include_router(m.router);app.mount('/app-ui',StaticFiles(directory=root/'frontend'),name='frontend')
os.environ['FINNVEST_PUBLIC_URL']='https://example.org'
client=TestClient(app)
routes=['/','/learn/kids','/learn/adults','/educators']
for route in routes:
 r=client.get(route);assert r.status_code==200 and f'href="https://example.org{route}"' in r.text
assert client.get('/sitemap.xml').status_code==200
assert client.get('/robots.txt').status_code==200
print('Public routes, metadata, sitemap and robots passed.')
if '--http-only' in sys.argv: raise SystemExit(0)
from playwright.sync_api import sync_playwright
sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True);thread.start()
with sync_playwright() as pw:
 browser=pw.chromium.launch(**({'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}),args=['--no-sandbox'])
 for width in (320,390,768,1440):
  page=browser.new_page(viewport={'width':width,'height':900})
  errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
  for route in routes:
   page.goto(f'http://127.0.0.1:{port}{route}',wait_until='networkidle')
   assert page.locator('h1').count()==1 and page.locator('h1').is_visible(),(route,width)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(route,width,'horizontal overflow')
   assert page.locator('img').evaluate_all('(els)=>els.every(e=>e.complete&&e.naturalWidth>0)'),(route,width,'broken image')
   assert not errors,errors
  page.close()
 browser.close()
server.should_exit=True;thread.join(timeout=5)
print('4 public routes rendered at 4 viewport widths (16 checks); metadata and sitemap passed.')
