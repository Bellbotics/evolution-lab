import {getLlama,LlamaChatSession} from 'node-llama-cpp';
import fs from 'node:fs';
const llama=await getLlama({gpu:false,build:'never'});
const model=await llama.loadModel({modelPath:'../models/q7.gguf'});
const ctx=await model.createContext({contextSize:16384,threads:6});
const str={type:'string'};
const grammar=await llama.createGrammarForJsonSchema({type:'object',properties:{rationale:str,edits:{type:'array',items:{type:'object',properties:{file:str,before:str,after:str}}}}});
const prompt=fs.readFileSync('prompt.txt','utf8');
console.log('prompt tokens',model.tokenize(prompt).length,new Date());
if(model.tokenize(prompt).length>13900) throw Error('too long');
const seq=ctx.getSequence();
const session=new LlamaChatSession({contextSequence:seq});
for(let i=0;i<3;i++){
 let q=prompt;
 if(i){
  while(!fs.existsSync('retry'+i)){
   if(fs.existsSync('done'))break;
   await new Promise(r=>setTimeout(r,600));
  }
  if(fs.existsSync('done'))break;
  q=fs.readFileSync('retry'+i,'utf8')
 }
 const result=await session.prompt(q,{grammar,temperature:0,seed:701+i,maxTokens:1650,onTextChunk:t=>fs.appendFileSync('stream'+i,t)});
 fs.writeFileSync('reply'+i,result);
 console.log('finished',i,new Date());
}
await ctx.dispose();await model.dispose()
