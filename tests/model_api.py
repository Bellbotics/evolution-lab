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
        assert proposed == src.replace("    sleep 0.035\n", ""), "Unexpected edit outside the delay"
        for phase in ["search", "holdout"]:
            m = lab.measured(files, spec, proposed, catalog.custom(files, phase, "normal", 8))
            assert m["passed"]
        print("Live Ruby model edit compiled and passed two independent replays.")
        break
    except Exception as exc:
        print("Rejected proposal", str(exc)[:160])
else:
    raise AssertionError("No passing live proposal")

# Exercise V6 with a model and the public two-file fixture, including the real Docker gates.
import tempfile
import time
from enterprise import evolve, discover, private_run

with tempfile.TemporaryDirectory() as tmp:
    private_run.ROOT = Path(tmp)
    assert model in discover.models()
    view = evolve.prepare(dict(demo=True))[0]
    session = evolve.handle(
        "start",
        dict(
            demo=True,
            token=view["token"],
            approve=True,
            mode="model",
            model=model,
            consent=True,
            minutes=8,
            attempts=2,
            goal="performance",
            load="normal",
            minimum=5,
            requests=30,
        ),
    )
    while lab.active:
        time.sleep(1)
    state = evolve.read(session["id"])
    assert state["status"] == "complete", state["phase"]
    assert len(state["trials"]) == 2
    for trial in state["trials"]:
        assert trial["source"] == model
        if trial["status"] == "Retained":
            assert trial["validation"]["passed"] and trial["gain"] >= 5
        print("V6 local model", trial["path"], trial["status"], trial.get("note", "")[:100])
    assert any("patch" in t for t in state["trials"]), "No unique edits proposed by the local model"
