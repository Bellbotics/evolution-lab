"""One job per process. No host paths, evaluator answers or model access in container."""
import ast, json, sys, time, tracemalloc, statistics, resource

NAMES='len range sorted reversed enumerate zip min max sum int bool abs dict list tuple set any all round isinstance float str map filter iter next slice divmod'.split()
METHODS='get setdefault append extend items values keys add update sort count pop copy discard reverse index remove strip split lower upper startswith endswith join replace isdigit'.split()

def validate(src):
    if len(src)>6000: raise ValueError('Source exceeds 6000 characters')
    tree=ast.parse(src)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):
        raise ValueError('Expected one function')
    fun=tree.body[0]
    if (fun.args.defaults or fun.args.kwonlyargs or fun.args.vararg or fun.args.kwarg or
        fun.args.posonlyargs or fun.returns or any(x.annotation for x in fun.args.args)):
        raise ValueError('Use one argument without defaults or annotations')
    if fun.name!='solve' or fun.decorator_list or len(fun.args.args)!=1 or fun.args.args[0].arg!='rows':
        raise ValueError('Use def solve(rows)')
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.ClassDef,ast.Global,ast.Nonlocal,ast.AsyncFunctionDef)):
            raise ValueError('No imports or classes')
        if isinstance(node,ast.Name) and node.id.startswith('_'): raise ValueError('Private names disabled')
        if isinstance(node,ast.Attribute) and node.attr not in METHODS: raise ValueError('Unsupported attribute '+node.attr)
    return tree

def run(job):
    scope={'__builtins__':{k:getattr(__import__('builtins'),k) for k in NAMES}}
    exec(compile(validate(job['source']),'<solver>','exec'),scope)
    f=scope['solve']
    results=[]; samples=[]
    for i,rows in enumerate(job['data']):
        before=json.dumps(rows)
        value=f(rows)
        if job.get('task')=='totals':
            if type(value) is not dict or any(type(k) is not int or type(v) is not int for k,v in value.items()):
                raise ValueError('Return integer keys and integer totals')
        elif job.get('task') in ('frequency','windows'):
            if type(value) is not list or (job['task']=='windows' and any(type(pair) is not list for pair in value)):
                raise ValueError('Expected list output')
        results.append(value)
        if json.dumps(rows)!=before: raise ValueError('Input mutated')
    for _ in range(job['repeats']):
        start=time.perf_counter_ns()
        result=f(rows)
        samples.append((time.perf_counter_ns()-start)/1e6)
        if result!=value or json.dumps(rows)!=before: raise ValueError('Inconsistent result')
    tracemalloc.start()
    result=f(rows)
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    if result!=value or json.dumps(rows)!=before: raise ValueError('Memory pass differed')
    return dict(results=results,ms=statistics.median(samples),peak=max(1,peak),samples=samples)

if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(12,13))
    try: print(json.dumps(run(json.load(sys.stdin)),allow_nan=False))
    except Exception as e: print(json.dumps({'error':type(e).__name__+' '+str(e)[:180]}))
