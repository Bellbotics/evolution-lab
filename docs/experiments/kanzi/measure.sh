set -euo pipefail
test ! -e /out/summary.json
test ! -e control-stats.json
for t in baseline candidate; do bash verify.sh "$t"; done
bash compare.sh control
taskset -c 0,1 python3 cli_checks.py
if grep -q '"stable": true' control-stats.json; then
    bash compare.sh candidate
fi
python3 summarize.py /out
