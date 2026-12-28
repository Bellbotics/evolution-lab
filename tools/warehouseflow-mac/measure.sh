set -euo pipefail
# The frozen H2 fixture uses a zone-less TIMESTAMP. Preserve the original JVM zone.
export JDK_JAVA_OPTIONS="-Duser.timezone=America/New_York"
test ! -e /out/summary.json
test ! -e control-stats.json
python3 -c 'import os; assert set(range(4))<=os.sched_getaffinity(0)'
run() { taskset -c 0,1 python3 trial.py "$@"; }
for t in baseline candidate; do run verify "$t" 160; done
cmp writes160.json reference/writes160.json
run compare control
python3 audit.py control
cmp control-oracle.json reference/control-oracle.json
cp control-{stats,samples,pairs}.json schedule.json /out/
for t in baseline candidate; do run verify "$t" 320; done
cmp writes320.json reference/writes320.json
if python3 -c 'import json,sys;sys.exit(0 if json.load(open("control-stats.json"))["stable"] else 1)'; then
  run compare candidate
  python3 audit.py candidate
  cmp candidate-oracle.json reference/control-oracle.json
fi
taskset -c 0,1 python3 diagnostic.py
python3 summarize.py /out
