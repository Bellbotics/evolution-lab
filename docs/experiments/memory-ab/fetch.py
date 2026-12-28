import subprocess,concurrent.futures
v="9.4.56.v20240826"
lib=["org/eclipse/jetty/jetty-"+key+"/"+v+"/jetty-"+key+"-"+v for key in "client http io proxy security server servlet util util-ajax xml".split()]
lib+=['javax/servlet/javax.servlet-api/3.1.0/javax.servlet-api-3.1.0','org/jspecify/jspecify/1.0.0/jspecify-1.0.0','com/google/code/gson/gson/2.11.0/gson-2.11.0','org/junit/platform/junit-platform-console-standalone/1.11.3/junit-platform-console-standalone-1.11.3']
def fetch(p):
 subprocess.run(['curl','--retry','2','-fsSL','https://repo.maven.apache.org/maven2/'+p+'.jar','-o','deps/'+p.split('/')[-1]+'.jar'],check=True)
with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(fetch,lib))
