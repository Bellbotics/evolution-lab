set -euo pipefail
cd "$1/java"
mkdir classes tests
compile(){ java -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -source 11 -target 11 -proc:none "$@"; }
compile -d classes $(find src/main/java -name '*.java')
compile -cp classes:../../junit.jar -d tests $(find src/test/java -name '*.java')
java -XX:ActiveProcessorCount=2 -Xmx1500m -jar ../../junit.jar execute --class-path classes:tests:src/test/resources --scan-class-path --fail-if-no-tests --disable-ansi-colors --details tree
