"""Local challenge format. Uploaded Python is never imported or compiled here."""
import csv
from worker.run import validate
import io
import json
import re

def require(condition, message):
    if not condition:
        raise ValueError(message)

def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'Duplicate JSON key')
        result[k]=v
    return result

def decode(text):
    obj=json.loads(text.lstrip('\ufeff'),object_pairs_hook=unique)
    json.dumps(obj,allow_nan=False,ensure_ascii=False).encode()
    return obj

def cell(text):
    if text in ('true','false','null') or re.fullmatch(r'-?(?:0|[1-9]\d*)(?:\.\d+)?',text):
        return decode(text)
    return text

def rows(text,kind):
    if kind=='json':
        return decode(text)
    reader=csv.reader(io.StringIO(text.lstrip('\ufeff')),strict=True)
    keys=next(reader,[])
    require(keys and all(keys) and len(set(keys))==len(keys),'CSV needs unique nonempty headers')
    result=[]
    for row in reader:
        if not row: continue
        require(len(row)==len(keys),'CSV row length differs from header')
        result.append(dict(zip(keys,map(cell,row))))
    return result

def source(s,label="Original Python"):
    s=s.lstrip('\ufeff').replace('\r\n','\n').rstrip()+'\n'
    require(len(s)<=6000 and '\x00' not in s,'Python file must be at most 6,000 characters')
    require(re.search(r'(?m)^def +solve\s*\(\s*rows\s*\)\s*:',s),'Use a single def solve(rows): function without annotations')
    try:
        validate(s)
    except SyntaxError as exc:
        raise ValueError(f'{label}, line {exc.lineno}: {exc.msg}. Correct the file and select it again.') from exc
    except (ValueError,RecursionError) as exc:
        raise ValueError(f'{label}: {exc}') from exc
    return s

def parse(obj):
    name=obj['name'].strip()
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()-]{0,59}",name),'Start with A-Z, a-z or 0-9. Use up to 60 characters. Spaces and . _ ( ) - are allowed after the first character.')
    rules=obj['rules'].strip()
    require(1<=len(rules)<=1200,'Describe the input, output and business rules in up to 1,200 characters')
    src=source(obj['source'])
    alt=source(obj['alternative'],'Comparison Python') if obj.get('alternative') else ''
    if obj['format']=='suite':
        cases=decode(obj['suite'])
    else:
        cases={}
        for group in ['search','holdout']:
            item=obj[group]
            try:
                cases[group]=[dict(rows=rows(item['text'],item['kind']),expected=decode(item['expected']))]
            except (ValueError,csv.Error) as exc:
                raise ValueError(f'{group.title()} dataset: {exc}') from exc
    require(isinstance(cases,dict),'Expected a JSON object with search and holdout arrays')
    sets={}
    for group in ['search','holdout']:
        items=cases.get(group)
        require(isinstance(items,list) and 1<=len(items)<=30,'Provide 1–30 '+group+' cases')
        sets[group]=set()
        for x in items:
            require(isinstance(x,dict) and isinstance(x.get('rows'),list) and 'expected' in x,'Each case needs rows (a list) and expected')
            sets[group].add(json.dumps(x['rows'],sort_keys=True))
        require(len(items[-1]['rows'])>0,'The last '+group+' case must contain rows to benchmark')
        require(sum(len(x['rows']) for x in items)<=100000,'Maximum 100,000 rows per group')
        require(len(json.dumps([x['expected'] for x in items]))<1200000,'Reduce expected output size')
    require(not sets['search'].intersection(sets['holdout']),'Use different inputs for search and holdout')
    return dict(name=name,rules=rules,source=src,alternative=alt,cases=cases)
