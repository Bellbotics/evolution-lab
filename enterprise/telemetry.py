"""Runtime signals are collected in an independent run outside scored trials."""

from collections import Counter
from pathlib import Path
import re

OPTIONS = (
    "-javaagent:.flight/agent.jar -Dlab.plans=true -Dspring.jpa.properties.hibernate.generate_statistics=true "
    "-Dspring.jpa.show-sql=true -Dlogging.level.org.hibernate.SQL=DEBUG "
    "-Dlogging.level.org.hibernate.engine.internal.StatisticalLoggingSessionEventListener=INFO"
)
BUILD = """set -eu
mkdir .flight
javac -proc:none -d .flight LabFlight.java
printf 'Premain-Class: LabFlight\n' > .flight/manifest
jar cfm .flight/agent.jar .flight/manifest -C .flight LabFlight.class
"""


def install(docker, app, pack):
    docker(
        "exec",
        "-i",
        app,
        "tar",
        "-xf",
        "-",
        data=pack({"LabFlight.java": Path(__file__).with_name("LabFlight.java").read_bytes()}),
    )
    docker("exec", app, "sh", "-ec", BUILD)
    return ["-e", "JAVA_TOOL_OPTIONS=" + OPTIONS]


def signal(docker, app, begin):
    send, ack = ("begin", "ready") if begin else ("end", "done")
    docker(
        "exec",
        app,
        "sh",
        "-ec",
        f"touch .flight/{send}; for i in $(seq 1 300); do test ! -f .flight/{ack} || exit 0; sleep .05; done; exit 1",
        timeout=22,
    )


def summary(events, log):
    frames = Counter()
    alloc = Counter()
    stacks = Counter()
    samples = 0
    gc = 0
    for line in events.splitlines():
        kind, _, data = line.partition(" ")
        if kind == "gc":
            gc += int(data)
            continue
        if kind not in ("allocation", "cpu"):
            continue
        stack = data.split()
        if kind == "cpu":
            samples += 1
        relevant = [
            f
            for f in stack
            if not f.startswith(
                ("java.", "jdk.", "sun.", "LabFlight#", "org.springframework.", "org.apache.")
            )
        ]
        (frames if kind == "cpu" else alloc).update(dict.fromkeys(relevant, 1))
        if kind == "cpu" and relevant:
            stacks[" ← ".join(relevant[:4])] += 1
    statements = re.findall(r"([\d,]+) nanoseconds spent executing (\d+) JDBC statements?", log)
    queries = Counter(
        x.upper()
        for x in re.findall(r"(?im)hibernate(?:\.SQL)?\s*:\s*(select|insert|update|delete)\b", log)
    )
    return dict(
        samples=samples,
        cpu=frames.most_common(1500),
        allocation=alloc.most_common(500),
        gcMs=round(gc / 1e6, 3),
        traces=stacks.most_common(8),
        jdbc=sum(int(n) for _, n in statements) if statements else None,
        jdbcMs=(
            round(sum(int(ns.replace(",", "")) for ns, _ in statements) / 1e6, 3)
            if statements
            else None
        ),
        sql=dict(queries),
    )
