# WarehouseFlow blind replication

**No performance improvement was validated.** The model produced no changed source, so there was no candidate benchmark or candidate p-value. This is a generation failure, not evidence about the performance potential of this application.

## Setup

The target was [WarehouseFlow at ee08188](https://github.com/marso006/WarehouseFlow/tree/ee08188f825a8e9c9aa610fb2b443230c506c0f7), a small MIT-licensed Spring Boot inventory application. It is an enterprise workflow example. No claim is made about production adoption or scale. It had not appeared in the previous experiments. Model training exposure is unknown.

A fresh local Qwen2.5 Coder 7B Instruct session received all 34 main Java files, the test, Maven project, configuration and discovery timings. It received no prior experiment history, suggested optimization or holdout feedback. The operator knew the protocol. This changes the model and application relative to the earlier Codex run, so a direct model comparison is not justified.

No human code corrections were made. The initial response exhausted the generation budget and failed JSON parsing. The first retry returned 17 identical before/after substitutions. The last returned one. Every proposed replacement in the two parseable responses was a no-op. The local application copies were checked against the unchanged upstream source.

The experiment adapter reported a misleading diagnostic after retry one. Its combined check rejected identical replacements but printed a message about the number of source matches even though there was one match. This limits conclusions about the model's ability to repair edits. The exact feedback is preserved. The frozen harness was unchanged.

## Unchanged-build control

The V11 stability gate **failed**. The median paired change was +1.59% and median absolute deviation was 11.79 percentage points. The one-sided sign test counted 2 of eight changes above 5%, p = 0.964844, adjusted p = 1.000000. These values describe two identical builds only.

| Block | Order | A p95 ms | B p95 ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 90.08 | 87.20 | +3.20% |
| 2 | ABBA | 80.24 | 76.34 | +4.86% |
| 3 | ABBA | 147.02 | 83.54 | +43.18% |
| 4 | BAAB | 66.36 | 86.31 | -30.06% |
| 5 | ABBA | 90.39 | 90.41 | -0.02% |
| 6 | BAAB | 71.18 | 99.26 | -39.46% |
| 7 | ABBA | 112.57 | 115.31 | -2.43% |
| 8 | BAAB | 95.28 | 75.13 | +21.14% |

The 3,584 timed requests were checked against canonical response hashes, content type and status. Eight paired blocks are the units of inference. See [protocol](protocol.md) for the thresholds. The protocol was written locally before discovery. Its hash is recorded in [provenance](provenance.txt), without an external preregistration timestamp.

## Test coverage

- The upstream Maven clean package completed with its sole Spring context test passing. The installed Java 21 runtime lacked release metadata. A local compiler launcher used source and target 21 and made the unsupported JDK module available for Lombok. The test JVM loaded the Byte Buddy agent at startup because self-attachment failed. No upstream code or POM changes were made.
- Discovery covered 14 GET cases and holdout covered 15. Each fixture also exercised 14 requests for creation, read-back and authorization. These establish synthetic baseline behavior, not full business correctness.
- The frozen harness passed 123 tests, five JavaScript syntax checks, Chromium dashboard and mobile checks, 301 simulated trials and 85 trials in a 45-second endurance run. Docker, WebKit and live Ollama integrations were not exercised. No candidate existed to test or deploy.

## Recheck the evidence

From this directory run Python 3.12 without optimization flags.

```sh
python verify_outputs.py
python audit.py control
```

The audit uses the 107th sorted latency per 112 requests, averages two repeats per arm, and independently checks the paired percentages, protected-route ratio, sign test, correction and stability decision. The schedule file retains only the protected-route mask. The complete request schedule can be regenerated from trial.py, costs.json and the frozen harness.

## Repeat on a disposable local worker

Use a clean working directory, a standard Java 21 JDK and Maven 3.9.9. Copy the experiment scripts there and put the frozen Evolution Lab repository root on PYTHONPATH. Obtain the pinned upstream source as WarehouseFlow-HEAD and copy it to baseline. In baseline run `SPRING_DATASOURCE_URL=jdbc:h2:mem:tests mvn clean package`. Return to the working directory. The native driver requires Linux taskset with CPUs 0 through 3. Use `taskset -c 0,1 python trial.py discover` and then `python prompt.py`. To reconstruct the recorded prompt exactly use the recorded costs.json instead of new timings.

For fresh inference, install node-llama-cpp 3.22.5 and supply the matching GGUF at ../models/q7.gguf. Start `node infer.mjs` with no old reply, retry or done files. For each completed reply execute `python apply.py 0`, then use the next index for a retry. The adapter writes diagnostic files. Stop on valid edits or abstention by creating the done file. Review generated code before executing in isolation. Never correct the application by hand.

With inference stopped run `taskset -c 0,1 python trial.py compare control`. A stable control is required before scoring any eligible change. Run in a fresh directory to preserve existing evidence. The original run used separate JVMs and in-memory H2 databases on a shared CPU host. Latency and generation results can vary.

Upstream excerpts are covered by [the MIT license](LICENSE-upstream).
