import org.commonmark.parser.Parser;
import org.commonmark.renderer.html.HtmlRenderer;
import org.commonmark.renderer.text.TextContentRenderer;
public class Operation {
 public static String run(String op,String input){
  var node=Parser.builder().build().parse(input);
  if(op.equals("plain"))return TextContentRenderer.builder().build().render(node);
  return HtmlRenderer.builder().escapeHtml(op.equals("escaped")).build().render(node);
 }
}
