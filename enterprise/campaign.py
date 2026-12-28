"""Opt-in V11 campaign for adapted Java/PostgreSQL ZIPs. No host execution of application code."""
import argparse
import json
import os
import re
from pathlib import Path
import statistics
from collections import defaultdict

from . import attribution, autonomy as a, catalog, discover, lab, onboard, private_run as pr, runner, validation


def local(model, prompt, seed):
    if model not in discover.models():
        raise ValueError("Select an installed local model")
    reasoning = model.startswith("qwen3:32b")
    response = discover.local("/api/generate", dict(
        model=model, prompt=prompt, format=a.SCHEMA, stream=False,
        **({"think": True} if reasoning else {}),
        options=dict(seed=seed, temperature=.16, num_ctx=8192,
                     num_predict=4096 if reasoning else 1200)))
    return json.loads(response["response"])["replacement"]


def candidate(files, spec, job, plans, memory, generate):
    role = job["role"]
    if "node" in job or "window" in job:
        path = job["file"]
        src = files[path].decode()

        def compile_expression(updated):
            tree = {**files, path: updated.encode()}
            runner.bench(tree, spec)
            return tree, lab.diff(src, updated, path)

        from . import refactor
        editor = refactor if "window" in job else attribution
        (tree, patch), raw = editor.propose(src, job, generate, compile_expression, memory)
        return tree, patch, raw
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
    auto = jobs is None
    diag = runner.bench(files, spec, dict(plan, flight=True, attribution=auto))
    if not diag["passed"]:
        raise ValueError("Baseline diagnostics failed")
    plans = diag["telemetry"]["postgres"]
    if auto:
        evidence = diag["telemetry"]["attribution"]
        jobs = attribution.select(files, evidence)
        # Never interpret a previous target's memory as belonging to a different expression.
        for job in jobs:
            job["id"] = pr.digest(json.dumps([job["file"], job["node"]]).encode())[:16]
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
    report = dict(version=10 if auto else 9, model=model, plans=plans, costs=costs, budget=len(jobs), trials=[],
                  baseline=pr.digest(json.dumps({k: pr.digest(v) for k, v in files.items()},
                                                sort_keys=True).encode()),
                  protocol=dict(pairs=8, requests=112, clients=6, seed=1001 if auto else 921, minimum=5,
                                correction="Bonferroni", comparisons=6 if auto else len(jobs), alpha=.05))
    if auto:
        report["attribution"] = evidence
        report["jdbcMs"] = diag["telemetry"].get("jdbcMs")
        report["jdbcStatements"] = diag["telemetry"].get("jdbc")
        report["targets"] = jobs
    seen = set()
    (out / "cases.json").write_text(json.dumps(cases))
    if auto:
        def unchanged(_candidate, rows):
            return runner.bench(files, spec, dict(plan, load=rows))

        def save_control(blocks):
            (out / "control.json").write_text(json.dumps(blocks))

        report["control"] = a.paired(cases["holdout"], costs, unchanged, save_control,
                                     seed=1001, budget=6)
        if report["control"]["passed"]:
            raise ValueError("Unchanged baseline passed the gain gate. Check the benchmark environment.")
    for i, job in enumerate(jobs):
        target = job["id"]
        row = dict(target=target, role=job["role"], passed=False)
        if auto:
            row["site"] = f'{job["method"]} @ {job["line"]}'
            row["stage"] = job["stage"]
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
                stats = a.paired(cases["holdout"], costs, measure, save, seed=1001 if auto else 921, budget=6 if auto else len(jobs))
            except ValueError:
                memory.record(target, raw, "validation failed")
                raise
            row.update(stats)
            memory.record(target, raw, "passed" if stats["passed"] else "not confirmed")
        except (ValueError, SyntaxError, IndexError, KeyError) as error:
            row["rejection"] = str(error)[:300]
        if hasattr(generate, "usage"):
            report["usage"] = generate.usage
        (out / "report.json").write_text(json.dumps(report, indent=2))
        print(i + 1, job["role"], "confirmed" if row["passed"] else "not confirmed", flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("targets", type=Path, nargs="?", help="Omit for automatic selection")
    engine = parser.add_mutually_exclusive_group(required=True)
    engine.add_argument("--model", help="Installed local Ollama tag")
    engine.add_argument("--gguf", type=Path, help="Verified Qwen3 32B GGUF (IQ2_XXS for V11, IQ1_S for V10)")
    parser.add_argument("--v11", action="store_true", help="Hibernate-first discovery on a dedicated worker")
    parser.add_argument("--prepare", action="store_true", help="Build public dependencies before trials")
    parser.add_argument("--approve-local-run", action="store_true", required=True)
    args = parser.parse_args()
    if args.v11 and args.targets:
        parser.error("V11 derives all targets from the baseline")
    os.umask(0o077)
    raw = args.snapshot.read_bytes()
    files = catalog.unpack(raw)
    spec = catalog.adapter(files)
    onboard.validate(spec)
    if spec["language"] != "java" or spec.get("database") != "postgres" or spec.get("env"):
        raise ValueError("Expected a Java PostgreSQL fixture without environment overrides")
    spec["image"] = pr.IMAGE
    jobs = json.loads(args.targets.read_bytes()) if args.targets else None
    if args.targets and not isinstance(jobs, list):
        raise ValueError("Expected a target list")
    if jobs is not None and (not 1 <= len(jobs) <= 8 or len({j["id"] for j in jobs}) != len(jobs)):
        raise ValueError("Use 1–8 distinct specialist targets")
    if any(not isinstance(j["id"], str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", j["id"])
           for j in jobs or []):
        raise ValueError("Use short unique labels without private details")
    if any(j["role"] not in a.ROLES or "node" in j or "window" in j for j in jobs or []):
        raise ValueError("Unknown specialist")
    pr.local_engine()
    if args.prepare:
        import threading
        pr.images(print, threading.Event())
        runner.docker("pull", "postgres:16", timeout=300)
    if args.gguf:
        from . import gguf
        args.model = gguf.MODEL11 if args.v11 else gguf.MODEL
    elif args.model not in discover.models():
        raise ValueError("Local model unavailable")
    root = pr.directory("v11" if args.v11 else "v10" if jobs is None else "v9")
    scope = pr.digest(raw) + pr.digest(json.dumps(jobs, sort_keys=True).encode()) + args.model
    memory = a.Memory(root / "memory.sqlite", scope)
    import tempfile
    out = Path(tempfile.mkdtemp(dir=root))
    print("Private evidence", out, flush=True)
    if args.v11:
        from . import v11
        report = v11.run(files, spec, args, root, out, memory)
    elif args.gguf:
        with gguf.Qwen32(args.gguf) as generate:
            report = experiment(files, spec, jobs, args.model, out, memory, generate)
    else:
        report = experiment(files, spec, jobs, args.model, out, memory)
    print(sum(t["passed"] for t in report["trials"]), "confirmed against the starting tree")


if __name__ == "__main__":
    main()
