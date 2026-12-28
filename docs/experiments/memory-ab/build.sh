set -euo pipefail
cd "$1"
mkdir -p classes tests
cpj=$(printf "%s:" ../deps/*.jar)
compile(){ java -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 -proc:none "$@"; }
compile -cp "$cpj" -d classes $(find src/main/java -name '*.java')
compile -cp "classes:$cpj" -d tests $(find src/test/java -name '*.java')
java -Xss640k -Xmx1250m -XX:ActiveProcessorCount=2 -cp 'classes:tests:src/test/resources:../deps/*' org.junit.platform.console.ConsoleLauncher execute --scan-class-path --include-classname=".*(Test|Tests|IT)$" --fail-if-no-tests --disable-ansi-colors --details summary
