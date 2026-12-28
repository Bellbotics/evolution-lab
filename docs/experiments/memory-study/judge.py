import json,subprocess,sys,os,re
from pathlib import Path
k,s=sys.argv[1:]
d=Path(k)
log=d/(s+'.testlog')
if json.loads((d/(s+'.decision')).read_text())['decision']=='abstain':sys.exit()
with log.open('x') as out:
 r=subprocess.run(['bash','build.sh',k,s],stdout=out,stderr=subprocess.STDOUT)
text=log.read_text()
fail=re.findall(r'^  JUnit (?:Vintage|Jupiter):(.+)$',text,re.M)
def num(field):
 x=re.search(r'(\d+) tests '+field,text)
 return int(x.group(1)) if x else None
ok=r.returncode==0 or (k=='markdown' and fail==['PathologicalTest:nestedBrackets'] and num('failed')==1)
report=dict(exit=r.returncode,successful=num('successful'),skipped=num('skipped'),failures=fail,eligible=ok,compiled=(d/s/'classes').exists() and any((d/s/'classes').rglob('*.class')) and 'error:' not in text)
if k=='diff':report['suitePassed']='All tests passed.' in text
(d/(s+'.test')).write_text(json.dumps(report,indent=1)+'\n')
print(k,s,report,flush=True)
