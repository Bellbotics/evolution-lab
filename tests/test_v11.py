from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import patch
import json
import shutil

from enterprise import autonomy, benchmark, campaign, refactor, runner, v11


SRC = """class Store {
  String read(String s) {
    String result = repository.findAll(s);
    return result;
  }
  String other(String s) {
    return s.substring(1).toLowerCase();
  }
}
"""
PATH = "src/Store.java"
FILES = {PATH: SRC.encode()}
PROFILE = dict(samples={"cpu": 20}, stages={}, sites=[
    dict(file=PATH, method="other", stage="mapping", score=.7, line=7),
    dict(file=PATH, method="read", stage="orm", score=.3, line=3)])
CASES = [dict(load=True, path="/items", name="items", status=200, family="page", protect=True)]


def metrics(t, samples=112):
    return dict(passed=True, p95=t, samples=[t]*samples, profile={"/items":dict(p95=t)})


class Trials(TestCase):
    def test_crossover(self):
        calls = []
        def run(candidate, rows):
            calls.append((candidate,rows))
            return metrics(8 if candidate else 10)
        result = benchmark.compare(CASES,{},run,lambda blocks:None)
        self.assertTrue(result["passed"])
        self.assertEqual(result["adjusted"],4/256)
        self.assertEqual(len(calls),32)
        self.assertEqual(sum(c for c,_ in calls[::4]),4)
        for i in range(0,32,4):
            seq = calls[i:i+4]
            self.assertEqual(seq,seq[::-1])
            self.assertNotEqual(seq[0][0],seq[1][0])
            self.assertTrue(all(rows is seq[0][1] for _,rows in seq))

    def test_noise(self):
        for pattern,expected in [([100]*8,True),([90]*8,False),([80,120]*4,False)]:
            values = iter([x for x in pattern for _ in range(2)])
            result = benchmark.compare(CASES,{},lambda trial,rows:metrics(next(values) if trial else 100),
                                       lambda _:None,control=True)
            self.assertEqual(result["stable"],expected)
        for bad in [metrics(float("nan")),metrics(10,111),dict(metrics(10),passed=False)]:
            with self.assertRaises(ValueError):
                benchmark.compare(CASES,{},lambda *_:bad,lambda _:None)

    def test_cpu_partitions_and_exclusive_lease(self):
        self.assertEqual(benchmark.pin({},"api"),[])
        cpus = []
        for name in benchmark.CPU:
            cpus += benchmark.pin({"isolatedBench":True},name)[0].split("=")[1].split(",")
        self.assertEqual(len(set(cpus)),6)
        with TemporaryDirectory() as tmp:
            with v11.lease(Path(tmp)):
                with self.assertRaises(ValueError):
                    with v11.lease(Path(tmp)):
                        self.fail()
            with v11.lease(Path(tmp)):
                pass

    def test_precision(self):
        with patch("enterprise.discover.models",return_value=["qwen3:32b"]), \
             patch("enterprise.discover.local") as show:
            for q in ("IQ1_S","Q3_K_M","Q4_K_M","Q8_0"):
                show.return_value={"details":{"parameter_size":"32.8B","quantization_level":q}}
                if q in ("Q4_K_M","Q8_0"):
                    self.assertEqual(v11.verify_ollama("qwen3:32b"),q)
                else:
                    with self.assertRaises(ValueError):
                        v11.verify_ollama("qwen3:32b")


@skipUnless(shutil.which("java"),"Requires JDK")
class Refactor(TestCase):
    def setUp(self):
        self.job,self.other = refactor.select(FILES, PROFILE)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.mem = autonomy.Memory(self.out/"memory","case")

    def test_multi_statement(self):
        self.assertEqual(self.job["role"],"hibernate")
        self.assertIn("Hibernate",refactor.prompt(SRC,self.job))
        raw = "String key = s.trim();\n    String result = repository.findAll(key);"
        updated = refactor.apply(SRC,self.job,raw)
        self.assertEqual(updated,SRC.replace("String result = repository.findAll(s);",raw))
        for bad in ["return s; } String extra(){return s; } String x(){",
                    "String result = System.getenv(s);", "String result = repository.findAll(s);",
                    "repository.deleteAll(); String result = s;", "String result = s; //"]:
            with self.assertRaises((SyntaxError,ValueError)):
                refactor.apply(SRC,self.job,bad)

    def test_repair(self):
        prompts=[]
        def generate(p,n):
            prompts.append(p)
            return ["String result = missing;", "String result = s;"][n]
        def check(code):
            if "missing" in code:
                raise runner.CompilationError("unknown symbol")
            return code
        updated,_ = refactor.propose(SRC,self.job,generate,check,self.mem)
        self.assertNotIn("missing",updated)
        self.assertIn("unknown symbol",prompts[1])
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            refactor.propose(SRC,self.job,generate,check,self.mem)

    def test_worker(self):
        answers={k:[dict(CASES[0],path="/items?g="+k,value={})] for k in ("search","holdout")}
        files=dict(FILES,**{"cases.json":json.dumps(answers).encode(),
                          "openapi.json":b'{"paths":{"/items":{"get":{"responses":{"200":{}}}}}}'})
        calls=[]
        def bench(tree,spec,plan=None):
            self.assertTrue(spec["isolatedBench"])
            if not plan:
                return {}
            calls.append("score" if len(plan["checks"])==2 else "profile")
            return dict(passed=True,p95=10 if tree==files else 8,samples=[1]*112,
                        profile={c["path"]:dict(p95=1,mean=1) for c in plan["load"]},
                        telemetry=dict(attribution=PROFILE,postgres=[]))
        def gen(model,text,seed):
            calls.append("generate")
            return "String result = s;" if "Hibernate" in text else ""
        args=SimpleNamespace(gguf=None,model="qwen3:32b")
        with patch.object(runner,"bench",side_effect=bench),patch.object(campaign,"local",side_effect=gen),\
             patch.object(v11,"verify_ollama",return_value="Q4_K_M"),patch("enterprise.discover.local"):
            report = v11.run(files,{},args,self.out,self.out,self.mem)
        self.assertEqual(calls[2:4],["generate","generate"])
        self.assertEqual(len(calls),68)
        self.assertTrue(report["control"]["stable"])
        self.assertEqual([r["passed"] for r in report["trials"]],[True,False])
