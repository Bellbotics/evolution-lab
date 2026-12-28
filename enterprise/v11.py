"""V11 discovery. Complete every independent proposal before opening the holdout."""
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path

from . import autonomy, benchmark, catalog, discover, gguf, private_run as pr, refactor, runner, validation


@contextmanager
def lease(root):
    """A local worker services only one V11 campaign at a time."""
    with (root / "worker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("V11 worker already in use") from exc
        yield


def verify_ollama(model):
    if model not in discover.models() or not model.startswith("qwen3:32b"):
        raise ValueError("Choose an installed local Qwen3 32B model")
    details = discover.local("/api/show", {"model":model})["details"]
    quant = details["quantization_level"].upper()
    if not details["parameter_size"].upper().startswith("32") or not quant.startswith(
            ("Q4_", "Q5_", "Q6_", "Q8_", "F16", "BF16", "F32")):
        raise ValueError("V11 Ollama workers require a verified 32B Q4 or better model")
    return quant


def run(files, spec, args, root, out, memory):
    from . import campaign
    spec = dict(spec, isolatedBench=True)
    with lease(root):
        plan = catalog.custom(files, "search", "peak", 112)
        cases = json.loads(files["cases.json"])
        plan["load"] = validation.balanced(cases["search"],112,902)
        diag = runner.bench(files, spec, dict(plan, flight=True, attribution=True))
        if not diag["passed"]:
            raise ValueError("Baseline diagnostic responses failed")
        evidence = diag["telemetry"]["attribution"]
        jobs = refactor.select(files, evidence, benchmark.BUDGET)
        calibration = runner.bench(files, spec, plan)
        if not calibration["passed"]:
            raise ValueError("Calibration failed")
        costs = {}
        for row in plan["load"]:
            costs.setdefault(row["family"], []).append(calibration["profile"][row["path"]]["mean"])
        costs = {k:sum(v)/len(v) for k,v in costs.items()}
        paths = [row[1] for row in autonomy.pages(cases, costs)]
        if paths:
            captured = runner.bench(files, spec, dict(plan, capture=paths))
            if not captured["passed"]:
                raise ValueError("Page capture failed")
            cases = autonomy.expand(cases, costs, captured["references"].__getitem__)
        plan["checks"] = cases["search"] + cases["holdout"]
        catalog.contract(json.loads(files["openapi.json"])["paths"], plan["checks"])
        (out/"cases.json").write_text(json.dumps(cases))
        report = dict(version=11, model=args.model, attribution=evidence, targets=jobs,
                      budget=len(jobs), trials=[], costs=costs, plans=diag["telemetry"]["postgres"],
                      baseline=pr.digest(json.dumps({k:pr.digest(v) for k,v in files.items()},
                                                    sort_keys=True).encode()),
                      protocol=dict(seed=benchmark.SEED, comparisons=benchmark.BUDGET, pairs=8,
                                    requestsPerRepeat=112, repeats=2, clients=6, cpu=benchmark.CPU,
                                    correction="Bonferroni", minimum=5, alpha=.05))
        ready = []

        def save():
            (out/"report.json").write_text(json.dumps(report, indent=2))

        def propose(generate):
            for i, job in enumerate(jobs):
                row = dict(target=job["id"], site=f'{job["method"]} @ {job["line"]}',
                           role=job["role"], passed=False, eligible=False)
                report["trials"].append(row)
                try:
                    tree, patch, raw = campaign.candidate(files, spec, job, [], memory,
                        lambda prompt,n: generate(args.model,prompt,1100+10*i+n))
                    (out/f"{i}.patch").write_text(patch)
                    row.update(eligible=True, responseSha256=pr.digest(raw.encode()))
                    ready.append((i,tree,raw))
                except (ValueError, SyntaxError) as err:
                    row["rejection"] = str(err)[:300]
                save()

        if args.gguf:
            with gguf.Qwen32(args.gguf, v11=True) as model:
                report.update(quantization="IQ2_XXS", modelSha256=gguf.SHA11, usage=model.usage)
                propose(model)
        else:
            report["quantization"] = verify_ollama(args.model)
            propose(campaign.local)
            discover.local("/api/generate", dict(model=args.model, keep_alive=0, stream=False))

        def score(tree, name, control=False):
            def measure(use_trial, rows):
                return runner.bench(tree if use_trial else files, spec, dict(plan, load=rows))

            def record(blocks):
                (out/f"{name}.json").write_text(json.dumps(blocks))

            return benchmark.compare(cases["holdout"],costs,measure,record,control)

        report["control"] = score(files,"control",True)
        save()
        if not report["control"]["stable"]:
            raise ValueError("Unstable unchanged baseline. Candidate scoring blocked.")
        for i, tree, raw in ready:
            row = report["trials"][i]
            try:
                row.update(score(tree, i))
            except ValueError as err:
                row["rejection"] = str(err)[:300]
            memory.record(row["target"],raw,"passed" if row["passed"] else "not confirmed")
            save()
        return report
