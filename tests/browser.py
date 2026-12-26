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
    tab.get_by_text("complete",exact=True).wait_for(timeout=90000)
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
    tab.set_viewport_size({'width':1350,'height':960})
    tab.click('#upload')
    tab.click('#sample')
    tab.get_by_text('Loaded refunds.py',exact=False).wait_for(timeout=10000)
    tab.click('#save')
    tab.locator('#options').wait_for(state='visible')
    assert tab.locator('[name=trials]').input_value()=='2'
    tab.select_option('[name=weight]','100')
    tab.click('#launch')
    tab.get_by_role('heading',name='Net sales by store',exact=True).wait_for()
    tab.get_by_text('complete',exact=True).wait_for(timeout=90000)
    assert tab.locator('#journal tr').count()==2
    assert tab.locator('#draft').is_visible()
    assert 'one_pass' not in tab.inner_text('#comparison')
    tab.click('#draft')
    assert tab.locator('#publish').is_visible()
    tab.click('#cancelPR')
    tab.click('#upload')
    tab.fill('#projectName','CSV upload')
    tab.set_input_files('#original','examples/refunds.py')
    tab.set_input_files('#alternate','examples/one_pass.py')
    tab.fill('#rules','Include valid refunds.')
    tab.set_input_files('#search','examples/refunds.csv')
    tab.set_input_files('#holdout','examples/check.csv')
    tab.fill('#searchExpected','{"A":375,"B":700,"C":0}')
    tab.fill('#holdoutExpected','{"D":-20,"E":0,"F":0}')
    tab.click('#save')
    tab.locator('#options').wait_for(state='visible')
    tab.click('#launch')
    tab.get_by_role('heading',name='CSV upload',exact=True).wait_for()
    tab.get_by_text('complete',exact=True).wait_for(timeout=90000)
    assert '2 / 2' in tab.inner_text('#kpis')
    assert not errors,errors
    tab.screenshot(path='mobile.png')
    b.close()
    srv.shutdown()
