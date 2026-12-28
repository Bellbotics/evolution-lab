"""Validate one submission against its exact original and seal it before testing."""
import hashlib,subprocess,json,sys,tempfile,shutil
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def files(d):
 return {str(p.relative_to(d)):sha(p.read_bytes()) for p in d.rglob('*') if p.is_file()}
k,s=sys.argv[1:]
original=Path(k,'original')
d=Path(k,s)
assigned=json.load(open('assignment.json'))[k]['sessions'][s]
a=files(original);b=files(d)
assert b.pop('BRIEF.txt')==assigned[2]
changes=sorted(f for f in set(a)|set(b) if a.get(f)!=b.get(f))
assert all(f.startswith('src/' if k=='diff' else 'src/main/java/') and f.endswith('.java') for f in changes)
r=dict(files=changes,decision='submit' if changes else 'abstain')
if changes:
 raw=subprocess.run(['git','diff','--no-index','--no-prefix','original/src',s+'/src'],cwd=k,capture_output=True)
 assert raw.returncode==1
 patch=raw.stdout.replace(b'original/src/',b'a/src/').replace((s+'/src/').encode(),b'b/src/')
 target=Path(k,s+'.patch')
 target.write_bytes(patch)
 r['patch']=sha(patch)
 with tempfile.TemporaryDirectory() as tmp:
  shutil.copytree(original,tmp,dirs_exist_ok=True)
  subprocess.run(['git','apply','--whitespace=nowarn',target.resolve()],cwd=tmp,check=True)
  assert files(Path(tmp))==b
Path(k,s+'.decision').write_text(json.dumps(r,indent=1)+'\n')
print(k,s,r)
