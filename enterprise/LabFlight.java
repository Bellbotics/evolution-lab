import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import jdk.jfr.*;
import jdk.jfr.consumer.*;

/** Only installed on the separate diagnostic pass. No request bodies or arguments. */
public final class LabFlight {
    public static void premain(String ignored) {
        Thread collector = new Thread(() -> {
            try (Recording recording = new Recording()) {
                recording.enable("jdk.ExecutionSample").withPeriod(Duration.ofMillis(2)).withStackTrace();
                recording.enable("jdk.ObjectAllocationSample").withStackTrace();
                recording.enable("jdk.GarbageCollection");
                recording.setMaxSize(20L * 1024 * 1024);
                await("begin");
                recording.start();
                mark("ready");
                await("end");
                recording.stop();
                Path dump = Path.of(".flight/window.jfr");
                recording.dump(dump);
                List<String> result = new ArrayList<>();
                try (RecordingFile events = new RecordingFile(dump)) {
                    int allocations = 0;
                    int cpu = 0;
                    while (events.hasMoreEvents()) {
                        RecordedEvent ev = events.readEvent();
                        String name = ev.getEventType().getName();
                        if (name.equals("jdk.GarbageCollection")) {
                            result.add("gc " + ev.getDuration().toNanos());
                        } else if (ev.getStackTrace() != null) {
                            boolean execution = name.equals("jdk.ExecutionSample");
                            if (!execution && (++allocations - 1) % 8 != 0) continue;
                            if (execution) cpu++;
                            if (result.size() >= 6000) continue;
                            String kind = execution ? "cpu " : "allocation ";
                            String frames = ev.getStackTrace().getFrames().stream()
                                .filter(f -> f.isJavaFrame() && f.getMethod() != null).limit(64)
                                .map(f -> f.getMethod().getType().getName() + "#" +
                                    f.getMethod().getName() + ":" + f.getLineNumber())
                                .collect(java.util.stream.Collectors.joining(" "));
                            result.add(kind + frames);
                        }
                    }
                    result.add("observed " + cpu + " " + allocations);
                }
                Files.delete(dump);
                Files.write(Path.of(".flight/events"), result);
                mark("done");
            } catch (Exception ex) { ex.printStackTrace(); }
        }, "lab-flight");
        collector.setDaemon(true);
        collector.start();
    }

    private static void await(String flag) throws Exception {
        while (!Files.exists(Path.of(".flight/" + flag))) Thread.sleep(10);
    }

    private static void mark(String flag) throws Exception {
        Files.createFile(Path.of(".flight/" + flag));
    }
}
