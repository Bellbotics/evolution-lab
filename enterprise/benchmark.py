"""Paired crossover trials. Individual requests and arm repeats are not replicates."""
import math
import random
import statistics
from . import autonomy

CPU = {"probe": "0,1", "api": "2,3", "postgres": "4,5"}
SEED = 1101
BUDGET = 4


def pin(spec, service):
    if not spec.get("isolatedBench"):
        return []
    return ["--cpuset-cpus=" + CPU[service]]


def compare(cases, costs, measure, save, control=False):
    first = [False, True] * 4
    random.Random(SEED).shuffle(first)
    blocks = []
    protected = {r["path"] for r in cases if r.get("protect") and r.get("load")}
    for i, start in enumerate(first):
        rows = autonomy.schedule(cases, costs, SEED + 100 + i)
        arms = {"parent": [], "candidate": []}
        for trial in (start, not start, not start, start):
            metrics = measure(trial, rows)
            if not metrics["passed"] or len(metrics["samples"]) != len(rows):
                raise ValueError("Incomplete or incorrect response block")
            p95 = metrics["p95"]
            profiles = {k:metrics["profile"][k]["p95"] for k in protected}
            if not all(math.isfinite(t) and t > 0 for t in [p95, *profiles.values()]):
                raise ValueError("Invalid latency")
            arms["candidate" if trial else "parent"].append((p95, profiles))
        pair = {"order": "BAAB" if start else "ABBA"}
        for name, values in arms.items():
            pair[name] = dict(p95=statistics.mean(t for t,_ in values),
                              protected={k:statistics.mean(p[k] for _,p in values) for k in protected},
                              repeats=[t for t,_ in values])
        blocks.append(pair)
        save(blocks)
    result = autonomy.assess(blocks, BUDGET)
    if control:
        median = statistics.median(result["gains"])
        mad = statistics.median(abs(g-median) for g in result["gains"])
        result.update(mad=mad, stable=abs(median) <= 5 and mad <= 10 and not result["passed"])
    return result
