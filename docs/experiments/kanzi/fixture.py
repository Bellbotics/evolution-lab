import random,struct
from pathlib import Path

def payload(kind,length,seed):
    rng=random.Random(seed)
    if kind=='random':return rng.randbytes(length)
    data=bytearray()
    while len(data)<length:
        i=len(data)
        if kind=='events':
            data.extend(f'{{"seq":{i},"station":"{rng.choice(["Paris","Zürich","東京","Berlin","Lima"])}","event":"{rng.choice(["start","sample","restart","stop"])}","value":{rng.randint(-256,256)}}}\n'.encode())
        elif kind=='samples':
            data.extend(struct.pack('<Ihhh',i,i%821,rng.randint(-50,50),i%11))
        elif kind=='mixed':
            data.extend(rng.randbytes(2048) if rng.getrandbits(1) else b'compress a repeating structured portion\n'*48)
        else:raise ValueError(kind)
    return bytes(data[:length])

def cases(n):
    rows=[]
    d=Path('inputs'+str(n));d.mkdir(exist_ok=True)
    for level in [1,3,5]:
        for kind in ['events','samples','mixed','random']:
            size=24576 if (level,kind)==(1,'events') else n*1024
            path=f'{level}-{kind}.bin'
            (d/('encode-'+path)).write_bytes(payload(kind,size,n))
            for op in ['encode','decode']:
                key=op+'-'+path
                rows.append(dict(family=op+str(level),path='/'+key,status=200,load=True,compact=False,protect=key=='encode-1-events.bin'))
    return rows
