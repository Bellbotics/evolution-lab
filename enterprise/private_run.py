"""Local, data-driven experiment profiles. Uploaded code runs only in the trial container."""

import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from . import catalog, runner

ROOT = Path.home() / ".evolution-lab" / "private"
LOCK = Path(__file__).with_name("java21.lock")
IMAGE = "bellbotics-offline-java:5"
PROBE = "bellbotics-probe:5"


def directory(name):
    path = ROOT / name
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def profile_path(raw):
    return ROOT / "profiles" / (digest(raw) + ".profile")


def parse(obj, *, autonomous=False):
    raw = base64.b64decode(obj["zip"], validate=True)
    if len(raw) > catalog.MAX:
        raise ValueError("Use a ZIP up to 32 MiB.")
    profile = obj.get("profile")
    saved = profile_path(raw)
    if not profile:
        if not saved.is_file():
            raise ValueError(
                "No profile matches this ZIP. Select the private JSON profile and the original, unmodified archive."
            )
        profile = saved.read_text()
    if not isinstance(profile, str) or len(profile.encode()) > 1_000_000:
        raise ValueError("Choose a private JSON profile under 1 MB.")
    try:
        p = json.loads(profile)
    except ValueError:
        raise ValueError("Choose the JSON profile, not a source file.")
    if not isinstance(p, dict) or p.get("version") != 1:
        raise ValueError("Expected a version 1 experiment profile.")
    if p.get("sha256") != digest(raw):
        raise ValueError(
            "This profile belongs to a different ZIP. Use the original download without recompressing it."
        )
    archive = catalog.unpack(raw)
    if not isinstance(p.get("include"), list) or not isinstance(p.get("overlay"), dict):
        raise ValueError("Profile needs an include list and overlay.")
    if any(not isinstance(k, str) or k not in archive for k in p["include"]):
        raise ValueError("Profile references missing source files.")
    files = {k: archive[k] for k in p["include"]}
    for path, value in p["overlay"].items():
        if not catalog.safe(path) or path in files or path == "." or not isinstance(value, str):
            raise ValueError("Profile contains an invalid or conflicting overlay path.")
        files[path] = value.encode()
    if len(files) > 6000 or sum(map(len, files.values())) > catalog.MAX:
        raise ValueError("Prepared project exceeds import limits.")
    spec = catalog.adapter(files)
    if spec.get("twin") or spec.get("language") != "java":
        raise ValueError("Use an offline Java profile with explicit HTTP cases.")
    spec["image"] = IMAGE
    onboard_validate(spec)
    files["lab.json"] = json.dumps(spec).encode()
    if autonomous:
        return saved, profile, files, spec, None
    src = files[spec["file"]].decode()
    if len(src) > 50000:
        raise ValueError("Target exceeds 50k characters.")
    candidate = src
    limit = len(src)
    edits = p.get("edits")
    if not isinstance(edits, list) or not 1 <= len(edits) <= 256:
        raise ValueError("Supply 1 to 256 ordered edits.")
    for change in reversed(edits):
        if (
            not isinstance(change, dict)
            or not isinstance(change.get("text"), str)
            or any(type(change.get(k)) is not int for k in ("start", "end"))
        ):
            raise ValueError("Invalid edit fields.")
        a, b = change["start"], change["end"]
        if not 0 <= a <= b <= limit:
            raise ValueError("Invalid edit ranges.")
        candidate = candidate[:a] + change["text"] + candidate[b:]
        limit = a
    if not candidate.strip() or candidate == src or len(candidate) > 50000:
        raise ValueError("Profile must produce a changed source file under 50k characters.")
    return saved, profile, files, spec, candidate


def onboard_validate(spec):
    from .onboard import validate

    validate(spec)
    if spec.get("database", "none") != "none" or spec.get("env"):
        raise ValueError("Private profiles use embedded fixtures and no extra environment variables.")


def local_engine():
    if not shutil.which("docker"):
        raise ValueError("Install and start Docker Desktop, then retry.")
    host = (
        runner.docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}", timeout=10)
        .decode()
        .strip()
    )
    if not host.startswith("unix://") or not os.getenv("DOCKER_HOST", "unix://").startswith("unix://"):
        raise ValueError("Choose a local Docker Desktop context.")
    runner.docker("info", "--format", "{{.ServerVersion}}", timeout=12)


def public_libraries(stop):
    cache = directory("libraries")

    def fetch(line):
        if stop.is_set():
            raise InterruptedError()
        expected, rel = line.split()
        dest = cache / Path(rel).name
        if dest.is_file() and digest(dest.read_bytes()) == expected:
            return dest
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            stage = Path(tmp) / dest.name
            subprocess.run(
                [
                    "curl",
                    "-q",
                    "--fail",
                    "--silent",
                    "--retry",
                    "2",
                    "--max-time",
                    "180",
                    "--proto",
                    "=https",
                    "https://repo.maven.apache.org/maven2/" + rel,
                    "-o",
                    str(stage),
                ],
                check=True,
                timeout=560,
            )
            if digest(stage.read_bytes()) != expected:
                raise ValueError("Public library checksum mismatch.")
            stage.replace(dest)
        return dest

    with ThreadPoolExecutor(max_workers=5) as pool:
        yield from pool.map(fetch, LOCK.read_text().splitlines())


def images(progress, stop):
    # The only inputs to both builds are versioned public files and verified public artifacts.
    progress("Checking local Docker")
    local_engine()
    progress("Verifying public Java dependencies")
    with tempfile.TemporaryDirectory() as tmp:
        ctx = Path(tmp)
        libs = ctx / "libs"
        libs.mkdir()
        libs.chmod(0o755)
        for i, src in enumerate(public_libraries(stop), 1):
            if stop.is_set():
                raise InterruptedError()
            dst = libs / src.name
            shutil.copyfile(src, dst)
            dst.chmod(0o644)
            if i % 10 == 0:
                progress(f"Verified {i} public libraries")
        (ctx / "Dockerfile").write_text(
            "FROM eclipse-temurin:21-jdk-jammy\nCOPY libs/ /opt/fixtures/\nWORKDIR /tmp\n"
        )
        progress("Building offline Java image")
        runner.docker("build", "--network=none", "-t", IMAGE, tmp, timeout=480)
    with tempfile.TemporaryDirectory() as tmp:
        for name in ["Dockerfile", "replay.py", "twin.py"]:
            path = Path(tmp) / name
            shutil.copyfile(catalog.ROOT / "probe" / name, path)
            path.chmod(0o644)
        progress("Building isolated replay driver")
        runner.docker("build", "--network=none", "-t", PROBE, tmp, timeout=360)
    local_engine()
