import json,subprocess,sys,os
from pathlib import Path
from audit import audit,load
k=sys.argv[1]
plan=load('assignment')[k]
os.environ['TZ']='UTC'
os.chdir(k)
def run(*args):
 return subprocess.run(['taskset','-c','0,1',sys.executable,'../trial.py',*args],check=True)
assert load('control-oracle')==load('holdout')
audit('control')
for s in plan['order']:
 if json.loads(Path(s+'.decision').read_text())['decision']=='abstain':continue
 j=json.loads(Path(s+'.test').read_text())
 if not j['compiled']:continue
 try:
  for n in ['103','157']:run('verify',s,n)
  Path(s+'.verified').write_text('matched\n')
 except subprocess.CalledProcessError:
  Path(s+'.verified').write_text('failed\n')
  continue
 if not j['eligible'] or not load('control-stats')['stable']:continue
 run('compare',s,'baseline',s)
 assert load(s+'-oracle')==load('holdout')
 print(audit(s),flush=True)
