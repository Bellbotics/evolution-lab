import random,shutil,json,hashlib,os
from pathlib import Path
from enterprise import autonomy,benchmark
from fixture import cases
def read(f):return Path(f).read_text()
def dump(f,o):Path(f).write_text(json.dumps(o,indent=1)+'\n')
ops=dict(calc='exp4j ExpressionBuilder build then evaluate linear, trig and power expressions with x',json='JSON-java JSONArray parse then get labels, emit compact or pretty print',diff='diff-match-patch diff_main without timeout to delta or HTML, patch_make to patch text',markdown='CommonMark parse then render to HTML, escaped HTML or plain text',barcode='ZXing MultiFormatWriter generating QR, Aztec and Data Matrix bitmaps')
rng=random.SystemRandom()
plan={}
for i,k in enumerate(ops):
 os.chdir(k)
 costs=json.loads(read('costs.json'))
 rows=cases(157)
 batches=[autonomy.schedule(rows,costs,benchmark.SEED+100+j) for j in range(8)]
 dump('schedule.json',[[dict(protect=c['protect']) for c in batch] for batch in batches])
 dump('paths.json',[[c['path'] for c in batch] for batch in batches])
 info={}
 for j in range(2):
  for a,n in zip('AB',rng.sample([4*i+2*j+1,4*i+2*j+2],2)):
   key='s%02d'%n
   shutil.copytree('original',key)
   brief=read('../brief.txt')+ops[k]+' '+json.dumps(costs)+'\n'+(read('../memory.txt') if a=='B' else '')
   Path(key+'/BRIEF.txt').write_text(brief)
   info[key]=[a,j+1,hashlib.sha256(brief.encode()).hexdigest()]
 plan[k]=dict(sessions=info,order=rng.sample(sorted(info),4),operations=ops[k])
 os.chdir('..')
dump('assignment.json',plan)
