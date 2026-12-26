import json, subprocess, tempfile, threading, time, unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import engine as e
from worker.run import validate

class Lab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        orig=e.HOME
        self.addCleanup(setattr,e,'HOME',orig)
        e.HOME=Path(tmp.name)
        e.setup()
    def wait(self,uid):
        deadline=time.time()+25
        while e.ACTIVE and time.time()<deadline: time.sleep(.03)
        self.assertIsNone(e.ACTIVE)
        return e.state(uid)
    def test_all_tasks(self):
        for task in e.SPECS:
            self.assertEqual(len(list(e.variants(task))),16)
            self.assertEqual(e.baseline(task),e.SHIPPED[task])
            m=e.evaluate(task,e.baseline(task),1000,1,2,False)
            self.assertGreater(m['ms'],0)
    def test_invalid(self):
        with self.assertRaisesRegex(ValueError,'Incorrect'):
            e.evaluate('totals',list(e.variants('totals'))[-1],200,3,2,False)
    def test_boundary(self):
        for code in ['import os','def solve(rows): return rows.__class__','def solve(rows):\n import os']:
            with self.assertRaises(ValueError): validate(code)
        with self.assertRaisesRegex(ValueError,'Host execution'):
            e.evaluate('totals','def solve(rows): return {}',100,42,1,False)
    def test_fail_closed(self):
        with patch.object(e,'ready',return_value={'docker':False,'models':['x']}):
            with self.assertRaises(ValueError): e.launch(dict(task='windows',models=['x']))
    def test_control_limits(self):
        for x in [dict(rows=0),dict(trials=18),dict(minutes=721),dict(tokens=1)]:
            with self.assertRaises(ValueError): e.config(dict(task='totals',**x))
    def test_offline_and_memory(self):
        u=e.launch(dict(task='totals',trials=17,rows=2500,repeats=2))
        s=self.wait(u)
        self.assertEqual(s['run']['status'],'complete')
        self.assertEqual(sum(t['decision']=='reject' for t in s['trials']),4)
        e.setup()
        self.assertTrue(e.memories('totals'))
        self.assertFalse(e.memories('windows'))
        self.assertTrue(s['run']['best'])
        subprocess.run(['git','apply','--check','-'],cwd=e.ROOT,input=e.review(u),text=True,check=True)
    def test_pause_resume(self):
        u=e.launch(dict(task='frequency',trials=5,rows=1500))
        e.STOP.set()
        self.assertEqual(self.wait(u)['run']['status'],'paused')
        e.launch({},u)
        self.assertEqual(len(self.wait(u)['trials']),5)
    def test_generator(self):
        raw=dict(response=json.dumps(dict(code='def solve(rows): return rows',idea='test')),eval_count=20)
        with patch.object(e,'local',return_value=raw) as mock:
            self.assertEqual(e.generate('m','totals','',[],146,10,8)[2],20)
            self.assertEqual(mock.call_args.args[1]['options']['num_predict'],146)
    def test_competition(self):
        def gen(model,task,parent,memory,*a):
            return ('def solve(rows): return '+str(len(memory))+'\n','test',20)
        def evaluate(task,src,n,seed,repeats,ai,timeout):
            self.assertTrue(ai)
            return dict(peak=100,ms=10 if src==e.baseline(task) else 5,samples=[5])
        with patch.object(e,'ready',return_value=dict(docker=True,models=['a','b'])),patch.object(e,'generate',gen),patch.object(e,'evaluate',evaluate):
            u=e.launch(dict(task='totals',models=['a','b'],trials=5))
            s=self.wait(u)
            self.assertEqual([t['model'] for t in s['trials']],['baseline','a','b','a','b'])
            self.assertEqual(s['run']['status'],'complete')
    def test_http(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        server.host='127.0.0.1:'+str(server.server_port)
        url='http://'+server.host
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            self.assertIn(app.TOKEN.encode(),urlopen(url).read())
            with self.assertRaises(HTTPError): urlopen(Request(url+'/start',b'{}'))
            req=Request(url+'/start',b'{"task":"windows","trials":2,"rows":300}',{'X-Lab':app.TOKEN,'Origin':url})
            u=json.load(urlopen(req))['id']
            self.wait(u)
            self.assertEqual(json.load(urlopen(url+'/export?id='+u))['run']['status'],'complete')
        finally:
            server.shutdown()
            server.server_close()
if __name__=='__main__': unittest.main()
