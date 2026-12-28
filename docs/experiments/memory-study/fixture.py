from pathlib import Path
import json,random

def cases(n):
 k=Path.cwd().name
 d=Path('inputs'+str(n));d.mkdir(exist_ok=True)
 families={'calc':['linear','trig','powers'],'diff':['delta','html','patch'],'markdown':['html','escaped','plain'],'barcode':['qr','aztec','matrix'],'json':['pretty','emit','labels']}[k]
 rows=[]
 for op in families:
  for j in range(3):
   protect=op==families[0] and j==0
   m=16 if protect else n*(j+2)//2
   r=random.Random(n+j)
   names=['North','Lake','Hills','Center','Stadium']
   if k=='calc':
    body='\n'.join({'linear':f'{i}+x*3-4/(x+2)','trig':f'sin(x+{i})*cos(x)+sqrt(1+x)','powers':f'({i}+x)^2/(x+1)+log(1+x)'}[op] for i in r.sample(range(1000),m))
   if k=='json':
    body=json.dumps([dict(label=r.choice(names)+' Δ '+str(i),id=i,active=i%2==0,parts=[i*3,'a\nb',i/7]) for i in range(m)],ensure_ascii=False)
   if k=='markdown':
    body='\n\n'.join(f'## {i} {r.choice(names)}\n\n* [link](/a/{i}) **bold** _{i}_ & <i>text</i>\n* `code`' for i in range(m))
   if k=='diff':
    x=[f'{i} {r.choice(names)} price {r.randrange(50)}\n' for i in range(m)]
    y=[s if i%5 else s.replace('price','quantity') for i,s in enumerate(x)]
    body=''.join(x)+'\x00'+''.join(y)
   if k=='barcode':body=''.join(r.choices('ABCxyz0123-./ +',k=m*2))
   key=f'{op}-{j}.bin'
   (d/key).write_bytes(body.encode())
   rows.append(dict(family=op,path='/'+key,status=200,load=True,compact=False,protect=protect))
 return rows
