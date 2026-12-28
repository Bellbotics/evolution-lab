import json,time,sys,subprocess,statistics as st,math,hashlib,os,http.client
from contextlib import contextmanager,ExitStack
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from enterprise import autonomy,benchmark
from enterprise.probe import replay
def save(name,obj):Path(name+'.json').write_text(json.dumps(obj,indent=1))
def load(name):return json.loads(Path(name+'.json').read_text())
from fixture import cases,fixture
@contextmanager
def server(tag,port,n):
 sql=Path('data'+str(n)+'.sql').resolve();sql.write_text(fixture(n))
 log=Path(f'{tag}-{port}.log')
 jar=next(Path(tag+'/target').glob('*.jar'))
 p=subprocess.Popen(['taskset','-c','2,3','java','-XX:ActiveProcessorCount=2','-Xmx640m','-XX:TieredStopAtLevel=1','-jar',str(jar),'--server.address=127.0.0.1',f'--server.port={port}','--spring.profiles.active=hsqldb,jdbc','--spring.jpa.hibernate.ddl-auto=none','--spring.sql.init.mode=always','--spring.sql.init.data-locations='+sql.as_uri(),'--spring.jpa.show-sql=false'],stdout=log.open('w'),stderr=subprocess.STDOUT)
 try:
  for i in range(400):
   if 'Started PetClinicApplication' in log.read_text():
    assert 'jdbc' in log.read_text() and 'hsqldb' in log.read_text()
    break
   assert p.poll() is None,log
   time.sleep(.1)
  else:raise TimeoutError
  yield port
 finally:p.terminate();p.wait(timeout=20)
def run(port,rows,expected,clients=6):
 replay.config={'port':port}
 with ThreadPoolExecutor(clients) as pool:rs=list(pool.map(replay.request,rows))
 for c,r in zip(rows,rs,strict=True):
  assert r['status']==200 and r['mime']=='application/json',(c,r)
  sig=[r['status'],r['mime'],r['valueSha256']]
  assert expected.setdefault(c['path'],sig)==sig,('response mismatch',c)
 return [r['ms'] for r in rs]
def dist(rows,ms):
 x=defaultdict(list)
 for c,t in zip(rows,ms):x[c['family']].append(t)
 return {k:round(st.median(v),3) for k,v in x.items()}
def discover():
 with server('baseline',8080,160) as port:
  ref={};rows=cases(160)
  run(port,rows,ref,1)
  for i in range(2):run(port,autonomy.schedule(rows,{},220+i),ref)
  batch=autonomy.schedule(rows,{},223)
  costs=dist(batch,run(port,batch,ref));print(costs,flush=True)
  save('costs',costs);save('discovery',ref)
if __name__=='__main__' and sys.argv[1]=='discover':discover()
def compare(tag):
 costs=load('costs')
 rows=cases(320)
 ref=load("holdout");raw=[]
 with ExitStack() as stack:
  for i,build in enumerate(['baseline','baseline' if tag=='control' else tag]):
   port=stack.enter_context(server(build,8080+i,320))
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
def writes(port,n):
 result=[]
 def request(method,path,body=None):
  c=http.client.HTTPConnection('127.0.0.1',port,timeout=6)
  c.request(method,'/petclinic/api/'+path,json.dumps(body) if body is not None else None,{'Content-Type':'application/json'})
  r=c.getresponse();raw=r.read();c.close()
  val=json.loads(raw) if raw else None
  if r.status>=400 and isinstance(val,dict):val.pop('timestamp',None)
  result.append([method,path,r.status,r.getheader('Content-Type'),replay.compact(val)['valueSha256']])
  return r.status,val
 assert request('GET','owners/999999')[0]==404
 owner=dict(firstName='Taylor',lastName='Morgan',address='Demo Lane',city='Madison',telephone='5551234567')
 status,created=request('POST','owners',owner)
 assert status==201,(status,created)
 path='owners/'+str(created['id'])
 assert request('GET',path)[1]['city']=='Madison'
 owner['city']='London'
 assert request('PUT',path,owner)[0] in (200,204)
 assert request('GET',path)[1]['city']=='London'
 assert request('DELETE',path)[0] in (200,204)
 assert request('GET',path)[0]==404
 return result
def verify(tag,n):
 key='discovery' if n==160 else 'holdout'
 with server(tag,8080,n) as port:
  ref=load(key) if tag!='baseline' or Path(key+'.json').exists() else {}
  rows=cases(n);run(port,rows,ref,1)
  assert set(ref)=={c['path'] for c in rows}
  for j in range(2):run(port,autonomy.schedule(rows,load('costs'),700+j),ref)
  sig=writes(port,n)
  w='writes'+str(n)
  if tag=='baseline' and not Path(w+'.json').exists():save(w,sig)
  assert sig==load(w),'write/read response mismatch'
  if tag=='baseline' and not Path(key+'.json').exists():save(key,ref)
  assert ref==load(key)
  print(tag,n,len(rows),'GETs, 224 concurrent checks and',len(sig),'write/read checks passed',flush=True)
if __name__=='__main__' and sys.argv[1]=='compare':
 if sys.argv[2]!='control':assert load('control-stats')['stable']
 compare(sys.argv[2])
if __name__=='__main__' and sys.argv[1]=='verify':verify(sys.argv[2],int(sys.argv[3]))
