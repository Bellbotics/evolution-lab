set -euo pipefail
test ! -e /out/summary.json
java -m jdk.compiler/com.sun.tools.javac.Main -d oracle CalcReference.java
(cd calc && python3 ../calc_reference.py /out/calc-reference.json)
for k in calc json diff markdown barcode;do
 (cd "$k";for n in 103 157;do taskset -c 0,1 python3 ../trial.py verify baseline "$n";done)
done
bash control.sh
shopt -s nullglob
for k in calc json diff markdown barcode;do
 python3 measure.py "$k"
 mkdir /out/"$k"
 cp "$k"/*.decision "$k"/*.test "$k"/*.verified "$k"/*.patch "$k"/*-samples.json "$k"/*-pairs.json "$k"/*-stats.json "$k"/schedule.json /out/"$k"/
done
python3 analyze.py
cp assignment.json summary.json audit.py analyze.py /out/
