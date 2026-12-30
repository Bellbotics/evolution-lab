"""Independent expectations, generated before a service runs."""

import json
import math
import os
import statistics


def plan(final=False, profile="normal", count=24, data=None):
    if data is None:
        data = [
            [
                owner,
                f"C{100*offset+i+(1000 if final else 0)}",
                ["pending", "complete", "review"][i % 3],
                None if i == 2 else i * 70 - 140,
            ]
            for offset, owner in [(1, "a"), (2, "b")]
            for i in range((11 if final else 7) if owner == "a" else (2 if final else 5))
        ]

    def case(name, path, owner="a", status=200, value=None, fault="normal", key=None):
        headers = {"Authorization": "Bearer demo-" + owner} if owner else {}
        if key:
            headers["Idempotency-Key"] = key
        return dict(
            name=name,
            path=path,
            headers=headers,
            method="POST" if path.endswith("receipts") else "GET",
            status=status,
            value=value,
            fault=fault,
        )

    def items(owner):
        return sorted(
            [dict(id=i, status=s, amount=a) for o, i, s, a in data if o == owner], key=lambda r: r["id"]
        )

    def page(owner="a", p=1, fault="normal"):
        rows = items(owner)
        return case(
            f"{owner} · page {p} · {fault}",
            f"/v1/claims?page={p}",
            owner,
            value=dict(page=p, total=len(rows), claims=rows[(p - 1) * 4 : p * 4]),
            fault=fault,
        )

    key = "repeat-2" if final else "repeat-1"
    checks = [
        page(),
        page("a", 2),
        page("b"),
        page("a", 9),
        case("Missing token", "/v1/claims", "", 401, dict(error="unauthorized")),
        case("Unknown identity", "/v1/claims", "x", 401, dict(error="unauthorized")),
        case("Invalid page", "/v1/claims?page=0", "a", 400, dict(error="bad page")),
        case("Own detail", "/v1/claims/" + items("a")[0]["id"], value=items("a")[0]),
        case("Other account", "/v1/claims/" + items("b")[0]["id"], "a", 404, dict(error="not found")),
        case("Missing claim", "/v1/claims/C99999", "a", 404, dict(error="not found")),
        case("Missing key", "/v1/receipts", "a", 400, dict(error="key required")),
        case("Unauthorized write", "/v1/receipts", "", 401, dict(error="unauthorized"), key=key),
        case("Create receipt", "/v1/receipts", value=dict(receipt="a-" + key), key=key),
        case("Retry receipt", "/v1/receipts", value=dict(receipt="a-" + key), key=key),
        page("b", 1, "slow"),
        case("Downstream outage", "/v1/claims", "a", 503, dict(error="unavailable"), "outage"),
        page("a", 1),
    ]
    checks[-1]["name"] = "Recovery"
    checks += [
        case("Pool unavailable", "/v1/claims", "a", 503, dict(error="unavailable"), "pool-full"),
        case(
            "Write during outage",
            "/v1/receipts",
            "b",
            503,
            dict(error="unavailable"),
            "outage",
            "blocked",
        ),
        page("b"),
    ]
    checks[-1]["name"] = "Recovered after saturation"
    if final:
        checks.extend([page("a", 3), page("b", 2)])
    # Optional full traversals are separate from the timed workload.
    traversals = {}
    if os.environ.get("EVOLUTION_FAILUREGUARD") == "1":
        try:
            from failureguard import check  # Verify the optional dependency before running.
        except ImportError as exc:
            raise RuntimeError("Install Bellbotics FailureGuard or unset EVOLUTION_FAILUREGUARD") from exc

        for owner in ("a", "b"):
            start = len(checks)
            checks.extend(page(owner, i) for i in range(1, (len(items(owner)) + 3) // 4 + 2))
            traversals[owner] = [start, len(checks)]
    load = [page("b" if i % 4 == 3 else "a", 2 if i % 5 == 1 else 1) for i in range(count)]
    from . import catalog

    catalog.contract(json.loads((catalog.ROOT / "openapi.json").read_text())["paths"], checks)
    return dict(
        checks=checks,
        **({"failureguard": traversals} if traversals else {}),
        load=load,
        data=data,
        effects=[["a", key]],
        clients={"normal": 2, "peak": 6, "slow": 2, "burst": 10}[profile],
        mode="slow" if profile == "slow" else "normal",
    )


def validate(plan, observed, stats, seconds, memory, cpu):
    def same(a, b):
        return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)

    def match(want, got):
        return (
            got.get("mime") == "application/json"
            and want["status"] == got["status"]
            and same(want["value"], got.get("value"))
        )

    checks = []
    for case, r in zip(plan["checks"], observed["checks"], strict=True):
        checks.append(
            dict(
                name=case["name"],
                path=case["path"],
                status=r["status"],
                ms=r["ms"],
                trace=r.get("trace", {}),
                ok=match(case, r),
            )
        )
    if plan.get("failureguard"):
        from failureguard import check

        for owner, (start, end) in plan["failureguard"].items():
            expected = sorted(
                ({"id": row[1]} for row in plan["data"] if row[0] == owner),
                key=lambda row: row["id"],
            )
            responses = observed["checks"][start:end]
            try:
                pages = [response["value"]["claims"] for response in responses]
                report = check(expected, pages, size=4)
                for rule, label in (("FG-001", "ordering"), ("FG-002", "pagination")):
                    findings = [f for f in report.findings if f.rule == rule]
                    detail = f" · {findings[0].reason} (page {findings[0].page or 'unknown'})" if findings else ""
                    checks.append(dict(name=f"{rule} · {owner} · {label}{detail}",
                                       path="/v1/claims", ok=not findings))
            except (KeyError, TypeError, ValueError):
                checks.append(dict(name=f"FailureGuard · {owner} · unreadable page",
                                   path="/v1/claims", ok=False))

    if "effects" in plan:
        for field in ("audit", "writes"):
            checks.append(
                dict(
                    name=field.title() + " · exactly once",
                    path="/v1/receipts",
                    ok=all(s[field] == plan["effects"] for s in [observed["observed"], stats["after"]]),
                )
            )
    samples = stats["samples"]
    mismatch = sum(not match(c, r) for c, r in zip(plan["load"], samples, strict=True))
    checks.append(dict(name="Load responses", ok=not mismatch, path="All requests"))
    times = sorted(s["ms"] for s in samples)
    n = len(times)
    routes = {}
    for case, result in zip(plan["load"], samples, strict=True):
        routes.setdefault(case["path"], []).append(result["ms"])
    profile = {
        path: dict(
            count=len(t), p95=sorted(t)[math.ceil(0.95 * len(t)) - 1], mean=round(statistics.mean(t), 3)
        )
        for path, t in routes.items()
    }
    return dict(
        profile=profile,
        checks=checks,
        passed=all(c["ok"] for c in checks),
        loadErrors=mismatch,
        p95=times[math.ceil(0.95 * n) - 1],
        mean=round(statistics.mean(times), 3),
        rps=round(n / stats["elapsed"], 2),
        memory=round(memory / 1048576, 2),
        cpu=round(cpu / 1000 / n, 4),
        calls=stats["after"]["calls"],
        downstream=sum(stats["after"]["calls"].values()) / n,
        samples=times,
        wall=round(seconds, 3),
    )


def check_records(data):
    for key in ("search", "holdout"):
        rows = data.get(key) if isinstance(data, dict) else None
        if not isinstance(rows, list) or not 2 <= len(rows) <= 40:
            raise ValueError("Provide search and holdout with 2–40 rows each.")
        for row in rows:
            if not isinstance(row, list) or len(row) != 4:
                raise ValueError("Use [account, claim ID, status, amount] for each record.")
            owner, i, s, a = row
            if (
                owner not in ["a", "b"]
                or not isinstance(i, str)
                or not i.startswith("C")
                or not i[1:].isascii()
                or not i[1:].isdigit()
                or len(i) > 12
                or i == "C99999"
                or not isinstance(s, str)
                or not 1 <= len(s) <= 50
                or (a is not None and (type(a) != int or abs(a) > 100000000))
            ):
                raise ValueError("Check the synthetic row format against the example.")
        if len({row[1] for row in rows}) != len(rows) or len({row[0] for row in rows}) != 2:
            raise ValueError("Use unique claim IDs and both a and b accounts in each group.")
    if set(map(tuple, data["search"])) & set(map(tuple, data["holdout"])):
        raise ValueError("Use separate search and holdout rows.")
