"""Untimed verification after the frozen benchmark. Use the original trial.py on PYTHONPATH."""
from trial import server, cases, replay
from pathlib import Path
import json, os, re
os.environ['JAVA_TOOL_OPTIONS']='-Dlogging.level.org.hibernate.SQL=DEBUG'
checks = [c['path'] for c in cases(320)] + [
    '/api/products?page=15&size=20', '/api/products?page=16&size=20',
    '/api/products?query=pArT%201&page=0&size=50', '/api/products?query=xyz',
    '/api/products?query=Part%20320&size=1', '/api/products?size=320',
    '/api/reports/low-stock?threshold=-1', '/api/reports/low-stock?threshold=1',
    '/api/reports/low-stock?threshold=49', '/api/reports/low-stock?threshold=50',
    '/api/inventory-items/123', '/api/inventory-items/319']
out = {}
for tag in ['baseline','candidate']:
    with server(tag,8080,320) as port:
        replay.config={'port':port}
        log=Path(f'{tag}-{port}.log')
        for path in checks:
            start=log.stat().st_size
            r=replay.request(dict(path=path,compact=True))
            assert r['status']==200 and r['mime']=='application/json', (path,r)
            count=len(re.findall(rb'org.hibernate.SQL\s*:\s*select\b',log.read_bytes()[start:],re.I))
            assert count>0, (tag,path)
            row=out.setdefault(path,dict(hash=r['valueSha256']))
            assert row['hash']==r['valueSha256'],path
            row[tag]=count
print(len(out), 'matched responses')
Path('diagnostic.json').write_text(json.dumps(out,indent=2)+'\n')
