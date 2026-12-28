"""Launch a pair of disposable containers without published ports or host mounts."""

from . import benchmark, telemetry, validation
import io
import json
import re
import secrets
import subprocess
import tarfile
import time
from .scenarios import validate

BASE = [
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--user=1000:1000",
    "--pids-limit=256",
    "--memory=1g",
    "--cpus=2",
    "--tmpfs=/tmp:rw,exec,nosuid,size=384m,mode=1777",
    "-e",
    "HOME=/tmp",
    "--log-driver=local",
    "--log-opt",
    "max-size=2m",
]


class CompilationError(ValueError):
    """A javac diagnostic emitted by the configured test/build command."""


def docker(*args, data=None, timeout=60):
    result = subprocess.run(["docker", *args], input=data, timeout=timeout, capture_output=True)
    if result.returncode:
        if args[:1] == ("exec",) and len(args) > 1 and args[1].endswith("-api"):
            diagnostics = (result.stderr + b"\n" + result.stdout).decode(errors="replace")
            errors = re.findall(r"(?m)([\w$.-]+\.java:\d+: error: [^\r\n]{1,180})", diagnostics)
            if errors:
                raise CompilationError("\n".join(errors[:4]))
        raise ValueError(
            (result.stderr or result.stdout).decode(errors="replace")[-650:] or "Docker command failed"
        )
    return result.stdout


def pack(files):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for path, content in files.items():
            info = tarfile.TarInfo(path)
            info.size = len(content)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(content))
    return out.getvalue()


def resources(app):
    out = docker(
        "exec", app, "cat", "/sys/fs/cgroup/cpu.stat", "/sys/fs/cgroup/memory.current"
    ).decode()
    return int(re.search(r"usage_usec (\d+)", out)[1]), int(out.strip().splitlines()[-1])


def probe_case(case):
    # The isolated driver receives only request data and the desired result format.
    data = {k: case[k] for k in ("method", "path", "headers", "body", "fault") if k in case}
    if "valueSha256" in case:
        data["compact"] = True
    return data


def bench(files, spec, plan=None):
    flight = bool(plan and plan.get("flight"))
    tag = "ev4-" + secrets.token_hex(6)
    app, probe = tag + "-api", tag + "-twin"
    start = time.monotonic()
    process = None
    try:
        docker(
            "run", "-d", "--pull=never", "--name", probe, *BASE, *benchmark.pin(spec, "probe"), "--network=none", "bellbotics-probe:5"
        )
        env = provision(probe, spec)
        image = spec.get("image", "bellbotics-" + spec["language"] + ":4")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*:[a-zA-Z0-9._-]+", image):
            raise ValueError("Use a prebuilt local image name:tag")
        docker(
            "run",
            "-d",
            "--pull=never",
            "--name",
            app,
            *BASE,
            *benchmark.pin(spec, "api"),
            *env,
            "--network=container:" + probe,
            "--workdir=/tmp",
            "--entrypoint=sleep",
            image,
            "360",
        )
        docker("exec", "-i", app, "tar", "-xf", "-", data=pack(files))
        for name in ["tests", "start"]:
            cmd = spec[name]
            if not (isinstance(cmd, list) and cmd and all(isinstance(x, str) for x in cmd)):
                raise ValueError("Set tests and start to command arrays in lab.json")
            if name == "tests":
                docker("exec", app, *cmd, timeout=90)
                if plan is None:
                    return {"ok": True, "seconds": round(time.monotonic() - start, 2)}
            else:
                extra = telemetry.install(docker, app, pack) if flight else []
                docker(
                    "exec", "-d", *extra, app, "sh", "-c", 'exec "$@" >/tmp/start.log 2>&1', "api", *cmd
                )
        config = dict(
            port=spec.get("port", 8080), data=plan["data"], clients=plan["clients"], mode=plan["mode"]
        )
        for field in ["checks", "load"]:
            config[field] = [
                probe_case(c)
                for c in plan[field]
            ]
        if spec.get("isolatedBench"):
            config["warmup"] = 112
        capture = plan.get("capture", [])
        config["checks"].extend({"path": path} for path in capture)
        process = subprocess.Popen(
            ["docker", "exec", "-i", probe, "python", "replay.py"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        import selectors

        with selectors.DefaultSelector() as sel:
            sel.register(process.stdout, selectors.EVENT_READ)
            process.stdin.write(json.dumps(config).encode() + b"\n")
            process.stdin.flush()
            if not sel.select(110):
                raise TimeoutError("API startup or checks exceeded 110s")
            line = process.stdout.readline()
        if not line:
            detail = process.stderr.read().decode(errors="replace")[-280:]
            try:
                detail += " " + docker("exec", app, "tail", "-c", "480", "/tmp/start.log").decode(
                    errors="replace"
                )
            except Exception:
                pass
            raise ValueError(detail)
        observed = json.loads(line)
        if flight:
            telemetry.signal(docker, app, True)
            offset = int(docker("exec", app, "stat", "-c", "%s", "/tmp/start.log"))
        cpu, mem = resources(app)
        output, err = process.communicate(input=b"go\n", timeout=100)
        end, mem2 = resources(app)
        if process.returncode:
            raise ValueError(err.decode(errors="replace")[-320:])
        references = {}
        if capture:
            start_ref = len(plan["checks"])
            extra = observed["checks"][start_ref:]
            observed["checks"] = observed["checks"][:start_ref]
            for path, response in zip(capture, extra, strict=True):
                if response["status"] != 200 or response.get("mime") != "application/json":
                    raise ValueError("Generated page failed baseline checks")
                references[path] = json.dumps(response["value"], separators=(",", ":")).encode()
        result = validate(
            plan, observed, json.loads(output), time.monotonic() - start, max(mem, mem2), end - cpu
        )
        if flight:
            telemetry.signal(docker, app, False)
            cap = "67108864" if plan.get("attribution") else "16777216"
            events = docker("exec", app, "head", "-c", cap, ".flight/events").decode(
                errors="replace"
            )
            log = docker(
                "exec", app, "sh", "-c", f"tail -c +{offset+1} /tmp/start.log | head -c 4000000"
            ).decode(errors="replace")
            result["telemetry"] = telemetry.summary(events, log)
            if plan.get("attribution"):
                from .attribution import summarize
                result["telemetry"]["attribution"] = summarize(events, files)
            startup = docker("exec", app, "head", "-c", "1000000", "/tmp/start.log")
            result["telemetry"]["plans"] = validation.plans(startup.decode(errors="replace"))
            if spec.get("database") == "postgres":
                from .autonomy import plans
                result["telemetry"]["postgres"] = plans(startup.decode(errors="replace"))
        if capture:
            result["references"] = references
        return result
    finally:
        if process and process.poll() is None:
            process.kill()
            process.wait()
        for name in [app, probe + "-pg", probe]:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=20)


def provision(probe, spec):
    """Only the shared loopback interface is reachable. No external ports or volumes."""
    if spec.get("mocks"):
        docker(
            "exec",
            "-i",
            probe,
            "python",
            "-c",
            "import sys;open('/tmp/routes.json','wb').write(sys.stdin.buffer.read())",
            data=json.dumps(spec["mocks"]).encode(),
        )
    env = dict(spec.get("env", {}))
    if spec.get("database") == "postgres":
        db = probe + "-pg"
        docker(
            "run",
            "-d",
            "--pull=never",
            "--name",
            db,
            *BASE,
            *benchmark.pin(spec, "postgres"),
            "--network=container:" + probe,
            "--tmpfs=/var/run/postgresql:rw,nosuid,size=2m,uid=1000,gid=1000,mode=0770",
            "--tmpfs=/var/lib/postgresql/data:rw,nosuid,size=768m,uid=1000,gid=1000,mode=0700",
            "-e",
            "POSTGRES_HOST_AUTH_METHOD=trust",
            "-e",
            "POSTGRES_DB=lab",
            "postgres:16",
            "postgres",
            "-c",
            "listen_addresses=127.0.0.1",
        )
        docker(
            "exec",
            db,
            "sh",
            "-ec",
            "until pg_isready -h 127.0.0.1 -U postgres -d lab; do sleep 1; done",
            timeout=35,
        )
        env.setdefault("DATABASE_URL", "postgresql://postgres@127.0.0.1:5432/lab")
        if spec["language"] == "java":
            env.setdefault("SPRING_DATASOURCE_URL", "jdbc:postgresql://127.0.0.1:5432/lab")
            env.setdefault("SPRING_DATASOURCE_USERNAME", "postgres")
    return [part for key, value in env.items() for part in ("-e", key + "=" + value)]
