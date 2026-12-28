"""Opt-in V9 campaign for adapted Java/PostgreSQL ZIPs. No host execution of application code."""
import argparse
import json
import os
import re
from pathlib import Path
import statistics
from collections import defaultdict

from . import autonomy as a, catalog, discover, lab, onboard, private_run as pr, runner, validation


def local(model, prompt, seed):
    if model not in discover.models():
        raise ValueError("Select an installed local model")
    response = discover.local("/api/generate", dict(
        model=model, prompt=prompt, format=a.SCHEMA, stream=False,
        options=dict(seed=seed, temperature=.16, num_ctx=8192, num_predict=1200)))
    return json.loads(response["response"])["replacement"]


def candidate(files, spec, job, plans, memory, generate):
    role = job["role"]
    context = job.get("context", "")[:3000]
    if role == "database":
        path = job["fixture"]
        if not path.endswith("/data.sql") or path not in files:
            raise ValueError("Expected an existing seed script")
        source = job["query"]
        context += (f' Table {job["table"]}, columns {job["columns"]}. '
                    f'EXPLAIN ANALYZE {plans[job["probe"]]}')

        def change(raw):
            sql = a.index(raw, job["table"], job["columns"])
            return files[path].decode() + "\n" + sql + ("\n" if sql.strip().endswith(";") else ";\n")
    else:
        path, method = job["file"], job["method"]
        if path not in dict(discover.sources(files)) or not path.endswith(".java"):
            raise ValueError("Select an application Java file")
        original = files[path].decode()
        start, _, end = a.span(original, method)
        source = original[start:end]

        def change(raw):
            return a.edit(path, original, method, raw)

    def validate(raw):
        updated = change(raw)
        tree = {**files, path: updated.encode()}
        runner.bench(tree, spec)
        return tree, lab.diff(files[path].decode(), updated, path), raw

    return a.propose(role, job["id"], source, context, generate, validate, memory)


def experiment(files, spec, jobs, model, out, memory, generate=local):
    cases = json.loads(files["cases.json"])
    plan = catalog.custom(files, "search", "peak", 112)
    plan["load"] = validation.balanced(cases["search"], 112, 902)
    diag = runner.bench(files, spec, dict(plan, flight=True))
    if not diag["passed"]:
        raise ValueError("Baseline diagnostics failed")
    plans = diag["telemetry"]["postgres"]
    baseline = runner.bench(files, spec, plan)
    if not baseline["passed"]:
        raise ValueError("Baseline calibration failed")
    timings = defaultdict(list)
    for c in plan["load"]:
        timings[c["family"]].append(baseline["profile"][c["path"]]["mean"])
    costs = {k: statistics.median(v) for k, v in timings.items()}
    paths = [row[1] for row in a.pages(cases, costs)]
    if paths:
        capture = runner.bench(files, spec, dict(plan, capture=paths))
        if not capture["passed"]:
            raise ValueError("Reference capture failed")
        cases = a.expand(cases, costs, capture["references"].__getitem__)
    checks = cases["search"] + cases["holdout"]
    catalog.contract(json.loads(files["openapi.json"])["paths"], checks)
    plan["checks"] = checks
    if not runner.bench(files, spec, plan)["passed"]:
        raise ValueError("Baseline answers not reproducible")
    report = dict(version=9, model=model, plans=plans, costs=costs, budget=len(jobs), trials=[],
                  baseline=pr.digest(json.dumps({k: pr.digest(v) for k, v in files.items()},
                                                sort_keys=True).encode()),
                  protocol=dict(pairs=8, requests=112, clients=6, seed=921, minimum=5,
                                correction="Bonferroni", alpha=.05))
    seen = set()
    (out / "cases.json").write_text(json.dumps(cases))
    for i, job in enumerate(jobs):
        target = job["id"]
        row = dict(target=target, role=job["role"], passed=False)
        report["trials"].append(row)
        try:
            tree, patch, raw = candidate(
                files, spec, job, plans, memory,
                lambda p, n: generate(model, p, 900 + i * 10 + n))
            if job["role"] == "database":
                # Different index names do not establish independent discoveries.
                identity = ("index", job["table"], re.sub(r"\s+", "", raw.lower().split("(")[1].split(")")[0]))
            else:
                identity = ("method", job["file"], job["method"])
            if identity in seen:
                memory.record(target, raw, "repeated intervention")
                raise ValueError("Repeated intervention")
            seen.add(identity)
            (out / f"{i}.patch").write_text(patch)
            row["responseSha256"] = pr.digest(raw.encode())

            def measure(use_trial, rows):
                return runner.bench(tree if use_trial else files, spec, dict(plan, load=rows))

            def save(blocks):
                (out / f"{i}.json").write_text(json.dumps(blocks))

            try:
                stats = a.paired(cases["holdout"], costs, measure, save, budget=len(jobs))
            except ValueError:
                memory.record(target, raw, "validation failed")
                raise
            row.update(stats)
            memory.record(target, raw, "passed" if stats["passed"] else "not confirmed")
        except (ValueError, SyntaxError, IndexError, KeyError) as error:
            row["rejection"] = str(error)[:300]
        (out / "report.json").write_text(json.dumps(report, indent=2))
        print(i + 1, job["role"], "confirmed" if row["passed"] else "not confirmed", flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("targets", type=Path)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prepare", action="store_true", help="Build public dependencies before trials")
    parser.add_argument("--approve-local-run", action="store_true", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    raw = args.snapshot.read_bytes()
    files = catalog.unpack(raw)
    spec = catalog.adapter(files)
    onboard.validate(spec)
    if spec["language"] != "java" or spec.get("database") != "postgres" or spec.get("env"):
        raise ValueError("Expected a Java PostgreSQL fixture without environment overrides")
    spec["image"] = pr.IMAGE
    jobs = json.loads(args.targets.read_bytes())
    if not 1 <= len(jobs) <= 8 or len({j["id"] for j in jobs}) != len(jobs):
        raise ValueError("Use 1–8 distinct specialist targets")
    if any(not isinstance(j["id"], str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", j["id"])
           for j in jobs):
        raise ValueError("Use short unique labels without private details")
    if any(j["role"] not in a.ROLES for j in jobs):
        raise ValueError("Unknown specialist")
    pr.local_engine()
    if args.prepare:
        import threading
        pr.images(print, threading.Event())
        runner.docker("pull", "postgres:16", timeout=300)
    if args.model not in discover.models():
        raise ValueError("Local model unavailable")
    root = pr.directory("v9")
    scope = pr.digest(raw) + pr.digest(json.dumps(jobs, sort_keys=True).encode()) + args.model
    memory = a.Memory(root / "memory.sqlite", scope)
    import tempfile
    out = Path(tempfile.mkdtemp(dir=root))
    print("Private evidence", out, flush=True)
    report = experiment(files, spec, jobs, args.model, out, memory)
    print(sum(t["passed"] for t in report["trials"]), "confirmed against the starting tree")


if __name__ == "__main__":
    main()
