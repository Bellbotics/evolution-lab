import net.objecthunter.exp4j.*;
public class Operation {
 public static String run(String op,String input){
  StringBuilder answer=new StringBuilder();
  for(String row:input.split("\n")){
   Expression e=new ExpressionBuilder(row).variable("x").build();
   for(int n=1;n<=4;n++) answer.append(e.setVariable("x",n).evaluate()).append(';');
  }
  return answer.toString();
 }
}
