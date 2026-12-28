set -euo pipefail
t=$1
mkdir -p "$t/classes" "$t/tests"
cd "$t"
compile(){ java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -proc:none "$@"; }
compile -cp lib/ant.jar -d classes $(find src/main/java -name '*.java')
compile -cp classes:../junit.jar -d tests $(find src/main/test -name '*.java')
java -jar ../junit.jar execute --class-path classes:tests --scan-class-path --fail-if-no-tests --disable-ansi-colors --details summary
