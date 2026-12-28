import json,time,sys,subprocess,statistics as st,math,hashlib,os,base64,io
from contextlib import contextmanager,ExitStack
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from PIL import Image
from enterprise import autonomy,benchmark
from enterprise.probe import replay
from fixture import cases

def save(name,obj):Path(name+'.json').write_text(json.dumps(obj,indent=1))
def load(name):return json.loads(Path(name+'.json').read_text())

@contextmanager
def server(tag,port,n):
 log=Path(f'{tag}-{port}.log')
 p=subprocess.Popen(['taskset','-c','2,3','java','-XX:ActiveProcessorCount=2','-Xmx640m','-XX:TieredStopAtLevel=1','-cp',f'adapter:{tag}/classes','Bridge',str(port),'inputs'+str(n)],stdout=log.open('w'),stderr=subprocess.STDOUT)
 try:
  for i in range(400):
   if 'READY' in log.read_text():break
   assert p.poll() is None,log
   time.sleep(.05)
  else:raise TimeoutError
  yield port,p.pid
 finally:p.terminate();p.wait(timeout=20)

def signature(c,r):
 assert r['status']==200 and r['mime']=='application/json',(c,r['status'])
 b=base64.b64decode(r['value'],validate=True)
 if c['family']=='decode':pixels=b
 else:
  with Image.open(io.BytesIO(b)) as im:im.verify()
  with Image.open(io.BytesIO(b)) as im:pixels=im.convert('RGBA').tobytes()
 return [len(b),hashlib.sha256(pixels).hexdigest(),None if c['family']=='decode' else b[:33].hex()]

def run(port,rows,expected,clients=6,n=None):
 replay.config={'port':port}
 with ThreadPoolExecutor(clients) as pool:rs=list(pool.map(replay.request,rows))
 for c,r in zip(rows,rs,strict=True):
  sig=signature(c,r)
  if n:
   with Image.open('inputs'+str(n)+c['path']) as im:
    assert sig[1]==hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest(),c
  assert expected.setdefault(c['path'],sig)==sig,('response mismatch',c,sig,expected[c['path']])
 return [r['ms'] for r in rs]

def cpu(pid):return sum(map(int,Path(f'/proc/{pid}/stat').read_text().split()[13:15]))/os.sysconf('SC_CLK_TCK')

def verify(tag,n):
 rows=cases(n)
 key='discovery' if n==103 else 'holdout'
 ref=load(key) if tag!='baseline' or Path(key+'.json').exists() else {}
 with server(tag,8080,n) as (port,pid):
  run(port,rows,ref,1,n)
  for j in range(2):run(port,autonomy.schedule(rows,{},220+j),ref)
  batch=autonomy.schedule(rows,{},223)
  a=cpu(pid);start=time.monotonic()
  times=run(port,batch,ref)
  wall=time.monotonic()-start
  d=defaultdict(list)
  for c,t in zip(batch,times):d[c['family']].append(t)
  costs={k:round(st.median(v),3) for k,v in d.items()}
  print(tag,n,len(ref),costs,'cores',round((cpu(pid)-a)/wall,2),flush=True)
  if not Path(key+'.json').exists():
   assert tag=='baseline'
   save(key,ref)
   if n==103:save('costs',costs)
  assert ref==load(key) and len(ref)==len(rows)
def compare(tag):
 costs=load('costs')
 rows=cases(157)
 ref=load("holdout");raw=[]
 with ExitStack() as stack:
  for i,build in enumerate(['baseline','baseline' if tag=='control' else tag]):
   port,pid=stack.enter_context(server(build,8080+i,157))
   run(port,rows,ref,1)
   for j in range(3):run(port,autonomy.schedule(rows,costs,930+j),ref)
  save(tag+'-oracle',ref)
  def measure(flag,schedule):
   ts=run(8080+int(flag),schedule,ref)
   paths=defaultdict(list)
   for c,t in zip(schedule,ts,strict=True):paths[c['path']].append(t)
   raw.append([flag,ts])
   def p95(x):return sorted(x)[math.ceil(.95*len(x))-1]
   return dict(samples=ts,passed=True,p95=p95(ts),profile={k:{'p95':p95(v)} for k,v in paths.items()})
  def record(blocks):
   save(tag+'-pairs',blocks);save(tag+'-samples',raw)
   print(tag,len(blocks),*[round(blocks[-1][k]['p95'],2) for k in ['parent','candidate']],flush=True)
  stats=benchmark.compare(rows,costs,measure,record,control=tag=='control')
  save(tag+'-stats',stats);print(stats,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='verify':verify(sys.argv[2],int(sys.argv[3]))
 elif sys.argv[1]=='compare':
  tag=sys.argv[2]
  if tag=='candidate':assert load('control-stats')['stable']
  assert not Path(tag+'-stats.json').exists()
  compare(tag)
