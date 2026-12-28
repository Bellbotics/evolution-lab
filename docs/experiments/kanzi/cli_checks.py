"""Exercise both directions of CLI interoperability on separate inputs."""
from pathlib import Path
import tempfile,subprocess,hashlib,json
from fixture import payload

def sha(b):return hashlib.sha256(b).hexdigest()
def call(tag,cmd,src,dst,extra=()):
    args=['java','-XX:ActiveProcessorCount=2','-Xmx640m','-cp',tag+'/java/classes',
          'io.github.flanglet.kanzi.app.Kanzi',cmd,'--input='+str(src),'--output='+str(dst),
          '--jobs=2','--verbose=0',*extra]
    return subprocess.run(args,capture_output=True,timeout=60)
rows=[]
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for level in (0,1,2,3,4,5,6,7):
        for kind,n in [('events',65535),('mixed',131073),('random',8192)]:
            i=len(rows)
            raw=payload(kind,n,935+i)
            src=d/f'{i}.bin'
            src.write_bytes(raw)
            row=dict(level=level,kind=kind,bytes=n,source=sha(raw))
            for tag,reader in [('baseline','candidate'),('candidate','baseline')]:
                packed=d/f'{i}-{tag}.knz'
                unpacked=d/f'{i}-{reader}.raw'
                p=call(tag,'-c',src,packed,[f'--level={level}','--block=64K','--checksum=32'])
                assert p.returncode==0,(p.stdout,p.stderr)
                q=call(reader,'-d',packed,unpacked)
                assert q.returncode==0,(q.stdout,q.stderr)
                row[tag]=dict(length=packed.stat().st_size,sha=sha(packed.read_bytes()),crossRead=sha(unpacked.read_bytes()))
            row['matched']=row['baseline']==row['candidate'] and row['source']==row['baseline']['crossRead']
            rows.append(row)
            print(level,kind,row['matched'],flush=True)
            Path('cli.json').write_text(json.dumps(rows,indent=1)+'\n')
assert len(rows)==24 and all(row['matched'] for row in rows)
