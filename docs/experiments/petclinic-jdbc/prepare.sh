set -euo pipefail
rev=26a80b7a510af1fda0acdfb45d65aa480bdb7607
python3 -m zipfile -e source.zip .
mkdir baseline
cp -R "spring-petclinic-rest-$rev/src" "spring-petclinic-rest-$rev/pom.xml" baseline/
(cd baseline && sha256sum --quiet -c ../source.sha256)
sha256sum -c freeze.sha256
sha256sum -c patch.sha256
cp -R baseline candidate
(cd candidate && git apply --check ../candidate.patch && git apply ../candidate.patch)
for t in baseline candidate; do
  (cd "$t" && mvn -B -ntp clean package -Djacoco.skip=true >../"$t.build" 2>&1) || { tail -60 "$t.build"; exit 1; }
  grep 'Tests run: 180, Failures: 0, Errors: 0, Skipped: 0' "$t.build"
done
