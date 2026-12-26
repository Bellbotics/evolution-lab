"""Exercise a first session on WebKit without Docker, Ollama or user data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading, json, sys
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app, engine
with TemporaryDirectory() as tmp, sync_playwright() as pw:
    engine.HOME=Path(tmp)
    engine.setup()
    srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    b=pw.webkit.launch()
    tab=b.new_page(viewport=dict(width=1280,height=800))
    errors=[]
    tab.on('pageerror',lambda ex:errors.append(str(ex)))
    tab.goto('http://'+srv.host)
    tab.click('#first')
    tab.click('#pause')
    tab.get_by_text('paused',exact=True).wait_for(timeout=90000)
    tab.reload()
    tab.click('#resume')
    tab.get_by_text('complete',exact=True).wait_for(timeout=120000)
    expect(tab.locator('#journal tr')).to_have_count(17)
    tab.click('#trend')
    tab.click('g[data-n="5"]')
    expect(tab.locator('#inspect')).to_contain_text('Incorrect result')
    tab.click('#tree')
    tab.click('#champ')
    tab.select_option('#filter','reject')
    expect(tab.locator('#journal tr')).to_have_count(4)
    with tab.expect_download() as result:tab.click('#export')
    assert len(json.loads(result.value.path().read_text())['trials'])==17
    tab.click('#upload')
    tab.click('#sample')
    expect(tab.locator('#loaded')).to_contain_text('Loaded refunds')
    tab.click('#save')
    expect(tab.locator('#options')).to_be_visible()
    print('WebKit: run, pause, reload, resume, chart, filters, export and sample configuration passed')
    assert not errors,errors
    b.close()
    srv.shutdown()
    srv.server_close()
