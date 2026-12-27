"""Integration with real Docker containers, including independent negative controls."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enterprise import runner, recipes, scenarios

for lang in ["java", "ruby"]:
    files = {p.name: p.read_bytes() for p in Path("enterprise", lang).iterdir() if p.is_file()}
    spec = json.loads(files["lab.json"])
    key = spec["file"]
    for label, source in [
        ("baseline", files[key].decode()),
        *recipes.variants(lang, files[key].decode()),
    ]:
        r = runner.bench({**files, key: source.encode()}, spec, scenarios.plan(count=12))
        print(lang, label, r["p95"], r["calls"], [c for c in r["checks"] if not c["ok"]], flush=True)
        assert r["passed"] == (not label.startswith("Negative"))
        if label.startswith("Batch"):
            assert r["downstream"] == 1
