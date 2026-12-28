import name.fraser.neil.plaintext.diff_match_patch;
public class Operation {
 public static String run(String op,String input){
  String[] s=input.split("\u0000");
  diff_match_patch d=new diff_match_patch();
  d.Diff_Timeout=0;
  if(op.equals("patch"))return d.patch_toText(d.patch_make(s[0],s[1]));
  var edits=d.diff_main(s[0],s[1],true);
  if(op.equals("html"))return d.diff_prettyHtml(edits);
  return d.diff_toDelta(edits);
 }
}
