"""Optional browser integration check in CI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, threading
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app, engine
from playwright.sync_api import sync_playwright
with TemporaryDirectory() as tmp, sync_playwright() as p:
    engine.HOME=Path(tmp)
    engine.setup()
    srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    b=p.chromium.launch()
    tab=b.new_page()
    errors=[]
    tab.on('pageerror',lambda e: errors.append(str(e)))
    tab.goto('http://'+srv.host)
    tab.click('#first')
    tab.wait_for_function("document.querySelector('#status').textContent==='complete'",timeout=90000)
    tab.click('#trend')
    tab.click('g[data-n="4"]')
    assert 'Trial #4' in tab.inner_text('#inspect')
    tab.click('#tree')
    tab.select_option('#filter','reject')
    assert tab.locator('#journal tr').count()==4
    tab.click('#new')
    tab.select_option('#method',index=1)
    tab.click('#night')
    assert tab.locator('[name=trials]').input_value()=='301'
    tab.click('#close')
    tab.set_viewport_size({'width':390,'height':850})
    assert tab.evaluate('document.body.scrollWidth')<=390
    assert not errors,errors
    tab.screenshot(path='mobile.png')
    b.close()
    srv.shutdown()
