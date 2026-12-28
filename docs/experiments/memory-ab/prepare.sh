set -euo pipefail
sha256sum --check freeze.sha256
mkdir deps
python3 fetch.py
sha256sum --check deps.sha256
python3 -m zipfile -e source.zip .
mv jsoup-7c56eb26c8cc772c5c3d0e052dc076a128173c85 baseline
test "$(cd baseline && python3 ../fingerprint.py)" = "$(cat source.sha256)"
for t in A B; do
    sha256sum --check "$t.sha256"
    cp -R baseline "$t"
    (cd "$t" && git apply --check "../$t.patch" && git apply "../$t.patch")
done
for t in baseline A B; do
    bash build.sh "$t" >"$t.log" 2>&1 || { tail -60 "$t.log"; exit 1; }
    grep '1347 tests successful' "$t.log"
done
java -m jdk.compiler/com.sun.tools.javac.Main -cp baseline/classes -d adapter Bridge.java Corpus.java
for t in baseline A B;do
    java -cp "adapter:$t/classes" Corpus >"$t.corpus"
    cmp baseline.corpus "$t.corpus"
done
python3 equivalence.py A B >equivalence.json
