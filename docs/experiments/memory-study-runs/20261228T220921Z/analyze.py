"""Independent frozen-gate audit and exact paired statistics. Run in the study root."""
from pathlib import Path
from audit import audit,load
import math,os,itertools,json,hashlib,statistics
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text())
def exact(deltas):
    active=[abs(x) for x in deltas if x]
    observed=sum(deltas)
    if not active:return dict(informative=0,p=None)
    null=[sum(s*x for s,x in zip(signs,active)) for signs in itertools.product([-1,1],repeat=len(active))]
    return dict(informative=len(active),observed=observed,assignments=len(null),p=sum(t>=observed for t in null)/len(null))
def analyze():
    plan=load('assignment')
    results={}
    pairs=[]
    clustered=[]
    for k,config in plan.items():
        os.chdir(k)
        stable=load('control-stats')['stable']
        group=dict(control=audit('control'),stable=stable,sessions={})
        matched={1:{},2:{}}
        for s,(arm,rep,brief) in config['sessions'].items():
            rec=read(s+'.decision')
            rec.update(arm=arm,repetition=rep)
            if rec['decision']=='submit':
                assert rec['patch']==digest(s+'.patch')
                rec.update(read(s+'.test'))
                rec['verified']=Path(s+'.verified').exists() and Path(s+'.verified').read_text().strip()=='matched'
            eligible=rec.get('eligible',False) and rec.get('verified',False)
            assert Path(s+'-stats.json').exists()==(stable and eligible)
            if stable and eligible:
                rec['timing']=audit(s)
            rec['accepted']=rec.get('timing',{}).get('passed',False) if stable else None
            matched[rep][arm]=rec['accepted']
            group['sessions'][s]=rec
        if stable:
            ds=[int(m['B'])-int(m['A']) for m in matched.values()]
            pairs.extend(ds)
            clustered.append(sum(ds))
        results[k]=group
        os.chdir('..')
    stats=dict(pairs=len(pairs),Bonly=pairs.count(1),Aonly=pairs.count(-1),ties=pairs.count(0),
               difference=statistics.mean(pairs) if pairs else None,paired=exact(pairs),byApp=exact(clustered))
    return dict(projects=results,statistics=stats)
if __name__=='__main__':
    summary=analyze()
    Path('summary.json').write_text(json.dumps(summary,indent=1)+'\n')
    print(summary['statistics'])
