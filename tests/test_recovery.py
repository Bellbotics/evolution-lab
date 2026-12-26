"""Trial integrity across interruptions and provider faults."""
import json
import sys
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import engine as lab
import uploads

class Recovery(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr,lab,'HOME',lab.HOME)
        lab.HOME=Path(tmp.name)
        lab.setup()
        provider=patch.object(lab,'ready',return_value=dict(docker=True,models=['test']))
        provider.start()
        self.addCleanup(provider.stop)

    def wait(self,uid):
        end=time.monotonic()+30
        while lab.ACTIVE and time.monotonic()<end: time.sleep(.025)
        self.assertIsNone(lab.ACTIVE)
        return lab.state(uid)

    def test_invalid_source(self):
        for code in ['def solve(rows):\n return +','def solve(rows):\n import math','def solve(rows):\n return 1\nx=2']:
            with self.assertRaises(ValueError): uploads.source(code)

    def test_malformed_responses(self):
        with patch.object(lab,'local',return_value={'response':'broken'}),patch.object(lab,'evaluate',return_value=dict(ms=5,peak=2)):
            u=lab.launch(dict(task='totals',models=['test'],trials=4))
            s=self.wait(u)
            self.assertEqual(s['run']['status'],'failed')
            self.assertFalse(s['run']['hold'])
            self.assertIn('Invalid model response',s['trials'][-1]['note'])

    def test_reconnect_ollama(self):
        answer=json.dumps(dict(code='def solve(rows): return {}'))
        with patch.object(lab,'local',side_effect=[ConnectionRefusedError(),{'response':answer}]),patch.object(lab,'evaluate',return_value=dict(ms=5,peak=2)):
            u=lab.launch(dict(task='totals',models=['test'],trials=2))
            s=self.wait(u)
            self.assertEqual(s['run']['status'],'paused')
            self.assertEqual(len(s['trials']),1)
            self.assertIn('Ollama',s['run']['phase'])
            lab.launch({},u)
            resumed=self.wait(u)
            self.assertEqual(resumed['run']['status'],'complete')
            self.assertEqual(resumed['trials'][0],s['trials'][0])

    def test_worker_disappeared(self):
        with patch.object(lab.subprocess,'Popen',side_effect=FileNotFoundError()):
            u=lab.launch(dict(task='totals',models=['test'],trials=2))
            s=self.wait(u)
            self.assertEqual(s['run']['status'],'paused')
            self.assertIn('Docker',s['run']['phase'])
            self.assertFalse(s['trials'])

    def test_process_restart(self):
        # Abrupt exit after the second durable trial, using only bundled code.
        child="""import engine as lab, os, time, sys
from pathlib import Path
lab.HOME=Path(sys.argv[1])
original=lab.store
def stop_after_two(uid,t,best,elapsed):
    original(uid,t,best,elapsed)
    if t['n']==1: os._exit(33)
lab.store=stop_after_two
lab.launch(dict(task='totals',rows=1000,trials=7))
while lab.ACTIVE: time.sleep(.03)
"""
        p=subprocess.run([sys.executable,'-c',child,str(lab.HOME)],cwd=lab.ROOT,timeout=25)
        self.assertEqual(p.returncode,33)
        lab.setup()
        s=lab.state()
        self.assertEqual(s['run']['status'],'interrupted')
        self.assertEqual(len(s['trials']),2)
        u=lab.launch({},s['run']['id'])
        r=self.wait(u)
        self.assertEqual(r['run']['status'],'complete')
        self.assertEqual([t['n'] for t in r['trials']],list(range(7)))
        self.assertEqual(r['trials'][:2],s['trials'])
        self.assertEqual(lab.state(u,2)['trials'],r['trials'][2:])
        self.assertFalse(lab.state(u,7)['trials'])
