"""Run one real local model proposal through a repository adapter."""

from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enterprise import lab, catalog

files = {p.name: p.read_bytes() for p in Path("enterprise/example").iterdir()}
spec = catalog.adapter(files)
model = os.getenv("QA_MODEL", "qwen2.5-coder:1.5b")
src = files["status.rb"].decode()
for attempt in range(3):
    try:
        proposed = lab.propose(
            model,
            "Remove the sleep delay only. Keep Status.call and all other behavior.",
            src,
            "ruby",
            [],
        )
        assert proposed.strip() != src.strip()
        for phase in ["search", "holdout"]:
            m = lab.measured(files, spec, proposed, catalog.custom(files, phase, "normal", 8))
            assert m["passed"]
        print("Live Ruby model edit compiled and passed two independent replays.")
        break
    except Exception as exc:
        print("Rejected proposal", str(exc)[:160])
else:
    raise AssertionError("No passing live proposal")
