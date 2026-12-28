"""Independent arithmetic on raw timings. Run from the experiment directory."""
import json,math,statistics as s,sys
from pathlib import Path
def load(file):
 return json.loads(Path(file+'.json').read_text())
def audit(tag):
 raw=load(tag+'-samples')
 pairs=load(tag+'-pairs')
 verdict=load(tag+'-stats')
 schedule=load('schedule')
 assert len(raw)==32 and len(pairs)==len(schedule)==8
 gains=[];ratios=[];blocks=[]
 def p95(t):return sorted(t)[math.ceil(len(t)*.95)-1]
 for i,(pair,rows) in enumerate(zip(pairs,schedule)):
  assert len(rows)==112
  arms=[[],[]];protected=[[],[]]
  for j,(flag,ts) in enumerate(raw[i*4:i*4+4]):
   assert len(ts)==112 and all(math.isfinite(t) and t>0 for t in ts)
   assert flag==(pair['order'][j]=='B')
   arms[flag].append(p95(ts))
   protected[flag].append(p95([t for t,c in zip(ts,rows) if c['protect']]))
  a,b=map(s.mean,arms)
  assert a==pair['parent']['p95'] and b==pair['candidate']['p95']
  diff=100*(a-b)/a
  gains.append(diff);ratios.append(s.mean(protected[1])/s.mean(protected[0]))
  blocks.append([i+1,pair['order'],round(a,4),round(b,4),round(diff,4)])
 assert sorted(row[1] for row in blocks)==['ABBA']*4+['BAAB']*4
 wins=sum(g>5 for g in gains)
 p=sum(math.comb(8,i) for i in range(wins,9))/256
 med=s.median(gains);mad=s.median(abs(x-med) for x in gains)
 ratio=s.median(ratios)
 passes=p*4<=.05 and min(gains)>=-10 and ratio<=1.10
 assert verdict['median']==round(med,3) and verdict['wins']==wins and verdict['p']==p
 assert verdict['adjusted']==min(1,4*p) and verdict['passed']==passes
 assert math.isclose(ratio,next(iter(verdict['protected'].values())))
 if tag=='control':
  assert verdict['stable']==(abs(med)<=5 and mad<=10 and not passes)
  assert math.isclose(mad,verdict['mad'])
 return dict(blocks=blocks,median=med,mad=mad,protectedRatio=ratio,passed=passes,p=p,adjusted=min(1,4*p))
if __name__=='__main__':
 for tag in sys.argv[1:] or ['control']:print(tag,audit(tag))
