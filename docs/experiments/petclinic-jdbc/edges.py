"""Untimed cross-build tests outside the acceptance workload."""
import json, re
from pathlib import Path
import trial
from fixture import fixture

def edge_fixture(n):
    if n==501:
        sql=fixture(12)
        # Force a name search across the submission's 500-owner batch boundary.
        sql=re.sub(r"(INSERT INTO owners VALUES \(\d+,'Alex',)'[^']+'",r"\1'Cross'",sql)
        sql+=''.join(f"INSERT INTO owners VALUES ({i},'Alex','Cross','Sample Way','Town','5550000000');\n" for i in range(13,n+1))
        sql+="INSERT INTO pets VALUES (950,'Spot','2021-01-01',1,501);\n"
        sql+="INSERT INTO visits VALUES (960,950,'2025-01-01','Boundary');\n"
        return sql
    if n==0:
        return fixture(0)
    return fixture(24)+"INSERT INTO vet_specialties VALUES (1,3);\nINSERT INTO pets VALUES (800,'Pet1','2023-01-01',1,1);\nINSERT INTO visits VALUES (900,1,'2024-01-01','Tie');\n"

trial.fixture=edge_fixture
results=[]
for size in (501,0,24):
    checks=['owners','pets','visits','vets','owners?lastName=Cross','owners?lastName=Missing','owners/1','visits/1','owners/501','pets/950','visits/960']
    observed={}
    for tag in ('baseline','candidate'):
        with trial.server(tag,8080,size) as port:
            for key in checks:
                conn=trial.http.client.HTTPConnection('127.0.0.1',port,timeout=20)
                conn.request('GET','/petclinic/api/'+key)
                r=conn.getresponse()
                body=r.read()
                conn.close()
                val=json.loads(body) if body else None
                if isinstance(val,dict) and r.status>=400:val.pop('timestamp',None)
                if key=='owners?lastName=Cross' and size==501:assert len(val)==501
                observed.setdefault(key,{})[tag]=[r.status,r.getheader('Content-Type'),trial.replay.compact(val)['valueSha256']]
    for path,pair in observed.items():
        results.append(dict(size=size,path=path,matched=pair['baseline']==pair['candidate'],**pair))
    Path('edges.json').write_text(json.dumps(results,indent=1)+'\n')
    print(size,[(k,v['baseline'][0],v['candidate'][0]) for k,v in observed.items() if v['baseline']!=v['candidate'] or v['baseline'][0]>=500],flush=True)
