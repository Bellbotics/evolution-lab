"""Run the real controller and dashboard against 300 simulated model trials."""
import os, sys, json, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app,engine as lab

def response(*args):
    # Vary an executable literal, since the controller rejects comment-only edits.
    code=f"""def solve(rows):
    totals={{}}
    size={args[-2]}
    for start in range(0,len(rows),size):
        for k,v,ok in rows[start:start+size]:
            if ok: totals[k]=totals.get(k,0)+v
    return totals
""" + '# synthetic fixture\n'*210
    return code,'Synthetic candidate',100

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    lab.HOME=Path(tmp)
    lab.setup()
    with patch.object(lab,'generate',response),patch.object(lab,'evaluate',return_value=dict(ms=1,peak=1234,samples=[1]*5)),patch.object(lab,'ready',return_value=dict(docker=True,models=['mock'])):
        uid=lab.launch(dict(task='totals',trials=301,models=['mock']))
        limit=time.monotonic()+90
        while lab.ACTIVE and time.monotonic()<limit: time.sleep(.05)
        assert lab.state(uid)['run']['status']=='complete'
    srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.getenv('QA_CHROME'),args=['--disable-gpu'])
    tab=browser.new_page()
    errors=[]
    tab.on('pageerror',lambda err: errors.append(str(err)))
    tab.goto('http://'+srv.host)
    tab.locator('#journal tr').first.wait_for()
    assert tab.locator('#journal tr').count()==301
    assert '17 / 17' in tab.inner_text('#caption')
    for _ in range(4): tab.click('#prev')
    tab.click('#trend')
    tab.click('#champ')
    assert tab.locator('g[data-n="0"]').is_visible()
    tab.click('#next')
    assert '2 / 17' in tab.inner_text('#caption')
    tab.select_option('#filter','keep')
    assert tab.locator('#journal tr').count()==300
    with tab.expect_download() as download: tab.click('#export')
    results=json.loads(Path(download.value.path()).read_text())
    assert len(results['trials'])==301
    tab.click('#upload')
    tab.fill('#projectName','Validation')
    tab.fill('#rules','Sum all rows.')
    tab.set_input_files('#original',dict(name='bad.py',mimeType='text/plain',buffer=b'def solve(rows):\n    return +'))
    tab.select_option('#format','suite')
    tab.set_input_files('#suite',str(lab.ROOT/'examples/cases.json'))
    tab.click('#save')
    tab.get_by_text('line 2:',exact=False).wait_for()
    tab.set_input_files('#original',str(lab.ROOT/'examples/refunds.py'))
    tab.click('#save')
    tab.locator('#options').wait_for(state='visible')
    assert 'Validation' in tab.locator('[name=task] option:checked').inner_text()
    assert not errors,errors
    print('301 trials, pagination, filters, export and invalid upload correction passed.')
    browser.close()
    srv.shutdown()
