from pathlib import Path
import subprocess,concurrent.futures
def fetch(line):
 name=Path(line.split()[1])
 if name.exists():return
 if name.stem=='junit':item='org/junit/platform/junit-platform-console-standalone/1.11.4/junit-platform-console-standalone-1.11.4.jar'
 else:
  key,version=name.stem.rsplit('-',1)
  group={'accessors-smart':'net/minidev','json-smart':'net/minidev','asm':'org/ow2/asm','byte-buddy':'net/bytebuddy','byte-buddy-agent':'net/bytebuddy','json-path':'com/jayway/jsonpath','mockito-core':'org/mockito','objenesis':'org/objenesis','slf4j-api':'org/slf4j'}[key]
  item=f'{group}/{key}/{version}/{name.name}'
 subprocess.run(['curl','--retry','2','-fsSL','https://repo.maven.apache.org/maven2/'+item,'-o',name],check=True)
Path('deps').mkdir(exist_ok=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,Path('deps.sha256').read_text().splitlines()))
