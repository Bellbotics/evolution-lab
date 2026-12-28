set -eu
for k in calc json diff markdown barcode; do
 (
 cd "$k"
 taskset -c 0,1 python3 ../trial.py compare control baseline baseline >control.log 2>&1
 python3 ../audit.py control
 cmp control-oracle.json holdout.json
 )
done
