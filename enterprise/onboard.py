"""Offline project planning. Never execute a build or resolve remote artifacts during inspection."""

import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET


def xml(data):
    if b"\0" in data or re.search(rb"<!\s*(?:ENTITY|DOCTYPE)", data, re.I):
        raise ValueError("Use UTF-8 XML without a DTD.")
    return ET.fromstring(data.decode("utf-8-sig"))


def reports(documents):
    if not 1 <= len(documents) <= 100 or sum(map(len, documents)) > 16000000:
        raise ValueError("Select 1–100 JUnit XML reports, up to 16 MB total.")
    counts = dict(total=0, failed=0, skipped=0, failures={})
    seen = set()
    for doc in documents:
        root = xml(doc.encode())
        if root.tag not in ("testsuite", "testsuites") or root.find(".//testcase") is None:
            raise ValueError("Expected JUnit XML with test cases.")
        for case in root.iter("testcase"):
            name = case.get("classname", "unknown")[:240]
            key = (name, case.get("name"))
            if key in seen:
                raise ValueError("Duplicate case. Select reports from one run only.")
            seen.add(key)
            counts["total"] += 1
            if case.find("error") is not None or case.find("failure") is not None:
                counts["failed"] += 1
                counts["failures"][name] = counts["failures"].get(name, 0) + 1
            elif case.find("skipped") is not None:
                counts["skipped"] += 1
    counts["passed"] = counts["total"] - counts["failed"] - counts["skipped"]
    return counts


def maven(files):
    projects = {}
    problems = []
    for path, raw in files.items():
        if path.split("/")[-1] != "pom.xml":
            continue
        try:
            root = xml(raw)
            for node in root.iter():
                node.tag = node.tag.split("}")[-1]
            projects[path] = root
        except (ET.ParseError, ValueError):
            problems.append("Cannot parse " + path)
    props = {}
    local = set()
    for path, root in projects.items():
        props[path] = {e.tag: e.text or "" for e in root.findall("properties/*")}
        local.add(
            (root.findtext("groupId") or root.findtext("parent/groupId"), root.findtext("artifactId"))
        )
    rows = {}
    for path, root in sorted(projects.items()):
        scope = {**props.get("pom.xml", {}), **props[path]}
        for node in root.findall("parent") + root.findall("dependencies/dependency"):
            group, artifact, version = [
                (node.findtext(k) or "").strip() for k in ("groupId", "artifactId", "version")
            ]
            if (group, artifact) in local:
                continue
            version = scope.get(version[2:-1], version) if version.startswith("${") else version
            state = "Managed or unresolved"
            kind = "pom" if node.tag == "parent" else node.findtext("type", "jar")
            if all(
                re.fullmatch("[a-zA-Z0-9_][a-zA-Z0-9_.+-]*", s)
                for s in (group, artifact, version, kind)
            ) and all(group.split(".")):
                rel = (
                    Path(*group.split("."))
                    / artifact
                    / version
                    / (artifact + "-" + version + "." + kind)
                )
                try:
                    present = (Path.home() / ".m2/repository" / rel).is_file()
                except OSError:
                    present = False
                state = "Cached locally" if present else "Absent locally"
            key = ":".join((group, artifact, version or "?"))
            rows[key] = dict(
                name=key,
                state=state,
                parent=node.tag == "parent" or rows.get(key, {}).get("parent", False),
            )
    return sorted(rows.values(), key=lambda r: not r["parent"]), problems


def routes(files):
    found = []
    for path, raw in sorted(files.items()):
        if "/test/" in "/" + path:
            continue
        text = raw[:400000].decode(errors="replace")
        if path.endswith(".java"):
            parts = re.split(r"\bclass\s+\w+", text, 1)
            if len(parts) < 2:
                continue
            prefix = re.search(r'@RequestMapping\s*\(\s*(?:(?:path|value)\s*=\s*)?"([^"]+)"', parts[0])
            for ann in re.findall(r"@GetMapping\s*(?:\(([^)]*)\))?", parts[1]):
                if "text/csv" in ann:
                    continue
                route = re.search(r'(?:^\s*|(?:path|value)\s*=\s*)\{?\s*"(/[^"]*)"', ann)
                if ann.strip() and not route:
                    continue
                found.append(
                    "/"
                    + (
                        "/".join(
                            [
                                prefix[1].strip("/") if prefix else "",
                                route[1].strip("/") if route else "",
                            ]
                        )
                    ).strip("/")
                )
        elif path.endswith("routes.rb"):
            found.extend(re.findall(r"""^\s*get\s+['"](/[^'"]*)""", text, re.M))
    return sorted(
        set(r for r in found if re.fullmatch(r"/[\w./:{}-]*", r)),
        key=lambda r: ("internal" in r, "{" not in r, len(r), r),
    )


def propose(lang, source):
    # Apply just one mechanical change. Execution gates decide if it is useful.
    if lang == "java":
        copy = re.sub(
            r"(?<![.\w])([a-zA-Z_]\w*)\.stream\(\)\.collect\((?:Collectors\.)?toList\(\)\)",
            r"new java.util.ArrayList<>(\1)",
            source,
            count=1,
        )
        if copy != source:
            return copy
        pattern = r'\.replaceAll\(("[a-zA-Z0-9 _/-]+"),\s*("[a-zA-Z0-9 _/-]*")\)'
        return re.sub(pattern, r".replace(\1, \2)", source, count=1)
    return re.sub(r"\.select\s*\{([^{}\n]+)\}\.first\b(?!\()", r".find {\1}", source, count=1)


def plan(files, info):
    pom = "pom.xml" in files
    gradle = any(x in files for x in ["build.gradle", "build.gradle.kts"])
    ruby = "Gemfile" in files or "config.ru" in files
    lang = "ruby" if ruby and not (pom or gradle) else "java"
    if lang not in info["languages"]:
        if "ruby" not in info["languages"]:
            return None
        lang = "ruby"
    deps, notes = maven(files)
    modules = []
    image = "evolution-local:5"
    if pom:
        build = "Maven"
        modules = [k[:-8] for k in sorted(files) if k.endswith("/pom.xml")]
        module = next(
            (
                m
                for m in sorted(
                    modules,
                    key=lambda p: (bool(re.search(r"mock|fixture|test|example", p, re.I)), len(p)),
                )
                if any(
                    k.startswith(m + "/src/main/")
                    and k.endswith(".java")
                    and b"@SpringBootApplication" in v
                    for k, v in files.items()
                )
            ),
            None,
        )
        tests = ["mvn", "-B", "-o", "package"]
        if module and re.fullmatch(r"[\w][\w/-]*", module):
            tests += ["-pl", module, "-am"]
        else:
            module = None
        start = [
            "sh",
            "-ec",
            "exec java -jar " + (module + "/" if module else "") + "target/*.jar --server.port=8080",
        ]
    elif gradle:
        build = "Gradle"
        tests = ["gradle", "--offline", "test", "bootJar"]
        start = ["sh", "-ec", "exec java -jar build/libs/*.jar --server.port=8080"]
    elif lang == "ruby":
        build = "Bundler"
        tests = (
            ["bundle", "exec", "rspec"]
            if any(k.startswith("spec/") for k in files)
            else ["bundle", "exec", "rails", "test"]
        )
        start = ["bundle", "exec", "puma", "-b", "tcp://127.0.0.1:8080", "config.ru"]
    else:
        build = "Java"
        tests = ["sh", "-ec", "javac *.java"]
        start = ["java", "Main"]
        notes.append("No build manifest. Replace both commands with the project entry points.")
    if not pom:
        deps = [
            dict(name=d, state="Check offline in image", parent=False) for d in info["dependencies"]
        ]
    choices = []
    for path in info["sources"]:
        if (
            not path.endswith(".java" if lang == "java" else ".rb")
            or path in info["tests"]
            or len(files[path]) > 50000
            or not re.fullmatch(r"[\w./-]+", path)
        ):
            continue
        src = files[path].decode(errors="replace")
        choices.append(
            (propose(lang, src) == src, "Controller" not in path and "controller" not in path, path)
        )
    if not choices:
        return None
    choices.sort()
    hints = routes(files)
    spec = dict(
        language=lang,
        file=choices[0][2],
        port=8080,
        image=image,
        tests=tests,
        start=start,
        database="none",
        mocks={},
        env={},
    )
    suite = {}
    template = re.sub(r":(\w+)", r"{\1}", hints[0] if hints else "/status")
    for i, group in enumerate(("search", "holdout")):
        url = re.sub(r"\{[^}]+\}", str(i + 1), template)
        if url == template:
            url += "?sample=" + str(i + 1)
        suite[group] = [
            dict(
                name=group, path=url, status=200, value={"REPLACE_WITH_EXPECTED_JSON": True}, load=True
            )
        ]
    contract = {
        "openapi": "3.0.3",
        "info": {"title": "Local replay", "version": "1"},
        "paths": {template: {"get": {"responses": {"200": {"description": "Expected JSON"}}}}},
    }
    params = [
        dict(name=name, **{"in": "path", "required": True, "schema": {"type": "string"}})
        for name in re.findall(r"\{([^}]+)\}", template)
    ]
    if params:
        contract["paths"][template]["get"]["parameters"] = params
    draft = {"lab.json": spec, "cases.json": suite, "openapi.json": contract}
    for k in draft:
        if k in files:
            try:
                parsed = json.loads(files[k])
                if not isinstance(parsed, dict):
                    raise ValueError()
                draft[k] = parsed
            except ValueError:
                notes.append("Replace invalid " + k)
    return dict(
        build=build,
        modules=modules,
        dependencies=deps,
        notes=notes,
        routes=hints,
        targets=[x[2] for x in choices],
        edits=[x[2] for x in choices if not x[0]],
        draft=draft,
    )


def validate(spec):
    if spec.get("database", "none") not in ("none", "postgres"):
        raise ValueError("Choose none or postgres.")
    if spec.get("database") == "postgres" and spec.get("port") == 5432:
        raise ValueError("Reserve port 5432 for Postgres.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*:[a-zA-Z0-9._-]+", spec.get("image", "local:5")):
        raise ValueError("Use a local image name:tag.")
    for field in ["start", "tests"]:
        if (
            not isinstance(spec.get(field), list)
            or not spec[field]
            or not all(isinstance(x, str) and x for x in spec[field])
        ):
            raise ValueError("Supply " + field + " as a command array.")
    for key, value in spec.get("env", {}).items():
        if not re.fullmatch("[A-Z_][A-Z_0-9]*", key) or not isinstance(value, str):
            raise ValueError("Use uppercase environment keys and string values.")
    for path, response in spec.get("mocks", {}).items():
        if not path.startswith("/") or not 100 <= response["status"] <= 599 or "value" not in response:
            raise ValueError("Mocks need a relative path, status and JSON value.")
