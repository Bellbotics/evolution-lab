set -euo pipefail
k=$1
cd "$k/$2"
mkdir -p classes testout
if [[ $k == barcode ]];then ln -sfn ../../../resources src/test/resources;fi
compile(){ java -XX:ActiveProcessorCount=2 -Xmx512m -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -proc:none "$@"; }
src=src/main/java
testsrc=src/test/java
if [[ $k == diff ]];then src=src; testsrc=tests; fi
compile -d classes $(find "$src" -name '*.java' ! -name module-info.java)
if test -d src/main/resources;then cp -R src/main/resources/. classes/;fi
dep=../../deps/junit.jar
more=""
args=()
if [[ $k == json ]]; then dep=$(printf "%s:" ../../deps/*.jar);args=(-javaagent:../../deps/byte-buddy-agent-1.15.10.jar);fi
if [[ $k == markdown ]];then more=../util/main/java;fi
compile -cp "classes:$dep" -d testout $(find "$testsrc" $more -name '*.java' ! -name 'module-info.java' ! -name '*Benchmark.java')
if [[ $k == diff ]];then java -ea -cp classes:testout name.fraser.neil.plaintext.diff_match_patch_test;exit;fi
java -ea -Xmx768m -XX:ActiveProcessorCount=2 "${args[@]}" -cp "classes:testout:src/test/resources:../util/main/resources:$dep" org.junit.platform.console.ConsoleLauncher execute --scan-class-path --include-classname='.*(Test|Tests|TestCase)$' --exclude-classname='.*(BlackBox.*|PerformanceTest|Benchmark.*|Abstract.*)Test.*|.*PerformanceTest|.*BlackBox.*' --fail-if-no-tests --disable-ansi-colors --details summary
