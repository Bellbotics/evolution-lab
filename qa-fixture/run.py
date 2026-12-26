"""One-shot QA against a pinned, public synthetic example only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os, threading, json, sys
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path.cwd()))
import app, engine
live=sys.argv[1]=='pull'
def dataset(n,period):
    rows=[dict(store=str(i%45),valid=i%period==1,amount=i%30-12) for i in range(n)]
    expected={key: sum(x['amount'] for x in rows if x['valid'] and x['store']==key) for key in {x['store'] for x in rows}}
    return dict(rows=rows,expected=expected)
with TemporaryDirectory() as tmp, sync_playwright() as pw:
    engine.HOME=Path(tmp)
    engine.setup()
    srv=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
    srv.host='127.0.0.1:'+str(srv.server_port)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    b=(pw.chromium if live else pw.webkit).launch()
    tab=b.new_page(viewport=dict(width=1280,height=800))
    errors=[]
    tab.on('pageerror',lambda ex:errors.append(str(ex)))
    tab.goto('http://'+srv.host)
    if live:
        tab.click('#upload')
        tab.fill('#projectName','QA draft - synthetic refunds')
        tab.fill('#rules','Sum valid signed amounts by store. Preserve stores without valid rows.')
        tab.set_input_files('#original','examples/one_pass.py')
        tab.set_input_files('#alternate','qa-fixture/candidate.py')
        tab.select_option('#format','suite')
        suite=dict(search=[dataset(0,1),dataset(15000,23)],holdout=[dataset(8500,7)])
        tab.set_input_files('#suite',dict(name='cases.json',mimeType='application/json',buffer=json.dumps(suite).encode()))
        tab.click('#save')
        tab.select_option('[name=weight]','100')
        tab.fill('[name=repeats]','11')
        tab.click('#launch')
        tab.get_by_text('complete',exact=True).wait_for(timeout=120000)
        state=engine.state()
        print('Verified run',state['run']['id'],'holdout',state['run']['hold'],flush=True)
        assert state['run']['best']==1 and state['run']['hold']
        assert state['trials'][1]['src']==Path('qa-fixture/candidate.py').read_text()
        tab.click('#draft')
        repo='Bellbotics/evolution-lab'
        path='examples/one_pass.py'
        tab.fill('#repo',repo)
        tab.fill('#target',path)
        tab.fill('#confirmPath',repo+'/incorrect.py')
        tab.click('#send')
        expect(tab.locator('#prError')).to_contain_text('exact repository')
        print('Wrong target confirmation rejected.',flush=True)
        tab.fill('#confirmPath',repo+'/'+path)
        with tab.expect_response('**/pr?id=*',timeout=150000) as res:
            tab.click('#send')
        print('Submission',res.value.status,res.value.json(),flush=True)
        assert res.value.ok
        expect(tab.locator('#prError')).to_contain_text('Draft created')
    else:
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
        print('WebKit on macOS: run, pause, reload, resume, chart, filters, export and sample configuration passed')
    assert not errors,errors
    b.close()
    srv.shutdown()
