import org.json.*;
public class Operation {
 public static String run(String op,String input){
  JSONArray a=new JSONArray(input);
  if(op.equals("pretty"))return a.toString(2);
  if(op.equals("emit"))return a.toString();
  StringBuilder b=new StringBuilder();
  for(int i=0;i<a.length();i++)b.append(a.getJSONObject(i).getString("label")).append('|');
  return b.toString();
 }
}
