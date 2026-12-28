# V11 · Hibernate-first discovery

V11 ranks application reads from a diagnostic recording, generates independent Java changes and tests each against the same baseline. Editing a full statement allows a model to introduce intermediate variables and change how a result is loaded. No human correction is needed to advance a trial.

## Prepare a benchmark worker

Use an idle Linux worker with Docker, logical CPUs 0–5 available to its daemon, a local JDK 21 and Python 3.10+. Prefer a dedicated machine with separate physical cores, fixed resource limits and no other jobs. Allow enough memory for the model and its context alongside the operating system and containers. Check the actual installed quantization and worker capacity before running. Do not expose a model server to the network.

Supply the [adapted Java and PostgreSQL ZIP](EVOLUTION9.md) with synthetic fixtures, tests and disjoint search and holdout cases. Include the accepted application changes in the ZIP to test against a specific baseline. Review commands, fixture mappings, predicates, sort order and pagination. Exclude production credentials and data.

### Higher precision worker

With cloud disabled, preinstall a local Qwen3 32B Q4_K_M or higher precision model in Ollama. The CLI verifies the model metadata and uses thinking mode with an 8192-token context and up to 4096 generated tokens. Reserve additional RAM or VRAM for runtime overhead. Use the exact installed tag.

```bash
python3 -m enterprise.campaign ~/private/baseline.zip --v11 \
  --model qwen3:32b --prepare --approve-local-run
```

### Memory-constrained worker

Use Node 24 with a compatible prebuilt CPU backend. Keep weights outside Git. The pinned [Qwen3 32B IQ2_XXS](https://huggingface.co/unsloth/Qwen3-32B-GGUF/blob/main/Qwen3-32B-UD-IQ2_XXS.gguf) file is 9,277,096,608 bytes. V11 checks its SHA-256. Its 1536-token context uses an experimental Q8 KV cache. Reasoning and answer budgets are 96 and 320 tokens. This is a low-precision fallback. Compare it separately from higher precision inference.

```bash
npm install --no-save --package-lock=false node-llama-cpp@3.22.5
python3 -m enterprise.campaign ~/private/baseline.zip --v11 \
  --gguf ~/models/Qwen3-32B-UD-IQ2_XXS.gguf --prepare --approve-local-run
```

Use --prepare for the initial public image build or when upgrading the probe. Omit it for subsequent runs using those images. V11 derives its own sites and rejects manual target lists. The model sees bounded application excerpts, compiler diagnostics and previously generated edits. Keep the evidence directory private. No patch is automatically merged or published.

## Decision rules

1. The host locks the local V11 worker directory against simultaneous V11 campaigns. CPU affinity restricts the load driver to CPUs 0–1, application to 2–3 and PostgreSQL to 4–5. CPU affinity does not prevent unrelated processes from using the host. The Docker runner creates disposable databases and a network without exposed ports. The probe warms each arm before scoring.
2. Flight Recorder and database probes run separately. CPU and allocation samples identify observed application source lines. V11 prioritizes ORM and JDBC reads, then other hotspots. At most four distinct statements are selected. A compiler parser checks the surrounding method and block boundaries and accepts up to 16 replacement statements. Invalid syntax or a compiler error gets one automatic retry against the original. Tests, guards and exact HTTP responses remain mandatory. Static checks cannot establish equivalence for untested inputs.
3. All proposals finish before the scoring phase. The GGUF adapter closes or the local Ollama model is asked to unload. Each candidate starts from the unchanged application. Repeated configurations, alternate seeds or derivative fixes must not be counted as independent discoveries.
4. The A/A control compares unchanged instances. Eight randomized blocks each run ABBA or BAAB, balanced four each way. A is the baseline. B is the repeat baseline for the control and the candidate for comparisons. Each repeat uses the same 112 GETs and six clients within a block. Compute p95 per repeat, average the two p95s per arm and calculate the paired percentage gain. A full comparison uses 3,584 measured requests. Only eight blocks count as statistical replicates.
5. Block scoring if the control shows an absolute median change over 5%, median absolute deviation over 10 percentage points or a false positive. If blocked, investigate worker noise and repeat a full predeclared campaign. Never discard individual unfavorable blocks.
6. Require every paired gain to exceed 5%. The exact one-sided sign test is corrected for four targets even when fewer qualify. Adjusted p must be at most 0.05. A protected route cannot regress over 10% at the median. An abstention, failed edit or unstable control is not evidence of unchanged performance.

## Review

Open /evolve after starting python3 app.py and select the private report.json. Inspect the control, eligible and scored counts, and each rejection. CPU shares describe the diagnostic samples. GC durations and JDBC counters are separate signals. Verify response equivalence and replicate a successful change on another worker before deployment. The V9 and V10 command paths remain available without --v11.

Run the repository tests with python3 -m unittest discover -s tests. Use tests/app_ui.py with Playwright and Chromium for the report viewer. The tests include real Java parsing and a simulated worker. A live Docker and Ollama campaign needs the prepared worker above.
