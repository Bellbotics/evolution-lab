# Blind experiment 5 · Kanzi 2.6.0

**Keep the baseline. The proposal did not clear the frozen performance rule.** The signed median paired p95 reduction was +0.79%. Positive values mean lower latency. The median block p95s were 128.95 ms for baseline and 115.99 ms for candidate. The effect estimate uses the median of the within-block reductions.

## Why this application

[Kanzi](https://github.com/flanglet/kanzi/tree/686049110ce7250269ce261ca211af48440d6a66) is an Apache-licensed lossless compression CLI and library. Upstream publishes [compression benchmarks](https://github.com/flanglet/kanzi/blob/686049110ce7250269ce261ca211af48440d6a66/README.md#benchmarks) and has a history of tuning [sorting](https://github.com/flanglet/kanzi/commit/2da4ff3552c83372be95eef58ec678edb5d77cdc) and [UTF-8 validation](https://github.com/flanglet/kanzi/commit/0bc6f7b754861f63875ef53ea4a53bf1089e4af7). This tests an already optimized codebase. It does not establish optimality or sample a new domain independent of the previous compression experiment.

## Blind submission

A fresh Codex session received the entire pinned project and a [brief](brief.txt) with six discovery medians. Abstention was allowed. The agent chose to submit one [patch](candidate.patch) to Memory.java. It replaced manual byte assembly with VarHandle views for valid 32-bit and 64-bit accesses, keeping the original bytewise fallback for exceptional cases. No solution hints, target count, prior results, holdout inputs, compilation feedback or retries. No human code corrections. The evaluator knew earlier results. Separation was procedural in a shared filesystem. Prior model exposure to the upstream code is unknown.

The [protocol](protocol.md) and [manifest](freeze.sha256) were locked locally before generation. No external preregistration timestamp. [Evolution Lab](https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042) stayed frozen. A separate HTTP adapter invokes the public stream API. Six clients exercise 24 routes across presets 1, 3 and 5 on numeric, mixed, randomized and multilingual event data. The [schedule](paths.json) emphasizes the two slowest discovery families. The clock includes compression or decompression, loopback HTTP, Base64 transfer and JSON parsing. The JVM preloads the source files and compressed decode inputs. CLI startup and disk access are excluded.

## Paired measurements

The identical-build control passed with median +1.37% and MAD 2.62 percentage points. The candidate exceeded 5% reduction in **3/8 blocks**. Exact one-sided p = 0.85546875, fourfold adjusted p = 1.000000. The protected 24 KiB preset 1 event encode ratio was 1.0135 against a 1.10 ceiling. The worst block reduction was -26.54% against a −10% floor.

| Block | Order | Baseline p95 ms | Candidate p95 ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 106.272 | 104.691 | +1.49% |
| 2 | ABBA | 133.988 | 112.931 | +15.71% |
| 3 | ABBA | 132.308 | 119.709 | +9.52% |
| 4 | BAAB | 125.600 | 119.040 | +5.22% |
| 5 | ABBA | 146.833 | 185.796 | -26.54% |
| 6 | BAAB | 132.799 | 154.030 | -15.99% |
| 7 | ABBA | 102.279 | 112.918 | -10.40% |
| 8 | BAAB | 101.674 | 101.575 | +0.10% |

Each arm averages two nearest-rank p95s of 112 requests per block. Each comparison contains 3,584 timed requests, with 7,168 across control and candidate. The sign test assumes independent paired blocks. They share warmed JVMs. The protected operation has only four observations per repeat, so its p95 equals the maximum. A single Linux host, unverified exclusivity, Java 21 with tiered compilation capped at level 1 and one job per stream limit generalization. In particular, VarHandle performance may depend on JIT compilation and CPU architecture. No claim of production throughput, optimality or general inability to improve this application.

## Correctness and checks

- Both builds passed all 76 upstream JUnit tests on Java 21 with Java 11 source and target flags. The runtime was not Java 11.
- Each build passed 24 discovery and 24 holdout cases plus three concurrent batches per set. All warmup and timed responses were checked for status, MIME, length and byte-level SHA-256 agreement. Decoded output was also checked against source data.
- [CLI evidence](cli.json) covers levels 0–7, two jobs, checksums and payloads of 8,192, 65,535 and 131,073 bytes. All 24 pairs had identical compressed bytes. All 48 cross-reads recovered the original bytes.
- A [supplemental test](Boundary.java) compared aggregate digests across 76,440 accesses, including null buffers, unaligned offsets, extreme indices and short writes. The comparison includes return values, exception classes and post-operation buffers. It does not check exception text or concurrency on shared mutable arrays.
- [Test results](tests.json) also cover 123 harness tests, five JavaScript syntax checks, the Chromium dashboard, 301 simulated trials and a 45-second offline endurance run.

## Reproduction

Run `python3 audit.py control candidate` in this directory to recompute the [summary](summary.json) from the raw sample files. For independent measurement from a full clean checkout on a Mac, use Docker Desktop with four or more CPUs and no other running containers. Run `bash docs/experiments/kanzi/run.sh` from the repository root. It verifies the pinned source, harness, workload and patch, tests both builds and automatically pushes the new evidence to a timestamped results branch. An unstable control leaves candidate timing unscored. Report hosts separately. The scripts were checked locally in parts. Docker Desktop was not run here.

The upstream [Apache 2.0 license](LICENSE-upstream.txt) applies to the source excerpts. The patch records the changes. The experiment does not modify the upstream repository or merge to main.
