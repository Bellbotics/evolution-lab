#!/bin/bash
# Run from a fresh Git checkout. Only the results directory is committed.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
for bin in docker git curl; do command -v "$bin" >/dev/null || { echo "Missing $bin"; exit 1; }; done
test -z "$(git status --porcelain)" || { echo "Use a clean checkout"; exit 1; }
h=0642f84f5590d655aea5a5d83ac4767ac60d3042
base=0301de501173b10e594b7f93cf1f3375b69ec71d
test "$(git rev-parse "$h^{tree}")" = 55ffc8d05da12440d61770ab0af632e4a92f1f37
test "$(git rev-parse "$base^{tree}")" = 8a8a3f7303ce0a6446079be599003f61b3572f7d
case "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" in unix://*) ;; *) echo 'Use a local Docker Desktop context'; exit 1;; esac
case "${DOCKER_HOST:-unix://}" in unix://*) ;; *) echo 'Unset remote DOCKER_HOST'; exit 1;; esac
test "$(docker info --format '{{.NCPU}}')" -ge 4 || { echo 'Allocate at least four CPUs in Docker Desktop'; exit 1; }
test -z "$(docker ps -q)" || { echo 'Stop other containers for this measurement'; exit 1; }
case "$(uname -m)" in arm64|aarch64) arch=arm64;; x86_64) arch=amd64;; *) exit 1;; esac
unset DOCKER_DEFAULT_PLATFORM
id=$(date -u +%Y%m%dT%H%M%SZ)
branch="results/warehouseflow-$id"
folder="docs/experiments/warehouseflow-runs/$id"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if command -v caffeinate >/dev/null; then caffeinate -i -w $$ & fi
mkdir "$tmp/frozen" "$tmp/reference"
git archive "$h" | tar -xf - -C "$tmp/frozen"
for f in trial.py costs.json discovery.json audit.py schedule.json; do
  git show "$base:docs/experiments/warehouseflow/$f" >"$tmp/$f"
done
for f in control-oracle.json writes160.json writes320.json; do
  git show "$base:docs/experiments/warehouseflow/$f" >"$tmp/reference/$f"
done
for f in candidate.patch diagnostic.py; do
  git show "$base:docs/experiments/warehouseflow-codex/$f" >"$tmp/$f"
done
cp tools/warehouseflow-mac/{Dockerfile,prepare.sh,measure.sh,summarize.py,source.sha256} "$tmp/"
curl --retry 2 -fsSL https://codeload.github.com/marso006/WarehouseFlow/zip/ee08188f825a8e9c9aa610fb2b443230c506c0f7 -o "$tmp/source.zip"
image="warehouseflow-check:$(echo "$id"|tr A-Z a-z)"
docker build --no-cache --platform "linux/$arch" -t "$image" "$tmp"
mkdir -p "$folder"
echo "Local results: $PWD/$folder"
docker run --rm --platform "linux/$arch" --network none --cpuset-cpus 0-3 \
  --mount "type=bind,source=$PWD/$folder,target=/out" "$image"
test -s "$folder/summary.json"
docker image rm "$image" >/dev/null || true
git switch -c "$branch"
git add -- "$folder"
git -c user.name='WarehouseFlow Benchmark' -c user.email='warehouseflow@users.noreply.github.com' commit -m "Record WarehouseFlow local measurement $id" -- "$folder"
echo "Saved $branch locally. If authentication fails, run git push -u origin HEAD from $PWD without repeating the benchmark."
git push -u origin HEAD
echo "https://github.com/Bellbotics/evolution-lab/tree/$branch/$folder"
