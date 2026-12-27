"""Build a local, offline Maven runner from a reviewed, project-specific artifact directory."""

import argparse
from pathlib import Path
import subprocess
import tarfile
import io

RECIPE = b"""FROM maven:3.9-eclipse-temurin-21
COPY repository/ /opt/offline/
ENV MAVEN_OPTS="-Duser.home=/tmp -Dmaven.repo.local=/opt/offline"
WORKDIR /tmp
"""


def context(directory, stream):
    count = 0
    with tarfile.open(fileobj=stream, mode="w|") as tar:
        info = tarfile.TarInfo("Dockerfile")
        info.size = len(RECIPE)
        tar.addfile(info, io.BytesIO(RECIPE))
        for path in directory.rglob("*"):
            if path.is_symlink():
                raise ValueError("Remove symlinks from the cache copy.")
            if not path.is_file() or path.suffix not in (".jar", ".pom", ".module"):
                continue
            relative = path.relative_to(directory)
            if len(relative.parts) < 4 or any(p.startswith(".") for p in relative.parts):
                continue
            obj = tarfile.TarInfo("repository/" + relative.as_posix())
            obj.size = path.stat().st_size
            with path.open("rb") as f:
                tar.addfile(obj, f)
            count += 1
    if not count:
        raise ValueError("No Maven artifact layout found.")
    return count


if __name__ == "__main__":
    import tempfile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "repository", type=Path, help="Reviewed dependency-only directory, never a source tree"
    )
    args = parser.parse_args()
    with tempfile.TemporaryFile() as stream:
        print("Packaging", context(args.repository, stream), "cached artifacts", flush=True)
        stream.seek(0)
        subprocess.run(
            ["docker", "build", "--network=none", "-t", "evolution-local:5", "-"],
            stdin=stream,
            check=True,
        )
