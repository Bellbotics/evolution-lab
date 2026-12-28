from pathlib import Path
import re,json,shutil,sys,hashlib
i=int(sys.argv[1]);target=Path('try'+str(i))
def retry(msg):
 print('Rejected:',msg)
 if i<2:Path('retry'+str(i+1)).write_text('Rejected. Diagnostics: '+str(msg)[:1400]+'\nReturn a complete corrected change set relative to the original files. Preserve the original goal and exact edit format.')
 else:Path('done').touch()
try:
 if len(sys.argv)>2:
  err=Path(sys.argv[2]).read_text()
  errors=[s for s in err.splitlines() if 'ERROR' in s or 'Caused by:' in s or 'AssertionError' in s]
  retry('\n'.join(errors) if errors else err[-1100:]);sys.exit(1)
 data=json.loads(Path('reply'+str(i)).read_text())
 if not data['edits']:Path('done').touch();print('abstained');sys.exit(0)
 shutil.copytree('WarehouseFlow-HEAD',target)
 src=target/'src/main/java'
 files={f.name:f for f in src.rglob('*.java')}
 for edit in data['edits']:
  name=Path(edit['file']).name
  assert name in files and name not in ['SecurityConfig.java','AppUserDetailsService.java','UserAdminController.java'],('not an editable production file',name)
  f=files[name];s=f.read_text()
  old,new=edit['before'],edit['after']
  assert old and old!=new and s.count(old)==1,(name,'required exactly one literal match, got',s.count(old),old[:240])
  f.write_text(s.replace(old,new,1))
 print('exact edits applied',len(data['edits']))
except Exception as e:
 msg=str(e)
 if isinstance(e,json.JSONDecodeError):
  raw=Path('reply'+str(i)).read_text()
  pairs=re.findall(r'"before": "([^"]*)",\s*"after": "([^"]*)"',raw)
  msg+=' Incomplete JSON at token budget. Reduce output to under 650 tokens.'
  if any(a==b for a,b in pairs):msg+=' Repeated identical before and after strings are not changes. Do not repeat them. Return only real changes or abstain.'
 retry(msg);sys.exit(1)
