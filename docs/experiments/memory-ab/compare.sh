set -euo pipefail
sha256sum -c freeze.sha256
taskset -c 0,1 python3 trial.py compare "$1" "$2" "$3"
python3 audit.py "$1"
cmp holdout.json "$1-oracle.json"
