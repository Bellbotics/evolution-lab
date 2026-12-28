from pathlib import Path
import random

def doc(n,kind):
    rng=random.Random(811+n)
    rows=[]
    for i in range(n):
        label=rng.choice(['Málaga','São Paulo','東京','New York','A &amp; B','123','Αθήνα'])
        k=rng.randrange(5000)
        if kind=='table':rows.append(f'<tr class="{"hot" if i%3 else "new"}"><td>{label}</td><td><p><b>{i}</b> €{k}</p></td></tr>')
        if kind=='cards':rows.append(f'<article id="a{i}" class="{"active" if i%2 else "old"}"><h2>{label}</h2><a href="https://example.org/{k}">Entry {i}</a><p><b>{k}</b> 🧭 &lt;info&gt;</p></article>')
        if kind=='fragment':rows.append(f'<p>{i}<b>{label}</b> x &amp; y <em>{k}</em> note<br> fragment')
        if kind=='feed':rows.append(f'<item n="{i}"><name>{label}</name><price>{k}</price><![CDATA[<tag>]]></item>')
    body=''.join(rows)
    return ('<table>'+body+'</table>' if kind=='table' else '<root>'+body+'</root>').encode()

def cases(n):
    d=Path('inputs'+str(n));d.mkdir(exist_ok=True)
    rows=[]
    for op in ['render','text','select','clean','xml']:
        for kind in (['feed','cards'] if op=='xml' else ['cards','table','fragment']):
            key=op+'-'+kind+'.bin'
            protect=key=='text-table.bin'
            (d/key).write_bytes(doc(24 if protect else n,kind))
            rows.append(dict(family=op,path='/'+key,status=200,load=True,compact=False,protect=protect))
    return rows
