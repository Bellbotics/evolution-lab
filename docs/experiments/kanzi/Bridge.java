import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import com.sun.net.httpserver.HttpServer;
import io.github.flanglet.kanzi.io.CompressedOutputStream;
import io.github.flanglet.kanzi.io.CompressedInputStream;

public final class Bridge {
    static byte[] compress(String key, byte[] input) throws Exception {
        Map<String,Object> ctx = new HashMap<>();
        String preset = key.split("-")[1];
        switch(preset) {
            case "1": ctx.put("transform","LZF"); ctx.put("entropy","NONE"); break;
            case "3": ctx.put("transform","TEXT+UTF+PACK+MM+LZX"); ctx.put("entropy","HUFFMAN"); break;
            case "5": ctx.put("transform","LZP+TEXT+UTF+BWT+FRZRLT"); ctx.put("entropy","ANS0"); break;
            default: throw new IllegalArgumentException();
        }
        ctx.put("jobs",1);
        ctx.put("blockSize",65536);
        ctx.put("fileSize",(long)input.length);
        ctx.put("checksum",32);
        ByteArrayOutputStream sink = new ByteArrayOutputStream();
        try (CompressedOutputStream stream = new CompressedOutputStream(sink,ctx)) {
            stream.write(input);
        }
        return sink.toByteArray();
    }

    static byte[] process(String key, byte[] input) throws Exception {
        if(key.startsWith("encode-")) return compress(key,input);
        try (CompressedInputStream stream = new CompressedInputStream(
                new ByteArrayInputStream(input),new HashMap<>())) {
            return stream.readAllBytes();
        }
    }
    public static void main(String[] args) throws Exception {
        Map<String,byte[]> files=new HashMap<>();
        try (DirectoryStream<Path> paths=Files.newDirectoryStream(Paths.get(args[1]),"*.bin")) {
            for (Path p:paths) {
                String name=p.getFileName().toString();
                byte[] input=Files.readAllBytes(p);
                files.put(name,input);
                String decode=name.replace("encode-","decode-");
                files.put(decode,compress(name,input));
            }
        }
        HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",Integer.parseInt(args[0])),64);
        server.createContext("/", x->{
            try {
                String k=x.getRequestURI().getPath().substring(1);
                if(!files.containsKey(k)){x.sendResponseHeaders(404,-1);return;}
                String data=Base64.getEncoder().encodeToString(process(k,files.get(k)));
                byte[] body=("\""+data+"\"").getBytes("US-ASCII");
                x.getResponseHeaders().set("Content-Type","application/json");
                x.sendResponseHeaders(200,body.length);
                try(OutputStream out=x.getResponseBody()){out.write(body);}
            } catch(Exception e){ e.printStackTrace();x.sendResponseHeaders(500,-1); }
            finally{x.close();}
        });
        server.setExecutor(Executors.newFixedThreadPool(6));
        server.start();
        System.out.println("READY");
    }
}
