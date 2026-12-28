set -euo pipefail
java -m jdk.compiler/com.sun.tools.javac.Main -cp baseline/java/classes -d boundary Boundary.java
for t in baseline candidate;do
    java -cp "boundary:$t/java/classes" Boundary >"$t.boundary"
done
cmp baseline.boundary candidate.boundary
cat baseline.boundary
