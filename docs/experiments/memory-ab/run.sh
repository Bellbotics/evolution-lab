#!/bin/bash
# Run from a fresh Git checkout. Only the results directory is committed.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
for bin in docker git curl; do command -v "$bin" >/dev/null || { echo "Missing $bin"; exit 1; }; done
test -z "$(git status --porcelain)" || { echo "Use a clean checkout"; exit 1; }
h=0642f84f5590d655aea5a5d83ac4767ac60d3042

test "$(git rev-parse "$h^{tree}")" = 55ffc8d05da12440d61770ab0af632e4a92f1f37

case "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" in unix://*) ;; *) echo 'Use a local Docker Desktop context'; exit 1;; esac
case "${DOCKER_HOST:-unix://}" in unix://*) ;; *) echo 'Unset remote DOCKER_HOST'; exit 1;; esac
test "$(docker info --format '{{.NCPU}}')" -ge 4 || { echo 'Allocate at least four CPUs in Docker Desktop'; exit 1; }
test -z "$(docker ps -q)" || { echo 'Stop other containers for this measurement'; exit 1; }
case "$(uname -m)" in arm64|aarch64) arch=arm64;; x86_64) arch=amd64;; *) exit 1;; esac
unset DOCKER_DEFAULT_PLATFORM
id=$(date -u +%Y%m%dT%H%M%SZ)
branch="results/memory-ab-$id"
folder="docs/experiments/memory-ab-runs/$id"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if command -v caffeinate >/dev/null; then caffeinate -i -w $$ & fi
mkdir "$tmp/frozen" "$tmp/reference"
git archive "$h" | tar -xf - -C "$tmp/frozen"
exp=docs/experiments/memory-ab
for f in equivalence.py portfolio.json protocol.md brief.txt memory.txt assignment.json trial.py fixture.py audit.py Bridge.java build.sh deps.sha256 fetch.py schedule.json paths.json costs.json discovery.json holdout.json freeze.sha256 Dockerfile prepare.sh measure.sh summarize.py A.patch A.sha256 B.patch B.sha256 compare.sh verify.sh Corpus.java fingerprint.py source.sha256; do
  git show "HEAD:$exp/$f" >"$tmp/$f"
done
curl --retry 2 -fsSL https://codeload.github.com/jhy/jsoup/zip/7c56eb26c8cc772c5c3d0e052dc076a128173c85 -o "$tmp/source.zip"
image="memory-ab-check:$(echo "$id"|tr A-Z a-z)"
docker build --no-cache --platform "linux/$arch" -t "$image" "$tmp"
mkdir -p "$folder"
echo "Local results: $PWD/$folder"
docker run --rm --platform "linux/$arch" --network none --cpuset-cpus 0-3 \
  --mount "type=bind,source=$PWD/$folder,target=/out" "$image"
test -s "$folder/summary.json"
docker image rm "$image" >/dev/null || true
git switch -c "$branch"
git add -- "$folder"
git -c user.name='Memory-AB Benchmark' -c user.email='memory-ab@users.noreply.github.com' commit -m "Record Memory-AB local measurement $id" -- "$folder"
echo "Saved $branch locally. If authentication fails, run git push -u origin HEAD from $PWD without repeating the benchmark."
git push -u origin HEAD
echo "https://github.com/Bellbotics/evolution-lab/tree/$branch/$folder"
