"""Generate a traceable example by actually running both APIs on the same host."""

import json
import os
import sys
import time
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enterprise import lab
import engine

with tempfile.TemporaryDirectory() as tmp:
    engine.HOME = Path(tmp)
    key = lab.launch(
        dict(projects=["java", "ruby"], name="Claims · paired comparison", goal="performance", count=36)
    )["id"]
    while lab.active:
        time.sleep(1)
    r = lab.read(key)
    assert r["status"] == "complete", r["phase"]
    r["evidence"] = dict(
        commit=os.getenv("GITHUB_SHA"), run=os.getenv("GITHUB_RUN_ID"), platform="Linux · GitHub Actions"
    )
    for item in r["services"]:
        print(
            item["language"], item["decision"], item.get("gain"), [t["decision"] for t in item["trials"]]
        )
        assert not item["trials"][1]["metrics"]["passed"]
        assert item["trials"][2]["metrics"]["passed"]
        assert all(m["passed"] for m in item["holdout"])
        for field in ["winner", "source", "patch"]:
            item.pop(field, None)
        for t in item["trials"]:
            t.pop("patch", None)
    print("EVIDENCE " + json.dumps(r, separators=(",", ":")))
