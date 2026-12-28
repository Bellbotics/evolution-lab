set -euo pipefail
sha256sum --check freeze.sha256
sha256sum --check junit.sha256
sha256sum --check patch.sha256
python3 -m zipfile -e source.zip .
mv pngtastic-c9d23d32ba32c3f97956612e608440c61e0466e8 baseline
test "$(cd baseline && python3 ../fingerprint.py)" = "$(cat source.sha256)"
cp -R baseline candidate
(cd candidate && git apply --check ../candidate.patch && git apply ../candidate.patch)
for t in baseline candidate; do
    bash build.sh "$t" >"$t.log" 2>&1 || { tail -40 "$t.log"; exit 1; }
    grep '1 tests successful' "$t.log"
    test "$(grep -c '\.png$' "$t.log")" -eq 85
done
java -m jdk.compiler/com.sun.tools.javac.Main -cp baseline/classes -d adapter Bridge.java
