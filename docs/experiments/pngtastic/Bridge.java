import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import com.sun.net.httpserver.HttpServer;
import com.googlecode.pngtastic.core.*;

public final class Bridge {
    static byte[] process(String key, Map<String,byte[]> files) throws Exception {
        PngImage src=new PngImage(files.get(key));
        if (key.startsWith("decode")) return new PngReader().readRGBA8(src);
        PngImage result;
            result=new PngOptimizer().optimize(src,false,key.startsWith("fast")?1:6);
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        result.writeDataOutputStream(out);
        return out.toByteArray();
    }
    public static void main(String[] args) throws Exception {
        Map<String,byte[]> files=new HashMap<>();
        try (DirectoryStream<Path> paths=Files.newDirectoryStream(Paths.get(args[1]),"*.png")) {
            for (Path p:paths) files.put(p.getFileName().toString(),Files.readAllBytes(p));
        }
        HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",Integer.parseInt(args[0])),64);
        server.createContext("/", x->{
            try {
                String k=x.getRequestURI().getPath().substring(1);
                if(!files.containsKey(k)){x.sendResponseHeaders(404,-1);return;}
                String data=Base64.getEncoder().encodeToString(process(k,files));
                byte[] body=("\""+data+"\"").getBytes("US-ASCII");
                x.getResponseHeaders().set("Content-Type","application/json");
                x.sendResponseHeaders(200,body.length);
                x.getResponseBody().write(body);
            } catch(Exception e){ e.printStackTrace();x.sendResponseHeaders(500,-1); }
            finally{x.close();}
        });
        server.setExecutor(Executors.newFixedThreadPool(6));
        server.start();
        System.out.println("READY");
    }
}
