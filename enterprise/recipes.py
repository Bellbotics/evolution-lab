"""Small bounded edits. The control intentionally omits a row."""

import re


def variants(language, source):
    if language == "java":
        good = """    private List<?> rows(String owner) throws Exception {
        return (List<?>) call("bulk/" + owner);
    }"""
        wrong = good.replace('return (List<?>) call("bulk/" + owner);', "return java.util.List.of();")
    else:
        good = """  def rows(owner)
    fetch_row("bulk/#{owner}")
  end"""
        wrong = good.replace('fetch_row("bulk/#{owner}")', "[]")
    for name, block in [("Negative control · drops records", wrong), ("Batch downstream reads", good)]:
        yield name, re.sub(
            r"(?s)(BEGIN PLAN\n).*?(\n +(?:#|//) END PLAN)", lambda m: m[1] + block + m[2], source
        )


def score(m, base, goal):
    ratio = lambda k: m[k] / max(base[k], 0.0001)
    if goal == "performance":
        return ratio("p95")
    if goal == "scalability":
        return base["rps"] / max(0.001, m["rps"])
    if goal == "cost":
        return 0.75 * ratio("cpu") + 0.25 * ratio("memory")
    if goal == "resilience":
        return max(c.get("ms", 0) for c in m["checks"]) / max(
            0.001, max(c.get("ms", 0) for c in base["checks"])
        )
    if goal == "maintainability":
        return ratio("branches")
    if goal == "modernization":
        return 0.5 * ratio("branches") + 0.5 * ratio("p95")
    return 0.5 * ratio("p95") + 0.25 * ratio("cpu") + 0.25 * ratio("memory")
