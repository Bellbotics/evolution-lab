# Evolution Lab 8 | Workload and validation guide

Start Docker Desktop. From the extracted folder run `python3 app.py` with Python 3.10+ and open [Autonomous run](http://127.0.0.1:8787/evolve). The first build can download public dependencies. For a quick smoke test use the two-file example with rules and leave repeated validation off.

## Run a private experiment

1. Use a fresh session. Select the original unchanged source ZIP and matching V8 JSON. Inspect the starting diff, fixture code and commands. A profile can pin one existing rule by its exact resulting fingerprint. A mismatch stops import. This change is applied in memory before measurement and excluded from new discoveries. Exports apply **on top of** the displayed change. The session retains the profile privately. Supply it again for a new run.
2. Enable profiling, balanced reads, peak load, 280 requests, lower p95, a 5% minimum gain and repeated validation. Start with a small proposal budget and allow for 16 additional full builds per finalist. Use separate sessions for two and ten clients. Stop other benchmarks.
3. For independent discovery choose Local AI only. On a capable machine install the desired local model separately, for example with `ollama pull qwen3:14b`. Quit any existing Ollama service and run `OLLAMA_NO_CLOUD=1 ollama serve`. Refresh the list, select the installed model and review consent. The 14B, 30B and 32B Qwen3 presets request reasoning, 16,384 context tokens and up to 6,144 generated tokens. Monitor memory pressure. Unsupported model/server combinations can fail. No model weights are bundled.
4. A profiled Java model trial gets at most two rebuild attempts after recognizable javac errors. Each correction uses the original source, failed diff and bounded diagnostics. Invalid edits, duplicate proposals, test failures and incorrect HTTP results remain rejection conditions. Review each retained diff before export. Do not publish private inputs, diagnostic logs, session data or generated patches.

## Interpret the results

Balanced mode shuffles one successful, explicitly load-enabled GET per family per round. Aliases rotate within a family. Both sides receive the same sequence. Only include safe repeatable reads with reviewed expected JSON. Error cases remain functional checks. Use the optional case fields `family` (string) and `protect` (boolean) to identify groups and preserve important routes. Protect only routes that run every block. Expand test data separately for new shapes.

A trusted Java fixture may emit one single-line H2 EXPLAIN ANALYZE result prefixed with `LAB_PLAN ` during diagnostic startup when `lab.plans=true`. The dashboard summarizes up to 20 probes from the first MB of logs. These are representative queries. They do not establish which SQL ran for each HTTP request. Inspect the actual SQL before proposing an index. The harness never runs SQL from model output or logs.

Repeated validation excludes initial screening measurements. Eight fresh reserved pairs run with four candidate-first and four parent-first orders shuffled. More than 10% aggregate p95 regression in a pair stops the trial. Protected paths also need a median candidate/parent p95 ratio at most 1.10. The one-sided exact sign test requires seven or eight gains strictly above the minimum (ties lose). Each pair contributes one observation. The p-value assumes independent pairs and applies to one candidate. Multiple searches and shared host drift can bias results. Replicate on unseen inputs before release. A pause during a trial restarts that trial from the last saved generation.

## Independent discovery

In a new session select **Independent discovery** to rotate through response serialization, database pagination and object allocation. This selects local AI only, profiling, balanced reads, p95, repeated validation and at least 280 requests. Choose a model and review consent. The scheduler ranks source locations using sampled activity and topic-specific code patterns. Each hypothesis is limited to one file. A retained file is excluded from subsequent edits. This conservative restriction can miss independent improvements in the same file.

Each new finalist must clear repeated comparisons against its immediate parent. From the second retained generation onward, the same file change must also pass eight fresh pairs against the original starting tree without earlier discoveries. Budget up to 32 additional builds per later finalist. The scorecard counts one success per topic. Source labels alone cannot establish causal independence. Check the actual diff and replicate with fresh, representative traffic. P-values are candidate-level screens, without correction for repeated searches.
