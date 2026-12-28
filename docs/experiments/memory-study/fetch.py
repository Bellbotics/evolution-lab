import json,subprocess,zipfile,concurrent.futures,pathlib
def fetch(kv):
 k,v=kv
 d=pathlib.Path(k);d.mkdir(exist_ok=True)
 f=d/'source.zip'
 if not f.exists():subprocess.run(['curl','--retry','2','-fsSL','https://codeload.github.com/'+v['repo']+'/zip/'+v['sha'],'-o',f],check=True)
 with zipfile.ZipFile(f) as z:
  prefix=z.namelist()[0]+v['module']
  for name in z.namelist():
   if not name.startswith(prefix) or name.endswith('/'):continue
   part=name[len(prefix):]
   if k=='barcode' and part.startswith('src/test/resources/'):continue
   p=d/'original'/part
   assert '..' not in p.parts and not p.is_absolute()
   p.parent.mkdir(parents=True,exist_ok=True)
   p.write_bytes(z.read(name))
 print(k,flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,json.load(open('sources.json')).items()))
