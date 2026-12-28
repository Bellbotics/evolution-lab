"""Check the distributed records without executing any submitted Java."""
from analyze import analyze,exact,load
from pathlib import Path
import hashlib,json
def check():
 for line in Path('freeze.sha256').read_text().splitlines():
  want,name=line.split('  ',1)
  assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==want,name
 assert exact([0,0])['p'] is None
 assert exact([1,1,1,1,1,1])['p']==1/64
 assert exact([2,2,2])['p']==1/8
 assert exact([1,-1])['p']==.75
 assert exact([-1,-1])['p']==1
 plan=load('assignment')
 assert len(plan)==5
 ids=set()
 for k,p in plan.items():
  assert sorted(p['order'])==sorted(p['sessions'])
  assert sorted((v[0],v[1]) for v in p['sessions'].values())==[('A',1),('A',2),('B',1),('B',2)]
  paths=load(k+'/paths')
  assert len(paths)==8 and all(len(b)==112 for b in paths)
  assert all(set(b)<=set(load(k+'/holdout')) for b in paths)
  for key,(arm,rep,want) in p['sessions'].items():
   ids.add(key)
   brief=Path('brief.txt').read_text()+p['operations']+' '+json.dumps(load(k+'/costs'))+'\n'
   if arm=='B':brief+=Path('memory.txt').read_text()
   assert hashlib.sha256(brief.encode()).hexdigest()==want
 assert len(ids)==20
 r=analyze()
 assert r==load('summary')
 print('Verified frozen manifest, 20 briefs, submitted patch digests, paired block outcomes and exact tests.')
if __name__=='__main__':check()
