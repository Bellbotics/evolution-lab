import io.github.flanglet.kanzi.Memory;
import java.io.*;
import java.security.*;
import java.util.*;

public class Boundary {
    public static void main(String[] args) throws Exception {
        Random rnd=new Random(83721);
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        DataOutputStream log=new DataOutputStream(new DigestOutputStream(OutputStream.nullOutputStream(),digest));
        long count=0;
        for(int len=-1;len<=128;len++){
            byte[] original=len<0 ? null : new byte[len];
            if(original!=null) rnd.nextBytes(original);
            for(int i=-4;i<=len+5;i++) {
                int offset=i==-4 ? Integer.MIN_VALUE : i==len+5 ? Integer.MAX_VALUE : i;
                for(int op=0;op<8;op++){
                    byte[] b=original==null ? null : original.clone();
                    long value=rnd.nextLong();
                    try {
                        switch(op){
                            case 0: value=Memory.BigEndian.readLong64(b,offset);break;
                            case 1: value=Memory.BigEndian.readInt32(b,offset);break;
                            case 2: Memory.BigEndian.writeLong64(b,offset,value);break;
                            case 3: Memory.BigEndian.writeInt32(b,offset,(int)value);break;
                            case 4: value=Memory.LittleEndian.readLong64(b,offset);break;
                            case 5: value=Memory.LittleEndian.readInt32(b,offset);break;
                            case 6: Memory.LittleEndian.writeLong64(b,offset,value);break;
                            case 7: Memory.LittleEndian.writeInt32(b,offset,(int)value);break;
                        }
                        log.writeUTF("ok");
                        log.writeLong(value);
                    } catch(RuntimeException e) {
                        log.writeUTF(e.getClass().getName());
                    }
                    if(b!=null)log.write(b);
                    count++;
                }
            }
        }
        log.close();
        System.out.println(count+" "+Base64.getEncoder().encodeToString(digest.digest()));
    }
}
