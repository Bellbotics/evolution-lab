set -euo pipefail
rev=ee08188f825a8e9c9aa610fb2b443230c506c0f7
python3 -m zipfile -e source.zip .
mkdir baseline
cp -R "WarehouseFlow-$rev/src" "WarehouseFlow-$rev/pom.xml" baseline/
(cd baseline && sha256sum --quiet -c ../source.sha256)
echo 'd161181fdab4e2baf161d25f0a2da353eea87f2c593f4572db025a9d2774a155  candidate.patch' | sha256sum -c -
cp -R baseline candidate
(cd candidate && git apply --check ../candidate.patch && git apply ../candidate.patch)
for t in baseline candidate; do
  (cd "$t" && mvn -B -ntp clean package >../"$t.build" 2>&1) || { tail -60 "$t.build"; exit 1; }
  grep 'Tests run: 1, Failures: 0, Errors: 0, Skipped: 0' "$t.build"
done
