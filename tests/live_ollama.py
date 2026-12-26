"""Opt-in browser smoke test. Requires the Docker worker and a local Ollama model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,threading
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app,engine

with TemporaryDirectory() as tmp,sync_playwright() as p:
    engine.HOME=Path(tmp)
    engine.setup()
    srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.getenv('QA_CHROME'))
    tab=browser.new_page()
    tab.set_default_timeout(15000)
    tab.goto('http://'+srv.host)
    tab.click('#upload')
    tab.click('#sample')
    tab.get_by_text('Loaded refunds.py',exact=False).wait_for()
    tab.click('#save')
    tab.locator('#options').wait_for(state='visible')
    tab.select_option('#method',index=1)
    model=os.environ.get('QA_MODEL','qwen2.5-coder:1.5b')
    tab.locator('#models input').first.wait_for()
    for option in tab.locator('#models input').all():
        option.set_checked(option.get_attribute('value')==model)
    assert tab.locator('#models input:checked').count()==1
    tab.fill('[name=trials]','5')
    tab.fill('[name=minutes]','10')
    tab.select_option('[name=weight]','100')
    tab.click('#launch')
    tab.locator('#options').wait_for(state='hidden')
    tab.get_by_text('running',exact=True).wait_for()
    tab.get_by_text('running',exact=True).wait_for(state='hidden',timeout=660000)
    state=engine.state()
    print('Live Ollama run',state['run']['status'],state['run']['phase'])
    for trial in state['trials']:
        print(trial['n'],trial['model'],trial['decision'],trial['note'],trial['tokens'])
    print('Winning trial',state['run']['best'],'Holdout',state['run']['hold'])
    assert state['run']['status']=='complete' and state['run']['hold']
    assert any(t['model']==model and t['metrics'] for t in state['trials'])
    assert tab.locator('#race').is_visible()
    browser.close()
    srv.shutdown()
