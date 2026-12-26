"""Independent data, specifications and offline implementations."""
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPECS = {
    'totals': 'Signed totals|Input is a list of [integer key, integer amount, boolean valid]. Return a dict of integer key to summed amount for valid rows only. Keep refunds and zero totals. Omit entirely invalid groups.',
    'windows': 'Merge intervals|Input is a list of closed integer [start,end] intervals with start <= end. Return sorted merged intervals as lists, merging overlaps and shared endpoints. Preserve isolated points.',
    'frequency': 'Top ten|Input is a list of signed integers. Return up to ten distinct integers by descending frequency, ties by ascending integer value.'
}

def baseline(task):
    return (ROOT/'challenges'/(task+'.py')).read_text()

def datasets(task,n,seed):
    r=random.Random(seed)
    if task=='totals':
        return [[], [[0,-3,True],[0,3,True],[1,0,True],[2,7,False],[-3,-5,True]],
                [[1,1,False]], [[r.randrange(-9,10),r.randint(-6,6),bool(r.getrandbits(1))] for _ in range(200)],
                [[r.randrange(256 if seed%2 else 1024),r.randint(-100,300),r.random()<.8] for _ in range(n)]]
    if task=='windows':
        return [[], [[3,4],[4,8],[1,1],[-2,0]], [[1,9],[2,3],[9,9]], [[-3,-3]],
                [[a,a+r.randrange(10)] for a in (r.randrange(-n,5*n) for _ in range(n))]]
    return [[], [3,-1,4,-1,3,0], list(range(18,-1,-1)), [1]*20,
            [r.randint(-n//12,n//12) for _ in range(n)]]

def expected(task,rows):
    if task=='totals':
        d=defaultdict(int)
        for k,v,ok in rows:
            if ok: d[k]+=v
        return {str(k):v for k,v in d.items()}
    if task=='windows':
        events=sorted([(a,1) for a,b in rows]+[(b,-1) for a,b in rows],key=lambda x:(x[0],-x[1]))
        out=[]; depth=0
        for x,step in events:
            if not depth: start=x
            depth+=step
            if not depth: out.append([start,x])
        return out
    c=Counter(rows)
    return sorted(c,key=lambda k:(-c[k],k))[:10]

def variants(task):
    if task=='totals':
        for loop in ['    for k,v,ok in [r for r in rows if r[2]]:',
                     '    for k,v,ok in (r for r in rows if r[2]):',
                     '    for k,v,ok in rows:\n        if not ok: continue',
                     '    for k,v,ok in rows:\n        if not ok or v<=0: continue']:
            for update in ['d[k]=d.get(k,0)+v','if k in d: d[k]+=v\n        else: d[k]=v',
                           'd.setdefault(k,0)\n        d[k]+=v','d[k]=(d[k] if k in d else 0)+v']:
                yield 'def solve(rows):\n    d={}\n'+loop+'\n        '+update+'\n    return d\n'
    if task=='windows':
        for sort in ['sorted(rows)','sorted(rows,key=lambda x:x[0])','sorted(list(rows))','sorted(rows,key=lambda x:x[1])']:
            for op in ['<=','<']:
                for update in ['out[-1][1]=max(out[-1][1],b)','if b>out[-1][1]: out[-1][1]=b']:
                    yield f'def solve(rows):\n    out=[]\n    for a,b in {sort}:\n        if out and a{op}out[-1][1]:\n            {update}\n        else: out.append([a,b])\n    return out\n'
    if task=='frequency':
        for seq in ['rows','sorted(rows)','list(rows)','reversed(rows)']:
            for update in ['d[k]=d.get(k,0)+1','d.setdefault(k,0)\n        d[k]+=1']:
                for key in ['(-d[k],k)','-d[k]']:
                    yield f'def solve(rows):\n    d={{}}\n    for k in {seq}:\n        {update}\n    return sorted(d,key=lambda k:{key})[:10]\n'

# Host mode checks against immutable reference strings, even after a patch.
SHIPPED={'windows': 'def solve(rows):\n    result = []\n    for start, end in sorted(rows, key=lambda pair: pair[0]):\n        if result and start <= result[-1][1]:\n            result[-1] = [result[-1][0], max(end, result[-1][1])]\n        else:\n            result.append([start, end])\n    return result\n', 'totals': 'def solve(rows):\n    selected = [r for r in rows if r[2]]\n    groups = {}\n    for key, amount, valid in selected:\n        groups.setdefault(key, []).append(amount)\n    return {k: sum(v) for k, v in groups.items()}\n', 'frequency': 'def solve(rows):\n    keys = sorted(set(rows))\n    counts = {key: 0 for key in keys}\n    for key in sorted(rows):\n        counts[key] += 1\n    return sorted(keys, key=lambda key: (-counts[key], key))[:10]\n'}
