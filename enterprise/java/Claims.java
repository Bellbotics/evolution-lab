package lab;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
@RestController
public class Claims {
    public static void main(String[] args) {
        SpringApplication.run(Claims.class, args);
    }

    private final HttpClient http = HttpClient.newHttpClient();
    private final ObjectMapper mapper = new ObjectMapper();

    private Object call(String path) throws Exception {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:9091/" + path))
            .timeout(Duration.ofMillis(800)).build();
        var result = http.send(request, HttpResponse.BodyHandlers.ofString());
        if (result.statusCode() != 200) throw new java.io.IOException();
        return mapper.readValue(result.body(), Object.class);
    }

    // BEGIN PLAN
    private List<?> rows(String owner) throws Exception {
        var result = new ArrayList<>();
        for (Object id : (List<?>)call("ids/" + owner))
            result.add(call("item/" + owner + "/" + id));
        return result;
    }
    // END PLAN

    private ResponseEntity<?> serve(String token, String path, String page, String key) {
        try {
            if (!Set.of("Bearer demo-a", "Bearer demo-b").contains(token))
                return ResponseEntity.status(401).body(Map.of("error","unauthorized"));
            String owner = token.substring(token.length()-1);
            if (path.equals("@receipt")) {
                if (!key.matches("[a-z0-9-]{1,40}"))
                    return ResponseEntity.badRequest().body(Map.of("error","key required"));
                return ResponseEntity.ok(call("receipt/" + owner + "/" + key));
            }
            if (!path.isEmpty()) {
                if (path.matches("C[0-9]+")) {
                    Object item = call("item/" + owner + "/" + path);
                    if (item != null) return ResponseEntity.ok(item);
                }
                return ResponseEntity.status(404).body(Map.of("error","not found"));
            }
            if (!page.matches("[1-9]"))
                return ResponseEntity.badRequest().body(Map.of("error","bad page"));
            var all = rows(owner);
            int from = Math.min(all.size(), (Integer.parseInt(page)-1)*4);
            return ResponseEntity.ok(Map.of("claims",all.subList(from,Math.min(from+4,all.size())),
                "total",all.size(),"page",Integer.parseInt(page)));
        } catch (Exception e) {
            return ResponseEntity.status(503).body(Map.of("error","unavailable"));
        }
    }
    @GetMapping({"/v1/claims","/v1/claims/{id}"})
    public ResponseEntity<?> claims(@RequestHeader(value="Authorization",defaultValue="") String token,
        @PathVariable(value="id",required=false) String id,
        @RequestParam(value="page",required=false) String page) {
        return serve(token, id == null ? "" : id, page == null ? "1" : page, "");
    }
    @PostMapping("/v1/receipts")
    public ResponseEntity<?> receipt(@RequestHeader(value="Authorization",defaultValue="") String token,
        @RequestHeader(value="Idempotency-Key",defaultValue="") String key) {
        return serve(token, "@receipt", "", key);
    }
}
