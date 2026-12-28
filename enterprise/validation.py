"""V8 experiment design. Use independent blocks, never individual requests, as replicates."""
from collections import defaultdict
import math
import random
import re
import statistics


def balanced(cases, count, seed):
    families = defaultdict(list)
    for case in cases:
        if (case.get("load") and case.get("method", "GET") == "GET"
                and 200 <= case["status"] < 300 and "body" not in case and not case.get("fault")):
            families[case.get("family") or case["name"]].append(case)
    if not families or count < len(families):
        raise ValueError("Provide enough requests for all successful load-enabled GET families.")
    rng = random.Random(seed)
    batch = []
    for i in range(math.ceil(count / len(families))):
        block = [rows[i % len(rows)] for rows in families.values()]
        rng.shuffle(block)
        batch.extend(block)
    return batch[:count]


def verdict(gains, minimum):
    """Exact one-sided sign test against a practical threshold. Ties count against."""
    n = len(gains)
    wins = sum(g > minimum for g in gains)
    p = sum(math.comb(n, i) for i in range(wins, n + 1)) / 2**n
    return dict(pairs=n, wins=wins, minimum=minimum, median=round(statistics.median(gains), 3),
                p=p, passed=n >= 8 and p <= .05, gains=gains)


def plans(log):
    """Bounded H2 summaries only. Never execute, store or forward SQL from logs."""
    rows = []
    for line in log.splitlines():
        if not line.startswith("LAB_PLAN "):
            continue
        text = line[:8192]
        scans = re.findall(r"scanCount:\s*(\d{1,12})\b", text)
        table = re.search(r'FROM\s+"\w+"\."(\w+)"', text)
        if not scans or not table:
            continue
        access = re.search(r'/\*\s*\w+\.([\w.]+)', text)
        key = access[1] if access else "unknown"
        reads = sum(map(int, scans))
        cols = sorted(set(re.findall(r'"(\w+)"\s*(?:BETWEEN|=|IN\b)', text)))
        hint = ("Test a selective index and recheck ordering" if "tableScan" in key
                else "Review selectivity, filtering and sort") if reads > 1000 else "Low scan count"
        rows.append(dict(probe=len(rows)+1, table=table[1], access=key, scans=reads,
                         predicates=cols[:8], review=hint))
        if len(rows) == 20:
            break
    return sorted(rows, key=lambda row: -row["scans"])


def protected_routes(blocks):
    """Check median paired p95 ratios for explicitly protected routes."""
    names = set().union(*(b[side].get("protected", {}) for b in blocks
                          for side in ("parent", "candidate")))
    ratios = {}
    for name in sorted(names):
        values = []
        for pair in blocks:
            before = pair["parent"]["protected"].get(name)
            after = pair["candidate"]["protected"].get(name)
            if not before or after is None:
                raise ValueError("Missing protected route timings")
            values.append(after / before)
        ratios[name] = statistics.median(values)
    return ratios
