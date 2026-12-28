set -euo pipefail
test ! -e /out/summary.json
test ! -e control-stats.json
python3 -c 'import os; assert set(range(4))<=os.sched_getaffinity(0)'
sha256sum --check freeze.sha256
run() { taskset -c 0,1 python3 trial.py "$@"; }
for t in baseline candidate; do run verify "$t" 160; done
run compare control
python3 audit.py control
cmp holdout.json control-oracle.json
cp control-{stats,samples,pairs}.json schedule.json /out/
for t in baseline candidate; do run verify "$t" 320; done
if grep -q '"stable": true' control-stats.json; then
  run compare candidate
  python3 audit.py candidate
  cmp holdout.json candidate-oracle.json
fi
taskset -c 0,1 python3 diagnostic.py
taskset -c 0,1 python3 edges.py
python3 summarize.py /out
