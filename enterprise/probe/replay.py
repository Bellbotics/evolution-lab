"""A load driver in a separate process and filesystem. No expected results in the API."""

import concurrent.futures
import http.client
import json
import socket
import sqlite3
import sys
import time
import twin


def request(case):
    start = time.perf_counter()
    c = http.client.HTTPConnection("127.0.0.1", config["port"], timeout=4)
    try:
        c.request(case.get("method", "GET"), case["path"], case.get("body"), case.get("headers", {}))
        r = c.getresponse()
        body = r.read(262145)
        if len(body) > 262144:
            raise ValueError("oversized")
        return dict(
            status=r.status,
            value=json.loads(body),
            mime=r.getheader("Content-Type", "").split(";")[0],
            ms=round(1000 * (time.perf_counter() - start), 3),
        )
    except Exception as exc:
        return dict(status=0, error=type(exc).__name__, ms=4000)
    finally:
        c.close()


def mode(name):
    with sqlite3.connect(twin.DB) as db:
        db.execute("UPDATE scenario SET mode=?", (name,))


def replay():
    for _ in range(160):
        try:
            with socket.create_connection(("127.0.0.1", config["port"]), 0.3):
                break
        except OSError:
            time.sleep(0.25)
    else:
        raise RuntimeError("API never opened the configured port")
    twin.reset(config["data"])
    mode("normal")
    checks = []
    for case in config["checks"]:
        mode(case.get("fault", "normal"))
        before = twin.snapshot()["calls"]
        result = request(case)
        result["trace"] = {
            k: v - before.get(k, 0) for k, v in twin.snapshot()["calls"].items() if v > before.get(k, 0)
        }
        checks.append(result)
    observed = twin.snapshot()
    mode(config["mode"])
    for case in config["load"][:3]:
        request(case)
    with sqlite3.connect(twin.DB) as db:
        db.execute("DELETE FROM calls")
    print(json.dumps(dict(checks=checks, observed=observed)), flush=True)
    if sys.stdin.readline().strip() != "go":
        return
    with concurrent.futures.ThreadPoolExecutor(config["clients"]) as pool:
        start = time.perf_counter()
        samples = list(pool.map(request, config["load"]))
        elapsed = time.perf_counter() - start
    print(json.dumps(dict(samples=samples, elapsed=elapsed, after=twin.snapshot())), flush=True)


if __name__ == "__main__":
    config = json.loads(sys.stdin.readline())
    replay()
