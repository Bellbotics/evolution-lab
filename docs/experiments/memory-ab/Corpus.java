import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
public class Corpus {
    public static void main(String[] args) throws Exception {
        try (java.util.stream.Stream<Path> paths = Files.list(Paths.get("baseline/src/test/resources/htmltests"))) {
            for(Path p:(Iterable<Path>)paths.sorted()::iterator) {
                if (!p.toString().endsWith(".html")) continue;
                byte[] source=Files.readAllBytes(p);
                for(String op:new String[]{"render","text","select","clean","xml"}) {
                    byte[] bytes=Bridge.process(op+"-sample",source);
                    System.out.println(p.getFileName()+" "+op+" "+bytes.length+" "+
                        Base64.getEncoder().encodeToString(MessageDigest.getInstance("SHA-256").digest(bytes)));
                }
            }
        }
    }
}
