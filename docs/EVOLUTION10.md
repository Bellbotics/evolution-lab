# V10 · Autonomous bottleneck attribution

Start with a frozen, adapted Java/PostgreSQL application. Use the [V9 fixture instructions](EVOLUTION9.md) to set up the database, synthetic cases and disposable Docker environment. V10 selects Java targets automatically when you omit the targets file. Supplying one keeps the V9 workflow.

## Choose a local model

Install a local JDK 21, Python 3.10+ and Docker Desktop. Use trusted, synthetic inputs. The application runs in containers, while the compiler parser and model run on the host. Inspect the fixture scripts first. With cloud disabled and an installed Ollama model, run from the checkout.

```sh
python3 -m enterprise.campaign ~/private/baseline.zip --model qwen3:32b \
  --prepare --approve-local-run
```

Alternatively, use the bundled local GGUF adapter with Node 24 and a compatible prebuilt CPU backend. Install its optional dependency at the checkout root. Keep the weights outside Git.

```sh
npm install --no-save --package-lock=false node-llama-cpp@3.22.5
python3 -m enterprise.campaign ~/private/baseline.zip \
  --gguf ~/models/Qwen3-32B-UD-IQ1_S.gguf --prepare --approve-local-run
```

The adapter verifies the SHA-256 of the [Unsloth Qwen3-32B IQ1_S file](https://huggingface.co/unsloth/Qwen3-32B-GGUF/blob/main/Qwen3-32B-UD-IQ1_S.gguf) before loading. This low-bit quantization trades fidelity for memory. The GGUF adapter uses a 2048-token context, up to 64 reasoning tokens and 180 schema-constrained answer tokens per attempt. It emits answer text and token counts. Ollama uses a separate 4096-token generation budget with thinking enabled for qwen3:32b. Results across these settings need separate measurements. The first preparation downloads public dependencies. Omit --prepare when the current images are available.

## Read the evidence

Run `python3 app.py`, open [Autonomous optimization](http://127.0.0.1:8787/evolve) and select **Inspect bottlenecks and campaign results**. Open the private report.json printed by the CLI. The browser renders reports locally. The web form still launches the V8 workflow.

1. A separate baseline run collects Java Flight Recorder stacks, Hibernate statement counters and any fixture-supplied PostgreSQL plans. CPU samples and allocation events have separate denominators. Each sampled stack goes to the closest recognized JDBC, ORM, serialization or mapping frame, falling back to application or runtime. Allocation sampling keeps one event in eight. The collector bounds the retained stacks at 6,000. GC event durations and summed JDBC timings can overlap across requests. These measurements are diagnostic signals, not a breakdown of wall time or allocated bytes.
2. Each stack votes for its closest application source location. V10 ranks those sites by the sum of CPU share and allocation sample share. It takes at most six distinct methods with a supported expression at the sampled line. Tests, generated files, filters and unsupported statements are excluded. A broad result fetch may need a larger redesign than one expression allows.
3. The Java parser selects a variable initializer, return expression or expression statement. The model sees the marked source and nearby context. The parser checks the replacement boundary, then the normal guard checks, compilation and tests run. One diagnostic retry is allowed for syntax or compilation errors. Duplicates, abstentions, unsafe edits, failing checks and unchanged proposals earn no credit. The parser is not a security sandbox.
4. An A/A control compares two instances of the unchanged baseline. It cannot count as a discovery. The CLI stops if this control clears the gain gate.
5. The [V9 statistical protocol](EVOLUTION9.md#controls) still applies. V10 uses seed 1001 and corrects for six comparisons even if fewer candidates qualify. All eight paired blocks must improve p95 by more than 5%. Protected routes must also pass. Every candidate starts from the frozen baseline. No manual repair, merge or automatic publication occurs.

The private evidence directory contains cases, trial results and candidate patches. Keep it outside Git. A report with zero confirmed gains is a valid result. Use disjoint holdouts for future experiments before claiming generalization.
