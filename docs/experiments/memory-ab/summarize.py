"""Score only measured comparisons under the frozen stability rule."""
from audit import audit,load
from pathlib import Path
import sys,hashlib,platform,json,subprocess,shutil
out=Path(sys.argv[1])
control=audit('control')
stable=load('control-stats')['stable']
scores={'control':control}
for name in ('stockB','stockA','direct'):
    assert stable==Path(name+'-stats.json').exists()
    if stable:scores[name]=audit(name)
for tag in scores:
    for suffix in ['stats','pairs','samples']:
        shutil.copyfile(tag+'-'+suffix+'.json',out/(tag+'-'+suffix+'.json'))
for name in ['schedule.json','paths.json','equivalence.json']:
    shutil.copyfile(name,out/name)
summary=dict(scores=scores,controlStable=stable,harnessTree=load('portfolio')['harnessTree'],
    patches={arm:hashlib.sha256(Path(arm+'.patch').read_bytes()).hexdigest() for arm in 'AB'},
    architecture=platform.machine(),python=platform.python_version(),
    java=subprocess.check_output(['java','-version'],stderr=subprocess.STDOUT,text=True).splitlines()[0])
body=f"""# jsoup memory A/B replication

Identical-build control median {control['median']:+.2f}%, MAD {control['mad']:.2f} points.
"""
if stable:
    for name in ('stockB','stockA','direct'):
        v=scores[name]
        body+=f"\n{name} paired p95 reduction {v['median']:+.2f}%, adjusted p = {v['adjusted']:.6f}, protected ratio {v['protectedRatio']:.4f}, passed = {v['passed']}.\n"
    body+='\nDirect uses A as reference and B as candidate. The submissions implement the same algorithm. Timing differences cannot demonstrate a general memory advantage.\n'
else:body+='\nUnstable control. Neither submission was timed against stock or against the other. No candidate p-values.\n'
body+='\nEight paired blocks and 3,584 requests per measured comparison. Host exclusivity unverified.\n'
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(out/'README.md').write_text(body)
print(body)
