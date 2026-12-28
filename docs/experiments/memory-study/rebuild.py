"""Materialize clean projects and reapply locked submissions in an empty run directory."""
import json,shutil,hashlib,zipfile,subprocess,sys
from pathlib import Path
def cmd(*args,**kw):subprocess.run(args,check=True,**kw)
def read(f):return json.loads(Path(f).read_text())
with zipfile.ZipFile('markdown/source.zip') as z:
 prefix=z.namelist()[0]+'commonmark-test-util/src/'
 for name in z.namelist():
  if name.startswith(prefix) and not name.endswith('/'):
   p=Path('markdown/util',name[len(prefix):])
   p.parent.mkdir(parents=True,exist_ok=True)
   p.write_bytes(z.read(name))
for k,plan in read('assignment.json').items():
 d=Path(k)
 shutil.copytree(d/'original',d/'baseline')
 for s in plan['sessions']:
  rec=read(d/(s+'.decision'))
  if rec['decision']=='abstain':continue
  patch=d/(s+'.patch')
  assert hashlib.sha256(patch.read_bytes()).hexdigest()==rec['patch']
  shutil.copytree(d/'original',d/s)
  cmd('git','apply','--whitespace=nowarn',patch.resolve(),cwd=d/s)
 if '--apply-only' in sys.argv:continue
 with (d/'baseline.log').open('w') as out:
  proc=subprocess.run(['bash','build.sh',k,'baseline'],stdout=out,stderr=subprocess.STDOUT)
 t=(d/'baseline.log').read_text()
 if proc.returncode and not (k=='markdown' and 'PathologicalTest:nestedBrackets' in t and '1 tests failed' in t):
  print(t[-1400:]);raise RuntimeError(k)
 cmd('java','-m','jdk.compiler/com.sun.tools.javac.Main','-cp','baseline/classes','-d','adapter','../Bridge.java','Operation.java',cwd=d)
 for s in plan['sessions']:cmd(sys.executable,'judge.py',k,s)
