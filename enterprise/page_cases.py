"""Freeze verified local V7 page responses as compact, deterministic GET cases."""
import argparse
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .probe.replay import compact


def freeze(path, body, family, total, page, size):
    url = urlsplit(path)
    query = parse_qs(url.query, keep_blank_values=True)
    if url.scheme or url.netloc or not path.startswith("/") or path.startswith("//") or url.fragment:
        raise ValueError("Use a relative API path")
    if not family or total < 0 or page < 1 or size < 0 or len(body) > 262144:
        raise ValueError("Check family, response size and pagination bounds")
    if query.get("page") != [str(page)] or query.get("per_page") != [str(size)]:
        raise ValueError("Path must specify the expected page and per_page exactly once")
    expected = dict(total=total, page=page, rows=max(0, min(size, total - (page - 1) * size)))
    value = json.loads(body)
    summary = compact(value)
    if summary.get("page") != expected or value["meta"]["pagination"].get("perPage") != size:
        raise ValueError("Baseline response does not match fixture cardinality or page bounds")
    return dict(name=f"{family} · page {page} · {size} per page", path=path, family=family,
                status=200, load=expected["rows"] > 0, valueSha256=summary["valueSha256"],
                expectPage=expected, referenceBytes=len(body))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("path")
    parser.add_argument("family")
    for key in ("total", "page", "size"):
        parser.add_argument(key, type=int)
    args = parser.parse_args()
    print(json.dumps(freeze(args.path, args.file.read_bytes(), args.family,
                            args.total, args.page, args.size), indent=2))
