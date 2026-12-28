set -euo pipefail
sha256sum --check freeze.sha256
sha256sum --check junit.sha256
sha256sum --check patch.sha256
python3 -m zipfile -e source.zip .
mv kanzi-686049110ce7250269ce261ca211af48440d6a66 baseline
test "$(cd baseline && python3 ../fingerprint.py)" = "$(cat source.sha256)"
cp -R baseline candidate
(cd candidate && git apply --check ../candidate.patch && git apply ../candidate.patch)
for t in baseline candidate; do
    bash build.sh "$t" >"$t.log" 2>&1 || { tail -40 "$t.log"; exit 1; }
    grep '76 tests successful' "$t.log"
done
java -m jdk.compiler/com.sun.tools.javac.Main -cp baseline/java/classes -d adapter Bridge.java
bash boundary.sh
