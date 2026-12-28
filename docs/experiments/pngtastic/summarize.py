"""Recompute the verdict before exporting raw evidence."""
from audit import audit,load
from pathlib import Path
import sys,hashlib,platform,json,subprocess,shutil
out=Path(sys.argv[1])
control=audit('control')
stable=load('control-stats')['stable']
assert stable==Path('candidate-stats.json').exists()
candidate=audit('candidate') if stable else None
cli=load('cli')
assert len(cli)==140
matches=sum(r['match'] for r in cli.values())
pixels=sum(bool(r['lossless']) for r in cli.values())
decision='Control unstable. Candidate unscored.' if not stable else ('Passed performance gates.' if candidate['passed'] else 'Failed performance gates.')
if matches!=140 or pixels!=140:decision+=' CLI discrepancies require review.'
data=dict(control=control,controlStable=stable,candidate=candidate,decision=decision,cliMatches=matches,lossless=pixels,
    patchSHA256=hashlib.sha256(Path('candidate.patch').read_bytes()).hexdigest(),
    harnessTree='55ffc8d05da12440d61770ab0af632e4a92f1f37',
    architecture=platform.machine(),python=platform.python_version(),
    java=subprocess.check_output(['java','-version'],stderr=subprocess.STDOUT,text=True).splitlines()[0])
for tag in ['control']+(['candidate'] if stable else []):
    for suffix in ['stats','pairs','samples']:
        shutil.copyfile(tag+'-'+suffix+'.json',out/(tag+'-'+suffix+'.json'))
for name in ['schedule.json','paths.json','cli.json']:
    shutil.copyfile(name,out/name)
body=f"""# Pngtastic replication

{decision}

Identical-build control median {control['median']:+.2f}%, MAD {control['mad']:.2f} points.
CLI output checks matched {matches}/140 with {pixels}/140 preserving source pixels on both builds.
"""
if candidate:
    body+=f"\nMedian paired p95 reduction {candidate['median']:+.2f}%, adjusted p = {candidate['adjusted']:.6f}, protected ratio {candidate['protectedRatio']:.4f}.\n"
body+='\nEach comparison has eight paired blocks and 3,584 requests. Host exclusivity unverified.\n'
(out/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
(out/'README.md').write_text(body)
print(body)
