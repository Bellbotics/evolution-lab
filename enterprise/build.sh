#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker info >/dev/null
docker build -t bellbotics-probe:5 probe
for name in java ruby; do
  docker build -t "bellbotics-$name:4" "$name"
done
echo 'Three V5 images ready. Open http://127.0.0.1:8787/enterprise'
