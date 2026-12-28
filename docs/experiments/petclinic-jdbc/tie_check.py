"""Untimed diagnosis of response order on the edge fixture. No scoring."""
from pathlib import Path
import json,trial
from fixture import fixture

def tied(n):
    return fixture(24)+"INSERT INTO vet_specialties VALUES (1,3);\nINSERT INTO pets VALUES (800,'Pet1','2023-01-01',1,1);\nINSERT INTO visits VALUES (900,1,'2024-01-01','Tie');\n"
trial.fixture=tied
obs={}
for t in ['baseline','candidate']:
    with trial.server(t,8080,24) as port:
        for i in range(5):
            for path in ['owners','owners/1']:
                c=trial.http.client.HTTPConnection('127.0.0.1',port,timeout=20)
                c.request('GET','/petclinic/api/'+path)
                r=c.getresponse()
                assert r.status==200
                x=json.loads(r.read())
                c.close()
                owner=x if isinstance(x,dict) else next(o for o in x if o['id']==1)
                record=dict(hash=trial.replay.compact(x)['valueSha256'],pets=[(p['id'],[v['id'] for v in p['visits']]) for p in owner['pets']])
                for o in x if isinstance(x,list) else [x]:
                    o['pets'].sort(key=lambda p:p['id'])
                    for p in o['pets']:p['visits'].sort(key=lambda v:v['id'])
                record['diagnosticSortedHash']=trial.replay.compact(x)['valueSha256']
                obs.setdefault(path,{}).setdefault(t,[]).append(record)
                print(t,path,record['pets'],flush=True)
Path('tie_check.json').write_text(json.dumps(obs,indent=2)+'\n')
