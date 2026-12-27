"""Independent expectations, generated before a service runs."""
import json
import math
import statistics


def plan(final=False, profile='normal', count=24, data=None):
    if data is None:
        data = [[owner, f'C{100*offset+i}', ['pending','complete','review'][i%3],
                 None if i==2 else i*70-140] for offset,owner in [(1,'a'),(2,'b')]
                for i in range((11 if final else 7) if owner=='a' else (2 if final else 5))]
    def case(name,path,owner='a',status=200,value=None,fault='normal',key=None):
        headers = {'Authorization':'Bearer demo-'+owner} if owner else {}
        if key:
            headers['Idempotency-Key'] = key
        return dict(name=name,path=path,headers=headers,method='POST' if path.endswith('receipts') else 'GET',
                    status=status,value=value,fault=fault)

    def items(owner):
        return sorted([dict(id=i,status=s,amount=a) for o,i,s,a in data if o==owner],key=lambda r:r['id'])

    def page(owner='a',p=1,fault='normal'):
        rows = items(owner)
        return case(f'{owner} · page {p} · {fault}',f'/v1/claims?page={p}',owner,
                    value=dict(page=p,total=len(rows),claims=rows[(p-1)*4:p*4]),fault=fault)
    key = 'repeat-2' if final else 'repeat-1'
    checks = [page(),page('a',2),page('b'),page('a',9),
              case('Missing token','/v1/claims','',401,dict(error='unauthorized')),
              case('Unknown identity','/v1/claims','x',401,dict(error='unauthorized')),
              case('Invalid page','/v1/claims?page=0','a',400,dict(error='bad page')),
              case('Own detail','/v1/claims/'+items('a')[0]['id'],value=items('a')[0]),
              case('Other account','/v1/claims/'+items('b')[0]['id'],'a',404,dict(error='not found')),
              case('Missing claim','/v1/claims/C99999','a',404,dict(error='not found')),
              case('Missing key','/v1/receipts','a',400,dict(error='key required')),
              case('Unauthorized write','/v1/receipts','',401,dict(error='unauthorized'),key=key),
              case('Create receipt','/v1/receipts',value=dict(receipt='a-'+key),key=key),
              case('Retry receipt','/v1/receipts',value=dict(receipt='a-'+key),key=key),
              page('b',1,'slow'),
              case('Downstream outage','/v1/claims','a',503,dict(error='unavailable'),'outage'),
              page('a',1)]
    checks[-1]['name']='Recovery'
    if final:
        checks.extend([page('a',3),page('b',2)])
    load=[page('b' if i%4==3 else 'a',2 if i%5==1 else 1) for i in range(count)]
    return dict(checks=checks,load=load,data=data,effects=[['a',key]],
                clients={'normal':2,'peak':6,'slow':2,'burst':10}[profile],
                mode='slow' if profile=='slow' else 'normal')


def validate(plan, observed, stats, seconds, memory, cpu):
    def same(a,b):
        return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
    def match(want,got):
        return got.get('mime')=='application/json' and want['status']==got['status'] and same(want['value'],got.get('value'))
    checks=[]
    for case,r in zip(plan['checks'],observed['checks'],strict=True):
        checks.append(dict(name=case['name'],path=case['path'],status=r['status'],ms=r['ms'],ok=match(case,r)))
    if 'effects' in plan:
        for field in ('audit','writes'):
            checks.append(dict(name=field.title()+' · exactly once',path='/v1/receipts',
                ok=all(s[field]==plan['effects'] for s in [observed['observed'],stats['after']])))
    samples=stats['samples']
    mismatch=sum(not match(c,r) for c,r in zip(plan['load'],samples,strict=True))
    checks.append(dict(name='Load responses',ok=not mismatch,path='All requests'))
    times=sorted(s['ms'] for s in samples)
    n=len(times)
    return dict(checks=checks,passed=all(c['ok'] for c in checks),loadErrors=mismatch,
        p95=times[math.ceil(.95*n)-1],mean=round(statistics.mean(times),3),rps=round(n/stats['elapsed'],2),
        memory=round(memory/1048576,2),cpu=round(cpu/1000/n,4),calls=stats['after']['calls'],
        downstream=sum(stats['after']['calls'].values())/n,samples=times,wall=round(seconds,3))
