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

# Offline V5 sidecar integration. Only public synthetic fixtures enter these containers.
from enterprise import runner

runner.docker("pull", "postgres:16", timeout=150)
with tempfile.TemporaryDirectory() as tmp:
    engine.HOME = Path(tmp)
    original = lab.inspect(dict(zip=base64.b64encode(raw.getvalue()).decode()))
    key = original["id"]
    draft = lab.handle("plan", dict(id=key))["draft"]
    spec = draft["lab.json"]
    spec.update(database="postgres", mocks={"/flag": {"status": 200, "value": {"ok": True}}})
    spec["tests"] = [
        "ruby",
        "-e",
        """require 'socket'
require 'net/http'
require 'json'
raise unless ENV['DATABASE_URL'].end_with?('/lab')
TCPSocket.new('127.0.0.1',5432).close
raise unless JSON.parse(Net::HTTP.get(URI('http://127.0.0.1:9091/flag'))) == {'ok'=>true}
require './status_test'
""",
    ]
    assert lab.handle("check", dict(id=key, approve=True, draft=draft))["ok"]
    configured = lab.handle("prepare", dict(id=key, draft=draft))
    job = lab.launch(dict(projects=[configured["id"]], approve=True, count=8))
    while lab.active:
        time.sleep(1)
    result = lab.read(job["id"])
    assert result["status"] == "complete", result["phase"]
    assert result["services"][0]["reservedBaseline"]["passed"]
    print("V5 database, mock GET, preflight, baseline and reserved replay passed")

with tempfile.TemporaryDirectory() as tmp:
    engine.HOME = Path(tmp)
    key = lab.inspect(dict(sample="regions"))["id"]
    draft = lab.handle("plan", dict(id=key))["draft"]
    demo = lab.handle("prepare", dict(id=key, draft=draft))
    uid = lab.launch(dict(projects=[demo["id"]], approve=True, count=24, goal="performance"))["id"]
    while lab.active:
        time.sleep(1)
    result = lab.read(uid)
    assert result["status"] == "complete", result["phase"]
    service = result["services"][0]
    assert len(service["trials"]) == 2
    assert all(t["metrics"]["passed"] for t in service["trials"])
    print("Generated directory plan and optimization", service["decision"])
