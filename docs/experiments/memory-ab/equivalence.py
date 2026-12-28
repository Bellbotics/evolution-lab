"""Compare source with only comments, local final and the field spelling normalized.
Compare compiled output with the same private field spelling normalized in javap text.
No edits are made to either build."""
from pathlib import Path
import subprocess,json,re,hashlib,sys
a,b=sys.argv[1:3]
def digest(s):return hashlib.sha256(s).hexdigest()
def dis(folder,name):
 data=subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-classpath',folder+'/classes','-p','-c','-s',name])
 return data.replace(b'unquotedValueDelimiters',b'attributeValueDelimiters')
def paths(folder,kind,suffix):return {str(p.relative_to(folder+'/'+kind)) for p in Path(folder+'/'+kind).rglob('*'+suffix)}
def norm(s):
 return '\n'.join(line for line in s.replace('unquotedValueDelimiters','attributeValueDelimiters').replace('final char c = val[pos];','char c = val[pos];').splitlines() if not line.lstrip().startswith('//'))
manifest={}
for kind,suffix in [('src/main/java','.java'),('classes','.class')]:
 files=paths(a,kind,suffix)
 assert files==paths(b,kind,suffix)
 diffs={}
 for key in sorted(files):
  x,y=[Path(folder,kind,key).read_bytes() for folder in (a,b)]
  if x==y:continue
  if suffix=='.java': xx,yy=[norm(s.decode()).encode() for s in (x,y)]
  else: xx,yy=[dis(folder,key[:-6].replace('/','.')) for folder in (a,b)]
  diffs[key]=dict(A=digest(x),B=digest(y),normalizedEqual=xx==yy,normalizedA=digest(xx),normalizedB=digest(yy))
 manifest[kind]=dict(count=len(files),identical=len(files)-len(diffs),differences=diffs)
def utf(v): return len(v).to_bytes(2,'big')+v
name='classes/org/jsoup/parser/TokeniserState.class'
left,right=[Path(tag,name).read_bytes() for tag in [a,b]]
manifest['sameAfterPrivateNameNormalization']=left==right.replace(utf(b'unquotedValueDelimiters'),utf(b'attributeValueDelimiters'))
print(json.dumps(manifest,indent=2))
