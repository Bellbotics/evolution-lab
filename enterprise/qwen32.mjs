// Offline Qwen3 GGUF adapter. Only the schema-constrained answer leaves the process.
import {getLlama, LlamaGrammarEvaluationState} from "node-llama-cpp";
import {createInterface} from "node:readline";

const llama = await getLlama({gpu:false, build:"never"});
const model = await llama.loadModel({modelPath:process.argv[2], useMmap:true});
const v11 = process.argv[3] === "Qwen3-32B-UD-IQ2_XXS";
const ctx = await model.createContext({contextSize:v11 ? 1536 : 2048, threads:5, batchSize:v11 ? 96 : 256,
  ...(v11 ? {flashAttention:true,experimentalKvCacheKeyType:"Q8_0",experimentalKvCacheValueType:"Q8_0"} : {})});
const grammar = await llama.createGrammarForJsonSchema({
  type:"object", properties:{replacement:{type:"string"}},
  required:["replacement"], additionalProperties:false
});
const special = s => model.tokenize(s, true);
const prefix = special("<|im_start|>user\n");
const suffix = special("<|im_end|>\n<|im_start|>assistant\n<think>\n");
const close = special("</think>");
const finish = special("\n</think>\n\n");
const send = data => console.log("@@V10 " + JSON.stringify(data));

async function generate({prompt,seed}) {
  const seq = ctx.getSequence();
  try {
    const tokens = [...prefix,...model.tokenize(prompt),...suffix];
    if (tokens.length > (v11 ? 1080 : 1600)) throw Error("Prompt too large");
    let count = 0;
    for await (const t of seq.evaluate(tokens, {temperature:.5, topP:.9, seed})) {
      if (model.isEogToken(t) || (close.length === 1 && t === close[0])) break;
      if (++count >= (v11 ? 96 : 64)) break;
    }
    const grammarEvaluationState = new LlamaGrammarEvaluationState({model,grammar});
    const output = [];
    for await (const t of seq.evaluate(finish, {grammarEvaluationState, temperature:.16, seed})) {
      if (model.isEogToken(t)) break;
      output.push(t);
      // A valid JSON object can be followed by unlimited whitespace. Stop at the
      // first complete answer, without interpreting braces inside Java strings.
      if (model.detokenize([t]).includes("}")) {
        try {
          const parsed = JSON.parse(model.detokenize(output));
          if (typeof parsed.replacement === "string") break;
        } catch { /* still inside a JSON string */ }
      }
      if (output.length >= (v11 ? 320 : 180)) break;
    }
    const {replacement} = JSON.parse(model.detokenize(output));
    send({replacement, reasoningTokens:count, answerTokens:output.length});
  } catch {
    send({error:"Generation failed or exceeded the bounded JSON response"});
  } finally {
    seq.dispose();
  }
}
send({ready:true});
for await (const line of createInterface({input:process.stdin})) {
  await generate(JSON.parse(line));
}
await ctx.dispose();
await model.dispose();
await llama.dispose();
