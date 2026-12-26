import base64, json, unittest, tempfile, time
from unittest.mock import patch
from pathlib import Path
import engine as e
import uploads, publish

def fixture():
    f=e.ROOT/'examples'
    return dict(name='Store refunds',source=(f/'refunds.py').read_text(),
        rules='Count refunds',alternative=(f/'one_pass.py').read_text(),
        format='suite',suite=(f/'cases.json').read_text())

class Custom(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(setattr,e,'HOME',e.HOME)
        e.HOME=Path(temp.name)
        e.setup()
        self.task=e.save_project(fixture())

    def test_project(self):
        self.assertEqual(e.state()['custom'][self.task]['rows'],1200)
        self.assertEqual(len(e.project(self.task)['cases']['holdout'][0]['rows']),1603)
        self.assertNotIn('shop29',json.dumps(e.state()))

    def test_name_guidance(self):
        with self.assertRaisesRegex(ValueError, 'A-Z'):
            uploads.parse(dict(fixture(), name='Returns – Montréal'))
        self.assertEqual(uploads.parse(dict(fixture(), name='Returns - Montreal'))['name'], 'Returns - Montreal')

    def test_csv(self):
        data=uploads.rows((e.ROOT/'examples/refunds.csv').read_text(),'csv')
        self.assertEqual(data[2],dict(store='A',amount=-125,valid=True))
        self.assertIs(data[3]['valid'],False)
        with self.assertRaises(ValueError): uploads.rows('a,a\n1,2','csv')

    def test_overlap(self):
        obj=fixture()
        obj['suite']='{"search":[{"rows":[1],"expected":1}],"holdout":[{"rows":[1],"expected":1}]}'
        with self.assertRaisesRegex(ValueError,'different'): uploads.parse(obj)

    def test_docker_required(self):
        with patch.object(e,'ready',return_value={'docker':False,'models':[]}):
            with self.assertRaisesRegex(ValueError,'docker build -t bellbotics-evolution:3 worker'):
                e.launch(dict(task=self.task))
        with self.assertRaises(ValueError):e.evaluate(self.task,fixture()['source'],100,42,1,False)

    def test_unavailable_model(self):
        with patch.object(e,'ready',return_value=dict(docker=True,models=[])):
            with self.assertRaisesRegex(ValueError,'ollama list'):
                e.launch(dict(task=self.task,models=['missing']))

    def test_prompt(self):
        resp={'response':json.dumps(dict(code=fixture()['alternative']))}
        with patch.object(e,'local',return_value=resp) as fn:
            e.generate('a',self.task,'sample',[],600,1,42,30)
            prompt=fn.call_args.args[1]['prompt']
            self.assertIn('time (30%)',prompt)
            self.assertIn('allocations (70%)',prompt)
            self.assertNotIn('shop29',prompt)
            self.assertIn('Count refunds',prompt)

    def trial(self,weight=100):
        def bench(task,src,n,seed,repeats,ai,timeout,group):
            self.assertTrue(ai)
            first=src==fixture()['source']
            return dict(ms=10 if first else 4,peak=100 if first else 150)
        with patch.object(e,'ready',return_value=dict(docker=True,models=[])),patch.object(e,'evaluate',bench):
            uid=e.launch(dict(task=self.task,weight=weight))
            for _ in range(300):
                if not e.ACTIVE:break
                time.sleep(.01)
            self.assertEqual(e.state(uid)['run']['status'],'complete')
            self.assertEqual(e.state(uid)['run']['config']['trials'],2)
            return uid

    def test_weights(self):
        self.assertEqual(e.state(self.trial(0))['run']['best'],0)
        self.assertEqual(e.state(self.trial(100))['run']['best'],1)

    def test_pr(self):
        uid=self.trial()
        repo='user/demo'
        form=dict(repo=repo,file='src/file.py',confirm=repo+'/src/file.py',trial=1)
        data=dict(content=base64.b64encode(fixture()['source'].encode()).decode(),encoding='base64',type='file',sha='original')
        api=[dict(full_name=repo,default_branch='main'),dict(sha='head'),data,{}, {},dict(html_url='url')]
        with patch.object(publish,'github',side_effect=api) as gh:
            self.assertEqual(publish.publish(uid,form),dict(url='url'))
            self.assertTrue(gh.call_args.args[2]['draft'])
            self.assertNotIn('shop29',str(gh.call_args_list))
            self.assertNotEqual(gh.call_args_list[4].args[2]['branch'],'main')
        with patch.object(publish,'github',side_effect=api[:2]+[{**data,'content':'YQ=='}]) as gh:
            with self.assertRaisesRegex(ValueError,'differs'): publish.publish(uid,form)
            self.assertEqual(gh.call_count,3)
        with patch.object(publish,'github') as gh:
            with self.assertRaises(ValueError):publish.publish(uid,{**form,'confirm':'wrong'})
            gh.assert_not_called()
