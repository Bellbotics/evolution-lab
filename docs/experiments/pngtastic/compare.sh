set -euo pipefail
sha256sum --check freeze.sha256
taskset -c 0,1 python3 trial.py compare "$1"
python3 audit.py "$1"
cmp holdout.json "$1-oracle.json"
