set -euo pipefail
test ! -e /out/summary.json
test ! -e control-stats.json
for t in baseline B A; do bash verify.sh "$t"; done
run_pair(){
    bash compare.sh "$1" "$2" "$3"
    cp "$1"-{stats,samples,pairs}.json /out/
}
run_pair control baseline baseline
if grep -q '"stable": true' control-stats.json; then
    run_pair stockB baseline B
    run_pair stockA baseline A
    run_pair direct A B
fi
python3 summarize.py /out
