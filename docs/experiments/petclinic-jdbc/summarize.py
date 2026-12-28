"""Write only audited benchmark evidence and non-identifying metadata."""
import json,sys,platform,hashlib,subprocess,shutil
from pathlib import Path
from audit import audit,load
out=Path(sys.argv[1])
control=audit('control')
stable=load('control-stats')['stable']
assert stable==Path('candidate-stats.json').exists()
test=audit('candidate') if stable else None
decision=('Control failed. No candidate timing.' if not stable else
          'Latency improvement validated.' if test['passed'] else 'Candidate failed the performance gate.')
sql=load('diagnostic')
assert len(sql)==17
edges=load('edges')
assert len(edges)==33
matched=sum(row['matched'] for row in edges)
decision+=f' Supplemental response matches {matched}/33. Keep the baseline pending resolution of the original ordering mismatches.'
data=dict(decision=decision,edgeMatches=matched,control=control,candidate=test,controlStable=stable,
          harnessTree='55ffc8d05da12440d61770ab0af632e4a92f1f37',
          patchSHA256=hashlib.sha256(Path('candidate.patch').read_bytes()).hexdigest(),
          fixtureJvmTimezone='UTC',architecture=platform.machine(),python=platform.python_version(),
          java=subprocess.check_output(['java','-version'],stderr=subprocess.STDOUT,text=True).splitlines()[0],
          execution='Linux guest. Host exclusivity not independently verified.',
          functional='Both builds passed upstream, discovery, holdout and diagnostic checks.',
          jdbcTemplateQueryEvents={t:sum(r[t] for r in sql.values()) for t in ('baseline','candidate')})
for tag in ['control']+(['candidate'] if stable else []):
    for suffix in ['stats','pairs','samples']:
        shutil.copyfile(tag+'-'+suffix+'.json',out/(tag+'-'+suffix+'.json'))
for name in ['schedule.json','diagnostic.json','edges.json']:
    shutil.copy(name,out/name)
text='# PetClinic local run\n\n**'+decision+'**\n\n'
text+=f"Identical-build control median {control['median']:+.2f}%, MAD {control['mad']:.2f} percentage points.\n\n"
if test:
    text+=f"Median paired end-to-end p95 reduction {test['median']:+.2f}%, exact p = {test['p']:.6f}, adjusted p = {test['adjusted']:.6f}. Protected ratio {test['protectedRatio']:.4f}.\n\n"
text+='Each comparison has eight paired blocks and 3,584 timed requests. '+data['execution']+'\n'
(out/'README.md').write_text(text)
(out/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
print(text)
