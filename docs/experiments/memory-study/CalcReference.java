import java.nio.file.*;
import java.util.regex.*;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.nio.charset.StandardCharsets;

// Standalone fixture oracle. No application or candidate classes on this classpath.
public final class CalcReference {
    static final Pattern TRIG = Pattern.compile("sin\\(x\\+([0-9]+)\\)\\*cos\\(x\\)\\+sqrt\\(1\\+x\\)");
    static final Pattern POWER = Pattern.compile("\\(([0-9]+)\\+x\\)\\^2/\\(x\\+1\\)\\+log\\(1\\+x\\)");
    public static void main(String[] files) throws Exception {
        for (String file : files) {
            Path path = Path.of(file);
            boolean trig = path.getFileName().toString().startsWith("trig-");
            StringBuilder buffer = new StringBuilder();
            for (String line : Files.readAllLines(path)) {
                Matcher m = (trig ? TRIG : POWER).matcher(line);
                if (!m.matches()) throw new IllegalArgumentException(file);
                double i = Integer.parseInt(m.group(1));
                for (double x = 1; x <= 4; x++) {
                    double result = trig ? Math.sin(x+i)*Math.cos(x)+Math.sqrt(1+x)
                        : Math.pow(i+x,2)/(x+1)+Math.log(1+x);
                    if (!Double.isFinite(result)) throw new ArithmeticException(file);
                    buffer.append(result).append(';');
                }
            }
            byte[] bytes = buffer.toString().getBytes(StandardCharsets.UTF_8);
            String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
            System.out.println(file+" "+bytes.length+" "+hash);
        }
    }
}
