import com.google.zxing.*;
public class Operation {
 public static String run(String op,String input)throws Exception{
  BarcodeFormat f=op.equals("qr")?BarcodeFormat.QR_CODE:op.equals("aztec")?BarcodeFormat.AZTEC:BarcodeFormat.DATA_MATRIX;
  var matrix=new MultiFormatWriter().encode(input,f,0,0);
  return matrix.toString("1","0");
 }
}
