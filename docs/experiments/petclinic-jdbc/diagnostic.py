"""Untimed diagnostic. Count Spring JdbcTemplate query log events per serial GET."""
import os,re,json
from pathlib import Path
from trial import cases,server,replay,load
os.environ['JAVA_TOOL_OPTIONS']='-Dlogging.level.org.springframework.jdbc.core.JdbcTemplate=DEBUG'
rows=cases(320)
out={}
for tag in ['baseline','candidate']:
    with server(tag,8080,320) as port:
        replay.config={'port':port}
        log=Path(f'{tag}-{port}.log')
        for c in rows:
            start=log.stat().st_size
            r=replay.request(c)
            key=c['path']
            assert [r['status'],r['mime'],r['valueSha256']]==load('holdout')[key],key
            data=log.read_bytes()[start:]
            count=len(re.findall(rb'JdbcTemplate\s+- Executing (?:prepared |static )?SQL query',data))
            row=out.setdefault(key,dict(sha256=r['valueSha256']))
            row[tag]=count
            print(tag,key,count,flush=True)
Path('diagnostic.json').write_text(json.dumps(out,indent=2)+'\n')
