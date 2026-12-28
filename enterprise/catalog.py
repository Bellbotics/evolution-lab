"""Read project snapshots without evaluating repository-supplied code."""

import base64
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile
from urllib.parse import quote

ROOT = Path(__file__).parent
HOST = os.getenv("LAB_GITHUB_HOST", "github.com")
MAX = 32 * 1024 * 1024
REPO = r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9._-]*"


def github(method, path, body=None, binary=False):
    cmd = ["gh", "api", "--hostname", HOST, "--method", method, path]
    if body is not None:
        cmd += ["--input", "-"]
    proc = subprocess.run(
        cmd, input=json.dumps(body).encode() if body else None, capture_output=True, timeout=80
    )
    if proc.returncode:
        raise ValueError(
            "GitHub declined the request. Check gh auth status, permissions, repository and ref."
        )
    if len(proc.stdout) > MAX:
        raise ValueError("Use a smaller repository archive.")
    return proc.stdout if binary else json.loads(proc.stdout)


def safe(name):
    p = PurePosixPath(name)
    if (
        not name
        or len(name) > 350
        or p.is_absolute()
        or name != str(p)
        or ".." in p.parts
        or any(ord(c) < 32 for c in name)
        or "\\" in name
        or ":" in name
    ):
        raise ValueError("Invalid relative file path.")
    return not (
        set(p.parts)
        & {".git", ".lab", ".ssh", ".aws", ".venv", "node_modules", "target", "build", "__MACOSX"}
        or p.name.startswith(".env")
        or p.suffix.lower() in (".pem", ".p12", ".jks", ".key", ".pfx")
        or p.name in ("master.key", "credentials.yml.enc", "id_rsa", ".npmrc", ".netrc")
    )


def unpack(data):
    files = {}
    size = 0

    def add(path, content):
        nonlocal size
        if not safe(path):
            return
        size += len(content)
        if path in files or len(files) >= 6000 or size > MAX:
            raise ValueError("Duplicate paths or project exceeds 6,000 files / 32 MiB.")
        files[path] = content

    if isinstance(data, list):
        for name, blob in data:
            add(name, base64.b64decode(blob, validate=True))
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for member in z.infolist():
                if member.is_dir():
                    continue
                if (member.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Remove symbolic links before uploading.")
                if member.file_size + size > MAX:
                    raise ValueError("Expanded project exceeds 32 MiB.")
                if safe(member.filename):
                    add(member.filename, z.read(member))
    if not files:
        raise ValueError("No files to analyze.")
    top = next(iter(files)).split("/")[0] + "/"
    if all(path.startswith(top) for path in files):
        return {path[len(top) :]: v for path, v in files.items()}
    return files


def read_input(obj):
    repo = obj.get("repo", "")
    if repo:
        if not re.fullmatch(REPO, repo):
            raise ValueError("Use owner/repository.")
        ref = quote(obj.get("ref") or "HEAD", safe="")
        sha = github("GET", "repos/" + repo + "/commits/" + ref)["sha"]
        return unpack(github("GET", "repos/" + repo + "/zipball/" + sha, binary=True)), repo + "@" + sha
    return unpack(obj.get("files") or base64.b64decode(obj["zip"], validate=True)), "Local snapshot"


def inventory(files):
    sources = []
    tests = []
    endpoints = []
    deps = set()
    findings = []
    entities = []
    services = []
    for name, b in sorted(files.items()):
        if not name.endswith((".java", ".rb", ".gradle", ".kt", ".xml", ".gemspec", ".kts", "Gemfile")):
            continue
        s = b[:400000].decode(errors="replace")
        if name.endswith((".java", ".rb", ".kt")):
            sources.append(name)
            if re.search(r"(^|/)(spec|test|tests)/|(_spec.rb|_test.rb|Test.java)$", name):
                tests.append(name)
            if "@Entity" in s or "ApplicationRecord" in s:
                entities.append(name)
            if "@Service" in s or "service" in name.lower():
                services.append(name)
            for num, line in enumerate(s.splitlines(), 1):
                if re.search(
                    r"@(Get|Post|Put|Delete|Patch|Request)Mapping|^\s*(get|post|put|delete|resources|patch)\s+",
                    line,
                ):
                    endpoints.append(dict(file=name, line=num, text=line.strip()[:140]))
                for label, pattern in [
                    ("Database", "findAll\\(|\\.where\\(|\\.find_by|SELECT "),
                    ("Remote I/O", "HttpClient|Net::HTTP|RestTemplate|WebClient"),
                    ("Iteration", "for \\(|\\.each |\\.map |\\.stream\\("),
                    ("Resilience", "timeout|retry|rescue|catch \\("),
                ]:
                    if re.search(pattern, line):
                        findings.append(dict(file=name, line=num, kind=label))
        deps.update(
            re.findall(
                r"""<artifactId>([^<]{1,90})</artifactId>|gem ['"]([\w_-]+)['"]|(?:implementation|api)\s*\(?['"]([^'"]+)""",
                s,
            )
        )
    configs = [
        n
        for n in files
        if re.search(
            r"(?i)(openapi|swagger|dockerfile|compose.y|lab.json|pom.xml|build.gradle|gemfile|cases.json)",
            n,
        )
    ]
    return dict(
        files=len(files),
        sources=sources,
        tests=tests,
        endpoints=endpoints[:200],
        routeCount=len(endpoints),
        services=services,
        entities=entities,
        dependencies=sorted("".join(d) for d in deps)[:200],
        findings=findings[:200],
        findingCount=len(findings),
        configs=configs[:100],
        languages=[
            l for l, e in [("java", ".java"), ("ruby", ".rb")] if any(n.endswith(e) for n in sources)
        ],
    )


def adapter(files):
    if "lab.json" not in files:
        raise ValueError("Review the generated V5 plan to configure this snapshot.")
    spec = json.loads(files["lab.json"])
    if (
        spec["language"] not in ("java", "ruby")
        or not spec["file"].endswith((".java", ".rb"))
        or spec["file"] not in files
    ):
        raise ValueError("Select an existing Java or Ruby file in lab.json.")
    if not 1024 <= spec.get("port", 8080) <= 65535 or spec.get("port") == 9091:
        raise ValueError("Use an unprivileged port other than 9091.")
    if spec.get("twin") != "claims":
        if "cases.json" not in files or "openapi.json" not in files:
            raise ValueError("Include cases.json and openapi.json for a custom API.")
        for group in ["search", "holdout"]:
            custom(files, group, "normal", 8)
        suite = json.loads(files["cases.json"])

        def signatures(group):
            return {
                json.dumps(
                    [
                        c.get("method", "GET"),
                        c["path"],
                        c.get("headers", {}),
                        c.get("body"),
                        c.get("fault", "normal"),
                    ],
                    sort_keys=True,
                )
                for c in suite[group]
            }

        if signatures("search") & signatures("holdout"):
            raise ValueError("Supply distinct holdout examples.")
    return spec


def contract(paths, cases):
    for c in cases:
        route = c["path"].split("?")[0]
        op = c.get("method", "GET").lower()
        if (
            not route.startswith("/")
            or route.startswith("//")
            or op not in ("get", "post", "put", "delete", "patch")
        ):
            raise ValueError("Use a relative HTTP path and supported method.")
        template = next(
            (
                s
                for s in paths
                if re.fullmatch(
                    "/".join("[^/]+" if p.startswith("{") else re.escape(p) for p in s.split("/")), route
                )
                and op in paths[s]
            ),
            None,
        )
        if not template or str(c["status"]) not in paths[template][op]["responses"]:
            raise ValueError("Method, path or status missing from OpenAPI JSON.")
        if not c.get("name") or ("value" in c) == ("valueSha256" in c):
            raise ValueError("Cases need a name and exactly one expected JSON value or digest.")
        if "valueSha256" in c and (not isinstance(c["valueSha256"], str)
                                     or not re.fullmatch(r"[0-9a-f]{64}", c["valueSha256"])):
            raise ValueError("Use a lowercase SHA-256 digest of canonical JSON.")
        if "expectPage" in c:
            page = c["expectPage"]
            if ("valueSha256" not in c or not isinstance(page, dict)
                    or set(page) != {"total", "page", "rows"}
                    or any(type(v) is not int or v < 0 for v in page.values())
                    or page["page"] < 1 or page["rows"] > page["total"]):
                raise ValueError("Invalid expected pagination metadata.")


def custom(files, group, profile, count):
    cases = json.loads(files["cases.json"])[group]
    paths = json.loads(files["openapi.json"])["paths"]
    if not 1 <= len(cases) <= 60:
        raise ValueError("Supply 1–60 HTTP cases per group.")
    contract(paths, cases)
    load = [c for c in cases if c.get("load") and c.get("method", "GET") == "GET"]
    if not load:
        raise ValueError("Mark a read-only GET as load in each case group.")
    return dict(
        checks=cases,
        load=[load[i % len(load)] for i in range(count)],
        data=[],
        clients=dict(normal=2, peak=6, burst=10, slow=2)[profile],
        mode="slow" if profile == "slow" else "normal",
    )
