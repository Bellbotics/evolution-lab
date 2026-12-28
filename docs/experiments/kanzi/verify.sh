set -euo pipefail
sha256sum --check freeze.sha256
for n in 103 157; do taskset -c 0,1 python3 trial.py verify "$1" "$n"; done
