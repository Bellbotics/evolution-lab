import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import com.sun.net.httpserver.HttpServer;
import org.jsoup.Jsoup;
import org.jsoup.parser.Parser;
import org.jsoup.safety.Safelist;

public final class Bridge {
    static byte[] process(String key, byte[] input) {
        String html = new String(input, java.nio.charset.StandardCharsets.UTF_8);
        String value;
        switch (key.split("-")[0]) {
            case "render": value = Jsoup.parse(html).outerHtml(); break;
            case "text": value = Jsoup.parse(html).text(); break;
            case "select": value = Jsoup.parse(html).select("article.active a[href], tr.hot td:first-child, p > b").outerHtml(); break;
            case "clean": value = Jsoup.clean(html, Safelist.relaxed()); break;
            case "xml": value = Jsoup.parse(html, "", Parser.xmlParser()).outerHtml(); break;
            default: throw new IllegalArgumentException(key);
        }
        return value.getBytes(java.nio.charset.StandardCharsets.UTF_8);
    }
    public static void main(String[] args) throws Exception {
        Map<String,byte[]> files=new HashMap<>();
        try (DirectoryStream<Path> paths=Files.newDirectoryStream(Paths.get(args[1]),"*.bin")) {
            for (Path p:paths) files.put(p.getFileName().toString(),Files.readAllBytes(p));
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
