# Evolution Lab 7 | Profile a service and improve it in stages

## Mac setup

Use Python 3.10 or later, Git and Docker Desktop with a local engine. Start Docker Desktop and wait for the engine. From an existing clean checkout run

```sh
git switch main
git pull --ff-only origin main
docker info
caffeinate -i python3 app.py
```

For a first install, replace the first two commands with `git clone https://github.com/Bellbotics/evolution-lab.git` and `cd evolution-lab`. Keep the Mac awake and plugged in. Open [Autonomous run](http://127.0.0.1:8787/evolve).

1. Choose **Try a two-file Java example**. Click a component to see inferred references. Inspect the commands. Leave profiling enabled, choose **Local rules only**, set 30 requests and two proposals, approve the example and start. Allow time for Docker and public dependencies on first use.
2. Look for baseline checks, a profile, proposals and reserved comparisons. Each retained generation includes its predecessors. The profile selector should gain one entry after every retained change. Zero wins is a valid result.
3. For a private application, keep the ZIP and matching JSON profile outside this checkout. Choose both and **Scan project**. Inspect the selected files and build steps. Use only trusted projects and profiles in an authorized environment. The profile supplies the build and test environment. Prewritten profile edits are ignored. A self-contained ZIP can instead supply its own lab.json, cases.json and openapi.json.
4. For model trials, install Ollama and download a local coding model once with `ollama pull qwen2.5-coder:7b` if memory permits. Quit the desktop Ollama server before launching `OLLAMA_NO_CLOUD=1 ollama serve` in another terminal. Confirm the local server and model with `ollama list`. Avoid cloud models and remote Docker contexts. Model excerpts, history and runtime summaries go to the local Ollama endpoint only after consent. Treat snapshots, prompts, logs, diffs and exported patches as sensitive.
5. Choose **Local AI only**, refresh models and select the installed model. Leave profiling on. Start with profile-defined requests, normal load, 100 requests and a 5% minimum gain. Allow more than 20 proposals for a target of 20 distinct patches. Verify consent and approve the trusted project. Try mixed reads only when the successful GET cases are safe to replay. Keep workload settings fixed within a comparison. Stop other benchmarks.
6. Expand rejected trials. A malformed model answer can trigger one narrower correction within the same attempt. A small model can exhaust its budget without a usable patch. Continue a session to add time or attempts. Start a fresh session to change the model or workload. Limits stop scheduling at operation boundaries.
7. Review the cumulative diff and test it again privately. Approve generations in order for patch export. See [session controls](AUTONOMOUS.md) for continuation and patch details. No automatic merge or deployment occurs.

## Reading the evidence

Seven responsibilities share a single experiment loop. The architecture map infers references from source. Performance analysis ranks targets with runtime signals. Database analysis summarizes supported Hibernate logs. The local coding model can edit up to three files together. QA replays checks and reserved traffic. Automated review flags risky edits. The manager keeps or discards each candidate and profiles the updated service. Only the coding step calls a model.

The map is a partial view of the application. Type names can collide, reflection can hide dependencies and test references do not measure line coverage. Java diagnostics use a separate Flight Recorder pass for CPU, allocation samples and garbage collection. Database counts depend on logging support. Missing counts and sparse samples are inconclusive. Ruby uses HTTP observations and source analysis. Profiling traffic does not determine acceptance.

A candidate must pass search and reserved checks and beat both the previous reserved measurement and a fresh parent control under the configured gates. This screens changes. Reproduce promising results across fresh sessions with representative data before claiming a speedup. Increased request counts do not enlarge database fixtures.

The AI experiment record tracks distinct patches separately from attempts. Its target requires AI-only mode, 20 distinct patches and three retained generations across at least three files. This is a screening target. Inspect the hypotheses and verify independent causes and repeatability before claiming three separate discoveries. Generated changes and simple guard checks still require human review.
