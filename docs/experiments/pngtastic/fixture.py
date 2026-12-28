import random,struct,zlib
from pathlib import Path

def png(n,m,kind,seed):
    rng=random.Random(seed)
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    channels=dict(gray=1,rgb=3).get(kind,4)
    raw=bytearray()
    for y in range(m):
        raw.append(0)
        for x in range(n):
            u=(x+seed)%256
            v=(y*3+seed)%256
            if kind=='noise': pixel=(rng.randrange(256),u,v,255)
            elif kind=='tiles': pixel=((x//9*17)%256,(y//7*13)%256,(x//5*y//7)%256,255)
            elif kind=='gray': pixel=((u^v),)
            elif kind=='rgb': pixel=(u,v,(x*y+seed)%256)
            elif kind=='overlay':pixel=(v,u,80,(x*y+seed)%256)
            else:pixel=(u,v,(u+v)%256,255)
            raw.extend(pixel)
    header=struct.pack('>IIBBBBB',n,m,8,{1:0,3:2,4:6}[channels],0,0,0)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(raw,3))+chunk(b'IEND',b'')

def cases(size):
    d=Path('inputs'+str(size));d.mkdir(exist_ok=True)
    rows=[]
    for family,kind in [('opt','tiles'),('opt','rgba'),('opt','rgb'),('opt','gray'),('fast','noise'),('fast','rgb'),('decode','rgb'),('decode','tiles'),('decode','rgba'),('decode','noise')]:
        key=family+'-'+kind+'.png'
        protect=key=='opt-tiles.png'
        w,h=(61,47) if protect else (size,size-13)
        (d/key).write_bytes(png(w,h,kind,size))
        rows.append(dict(family=family,path='/'+key,status=200,compact=False,load=True,protect=protect))
    return rows
