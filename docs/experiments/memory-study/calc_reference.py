"""Create independent, byte-exact numerical expectations in a disposable calc directory."""
from pathlib import Path
import hashlib, json, platform, subprocess, sys
from fixture import cases

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main(out):
    assert Path.cwd().name == 'calc' and __debug__
    input_hashes = json.loads(Path('../calc-inputs.json').read_text())
    frozen = {s.split()[1]:s.split()[0] for s in Path('../freeze.sha256').read_text().splitlines()}
    report = dict(machine=platform.machine(), java=subprocess.check_output(
        ['java','-version'],stderr=subprocess.STDOUT,text=True), oracle=sha(Path('../CalcReference.java')), fixtures={})
    for n,key in [(103,'discovery'),(157,'holdout')]:
        target = Path(key+'.json')
        assert sha(target)==frozen['./calc/'+target.name]
        original = json.loads(target.read_text())
        refs = original.copy()
        rows = cases(n)
        assert set(original)=={c['path'] for c in rows}
        files = ['inputs'+str(n)+c['path'] for c in rows]
        for f in files:
            assert sha(Path(f))==input_hashes[f],f
        selected = [f for f in files if Path(f).name.startswith(('trig-','powers-'))]
        assert len(selected)==6
        result = subprocess.check_output(['java','-XX:ActiveProcessorCount=2','-Xmx640m',
            '-XX:TieredStopAtLevel=1','-cp','../oracle','CalcReference',*selected],text=True)
        seen=set()
        for row in result.splitlines():
            f,size,h = row.split()
            assert f in selected and f not in seen and int(size)>0 and len(h)==64
            seen.add(f)
            refs['/'+Path(f).name]=[int(size),h]
        assert seen==set(selected)
        changed=[p for p in refs if refs[p]!=original[p]]
        print('Independent Java Math reference',key,'changed from initial host:',changed,flush=True)
        report['fixtures'][key]=dict(original=original,local=refs,changed=changed)
    out.write_text(json.dumps(report,indent=2)+'\n')
    for key,data in report['fixtures'].items():
        Path(key+'.json').write_text(json.dumps(data['local'],indent=1))
if __name__=='__main__':
    main(Path(sys.argv[1]))
