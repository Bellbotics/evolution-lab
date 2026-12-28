import json,time,sys,subprocess,statistics as st,math,hashlib,os,http.client
from contextlib import contextmanager,ExitStack
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from enterprise import autonomy,benchmark
from enterprise.probe import replay
def save(name,obj):Path(name+'.json').write_text(json.dumps(obj,indent=1))
def load(name):return json.loads(Path(name+'.json').read_text())
def fixture(n):
 return f"""
INSERT INTO category(name) SELECT 'Dept '||X FROM SYSTEM_RANGE(1,12);
INSERT INTO supplier(name,contact_email,phone,address) SELECT 'Supply '||X,'s'||X||'@example.test','000','Site '||X FROM SYSTEM_RANGE(1,20);
INSERT INTO warehouse(name,code,address) SELECT 'Hub '||X,'H'||X,'Dock '||X FROM SYSTEM_RANGE(1,8);
INSERT INTO product(name,sku,quantity,price,category_id,supplier_id) SELECT 'Part '||X,'SKU'||X,MOD(X,50),X*1.25,1+MOD(X,12),1+MOD(X,20) FROM SYSTEM_RANGE(1,{n});
INSERT INTO inventory_item(product_id,warehouse_id,quantity_on_hand,quantity_reserved) SELECT X,1+MOD(X,8),MOD(X,50),MOD(X,3) FROM SYSTEM_RANGE(1,{n});
INSERT INTO stock_movement(inventory_item_id,delta,reason,"TIMESTAMP") SELECT X,1,'RECEIPT',TIMESTAMP '2025-01-01 12:00:00' FROM SYSTEM_RANGE(1,{n});
"""
@contextmanager
def server(tag,port,n):
 sql=Path('data'+str(n)+'.sql').resolve();sql.write_text(fixture(n))
 log=Path(f'{tag}-{port}.log')
 jar=next(Path(tag+'/target').glob('*.jar'))
 p=subprocess.Popen(['taskset','-c','2,3','java','-XX:ActiveProcessorCount=2','-Xmx640m','-XX:TieredStopAtLevel=1','-jar',str(jar),'--server.address=127.0.0.1',f'--server.port={port}','--spring.datasource.url=jdbc:h2:mem:run;DB_CLOSE_DELAY=-1','--spring.jpa.hibernate.ddl-auto=create-drop','--spring.jpa.defer-datasource-initialization=true','--spring.sql.init.data-locations='+sql.as_uri(),'--spring.jpa.show-sql=false','--spring.h2.console.enabled=false'],stdout=log.open('w'),stderr=subprocess.STDOUT)
 try:
  for i in range(400):
   if 'Started InventorySystemApplication' in log.read_text():break
   assert p.poll() is None,log
   time.sleep(.1)
  else:raise TimeoutError
  yield port
 finally:p.terminate();p.wait(timeout=20)
def cases(n):
 groups={'items':['inventory-items'],'movements':['movements'],'reports':['reports/low-stock?threshold='+str(x) for x in ([1,5,30] if n==160 else [0,7,18,51])],'products':['products?page=0&size=20','products?query=Part&page=2&size=25','products?page=100&size=10'],'lookup':['inventory-items/'+str(x) for x in [1,n//2,n]],'categories':['categories'],'suppliers':['suppliers'],'warehouses':['warehouses']}
 return [dict(family=g,path='/api/'+x,status=200,compact=True,load=True,protect=g=='lookup' and x.endswith('/1')) for g,paths in groups.items() for x in paths]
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
 ref={};raw=[]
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
 def request(route,body=None):
  conn=http.client.HTTPConnection('127.0.0.1',port,timeout=6)
  conn.request('POST' if body!=None else 'GET','/api/'+route,json.dumps(body) if body!=None else None,{'Content-Type':'application/json'})
  r=conn.getresponse();raw=r.read();conn.close()
  assert r.status in ([401,403] if route.startswith('inventory/') else [200,201]),(route,r.status,raw[:100])
  val=json.loads(raw) if raw else None
  if isinstance(val,dict) and r.status>=400:val.pop('timestamp',None)
  result.append([route,r.status,r.getheader('Content-Type'),hashlib.sha256(json.dumps(val,sort_keys=True).encode()).hexdigest()])
  return val
 request('inventory/1/adjust',{'delta':1,'reason':'TEST'})
 cat=request('categories',{'name':'Office'})
 sup=request('suppliers',{'name':'Demo','contactEmail':'demo@example.test','phone':'1','address':'Dock'})
 wh=request('warehouses',{'name':'Overflow','code':'X','address':'Dock'})
 product=request('products',dict(name='Demo product',sku='D001',quantity=25,price=12.5,categoryId=cat['id'],supplierId=sup['id']))
 it=request('inventory-items',dict(productId=product['id'],warehouseId=wh['id']))
 assert request('inventory-items/'+str(it['id']))==it
 for path in ['categories','suppliers','warehouses','products?query=Demo','inventory-items','reports/low-stock?threshold=1','movements']:
  request(path)
 return result
def verify(tag,n):
 with server(tag,8080,n) as port:
  ref=load('discovery') if n==160 else load('control-oracle')
  run(port,cases(n),ref,1)
  for i in range(2):run(port,autonomy.schedule(cases(n),load('costs'),700+i),ref)
  sig=writes(port,n)
  if tag=='baseline':save('writes'+str(n),sig)
  else:assert sig==load('writes'+str(n)),'write or subsequent read mismatch'
  print(tag,n,'passed',len(sig),flush=True)
if __name__=='__main__' and sys.argv[1]=='compare':
 if sys.argv[2]!='control':assert load('control-stats')['stable']
 compare(sys.argv[2])
if __name__=='__main__' and sys.argv[1]=='verify':verify(sys.argv[2],int(sys.argv[3]))
