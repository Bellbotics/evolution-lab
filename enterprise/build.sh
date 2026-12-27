#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker info >/dev/null
for name in probe java ruby; do
  docker build -t "bellbotics-$name:4" "$name"
done
echo 'Three V4 images ready. Open http://127.0.0.1:8787/enterprise'
