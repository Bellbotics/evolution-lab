"""Additional untimed CLI checks with unscored input images."""
import json,subprocess,tempfile,hashlib
from pathlib import Path
from PIL import Image
from fixture import png

def signature(file):
    with Image.open(file) as im: im.verify()
    with Image.open(file) as im:
        return [*im.size,hashlib.sha256(im.convert('RGBA').tobytes()).hexdigest()]

data={}
with tempfile.TemporaryDirectory() as root:
    root=Path(root)
    for i,kind in enumerate(['tiles','noise','rgb','gray','rgba','overlay']):
        for dim in [(1,1),(3,37),(83,19),(233,141)]:
            name=f'{kind}-{dim[0]}x{dim[1]}.png'
            (root/name).write_bytes(png(*dim,kind,71+i))
    for name in ('amigaball.png','interlaced.png','reference.png','1px.png'):
        (root/name).write_bytes((Path('baseline/images/optimizer')/name).read_bytes())
    for level in ['0','1','6','9','default']:
        inputs=sorted(p.name for p in root.glob('*.png'))
        for tag in ('baseline','candidate'):
            dest=tag+'-'+level
            args=[] if level=='default' else ['--compressionLevel',level]
            cmd=['java','-Xmx640m','-XX:ActiveProcessorCount=2','-cp',str(Path(tag,'classes').resolve()),'com.googlecode.pngtastic.PngtasticOptimizer','--toDir',dest,*args,*inputs]
            result=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=150,check=True)
            if result.stderr:print(result.stderr[:500])
            for name in inputs:
                out=root/dest/name
                row=data.setdefault(level+'/'+name,{})
                row['source']=signature(root/name)
                row[tag]=[out.stat().st_size,*signature(out)] if out.is_file() else None
        print(level,len(inputs),flush=True)
for key,row in data.items():
    row['match']=row['baseline']==row['candidate'] and row['baseline'] is not None
    row['lossless']=all(row[t] and row[t][1:]==row['source'] for t in ('baseline','candidate'))
Path('cli.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
print(len(data),sum(r['match'] for r in data.values()),sum(r['lossless'] for r in data.values()))
