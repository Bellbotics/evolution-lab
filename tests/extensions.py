"""Exercise imported Rails HTTP contracts with a clean checkout and Docker images."""

from pathlib import Path
import io
import base64
import json
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from enterprise import lab
import engine

with tempfile.TemporaryDirectory() as tmp:
    engine.HOME = Path(tmp)
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as z:
        for path in Path("enterprise/example").iterdir():
            z.write(path, "custom/" + path.name)
    parsed = lab.inspect(dict(zip=base64.b64encode(raw.getvalue()).decode()))
    assert parsed["ready"], parsed
    winner = parsed["target"].replace("sleep 0.035", "sleep 0.001")
    u = lab.launch(
        dict(projects=[parsed["id"]], candidate=winner, goal="performance", count=16, approve=True)
    )["id"]
    while lab.active:
        time.sleep(1)
    r = lab.read(u)
    assert r["status"] == "complete", r["phase"]
    service = r["services"][0]
    assert service.get("winner") == winner, service["decision"]
    print("ZIP adapter, detached tests, OpenAPI and custom holdout passed", service["gain"])
