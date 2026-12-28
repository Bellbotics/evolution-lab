# Blind replication 3 · PetClinic REST with JDBC

**Failed the frozen performance rule. Median paired end-to-end p95 reduction was 89.03%. The exact one-sided p-value was 0.003906 and adjusted p was 0.015625.**

The target was [Spring PetClinic REST v3.4.0](https://github.com/spring-petclinic/spring-petclinic-rest/tree/26a80b7a510af1fda0acdfb45d65aa480bdb7607). This is a reference application. The timed service used its manual JDBC repositories and HSQLDB instead of the default Spring Data JPA profile. It shares Spring Boot and REST with the prior experiments. The architectural difference is in the persistence layer.

**Keep the baseline.** The aggregate reduction exceeded 5% in all eight blocks, but the protected `GET /petclinic/api/owners/1` median paired ratio was 1.2748 against a 1.10 ceiling. The identical-build control measured 1.5475 on that same route. The breach determines acceptance. A causal slowdown on that individual route remains uncertain. No tuning or timing retries followed the decision.

## Discovery

A fresh Codex session received only the upstream project, the [brief](brief.txt) and nine discovery medians. The evaluator knew the prior runs. Separation was by fresh context and directory instructions in a shared workspace. Model training exposure is unknown. The [protocol](protocol.md) and [input hashes](freeze.sha256) were frozen locally before the agent started, without an external preregistration timestamp.

The [agent submission](candidate.patch) is one hypothesis across four JDBC repositories and a new row mapper. It joins visits to related records, batches owner searches in groups of up to 500, indexes owners in memory for pet mapping and loads vet associations together. It compiled on the first submission with zero code corrections or retries. No upstream pull request, merge or deployment was made.

## Test results

Both clean packages passed all 180 upstream tests, including JDBC service tests. Both builds matched the 16 discovery and 17 holdout GET signatures, with two further concurrent batches of 112 per fixture. Each fixture also passed seven missing-record, create, read-back, update and delete checks. The driver compares status, MIME type and canonical JSON with ordered arrays preserved. The [test summary](tests.json) includes the 123 harness tests, Chromium dashboard, 301 simulated trials, JavaScript checks and 45-second endurance run.

An additional untimed suite matched 31 of 33 responses on empty data, sorting ties and a 501-owner search spanning the batching boundary. See [edge comparisons](edges.json). Unspecified database ordering, ties in sorted sets, concurrent writes and other databases remain deployment risks.

**Two response mismatches.** The 24-owner fixture produced different JSON array orders on `/owners` and `/owners/1`. An [untimed follow-up](tie_check.json) made five requests per route per build. Both builds varied on repeated requests. All four original response hashes appeared again. Sorting only nested pets and visits by ID for diagnosis yielded a single hash per route across both builds. The upstream model uses sets and sorts by pet name or visit date without a secondary key. That explains why ties can vary. This evidence does not establish a new correctness regression. The original mismatches still count under the ordered-response rule. No scoring, test oracle or submitted code changed.

## Timing

The control passed with a signed median of +2.25% and median absolute deviation of 5.97 percentage points. The limits are 5% and 10 points respectively. The analysis uses eight paired blocks per comparison, six clients and 3,584 timed requests. A and B each have two repeats per block. Each repeat uses the 107th sorted latency of 112. Each arm's score averages its two p95s. Positive values mean reduced latency. The exact sign test counts reductions above 5%, with the original fourfold correction and regression guards. This requires eight wins. The driver includes response transfer and JSON parsing. Hashing is outside the timer.

The [reconstructed request order](request-paths.json) assigns 373 of 896 slots (41.6%) to the visits and owners lists. Each block repeats its order four times. The protected lookup has only 3–4 observations per repeat, so its p95 equals its maximum. Its identical-build ratio was 1.548, indicating substantial noise on that endpoint. The frozen control rule tests aggregate stability. Interpret the protected ratio only as a guardrail. The eight blocks share warmed JVMs, so independence is an assumption.

Host exclusivity was not verified. This was a native Linux run with Java 21, Java 17 source and target flags, Maven 3.9.9 and UTC. The local compiler launcher enabled JDK modules for MapStruct, and the test JVM preloaded the Byte Buddy agent. JaCoCo was skipped as in upstream CI. Docker Desktop, WebKit, live Ollama and external databases were not tested.

### Control

Protected owner lookup median ratio 1.5475. Exact p = 0.855469, adjusted p = 1.000000.

| Block | Order | A p95 ms | B p95 ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 370.06 | 346.06 | +6.48% |
| 2 | ABBA | 358.57 | 350.95 | +2.13% |
| 3 | ABBA | 362.29 | 328.04 | +9.45% |
| 4 | BAAB | 358.49 | 311.43 | +13.13% |
| 5 | ABBA | 373.43 | 364.55 | +2.38% |
| 6 | BAAB | 338.42 | 346.84 | -2.49% |
| 7 | ABBA | 374.88 | 425.08 | -13.39% |
| 8 | BAAB | 340.09 | 358.11 | -5.30% |

### Candidate

Protected owner lookup median ratio 1.2748. Exact p = 0.003906, adjusted p = 0.015625.

| Block | Order | A p95 ms | B p95 ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 375.12 | 56.10 | +85.04% |
| 2 | ABBA | 344.60 | 41.56 | +87.94% |
| 3 | ABBA | 347.50 | 41.70 | +88.00% |
| 4 | BAAB | 309.99 | 31.28 | +89.91% |
| 5 | ABBA | 339.93 | 28.23 | +91.70% |
| 6 | BAAB | 298.48 | 32.35 | +89.16% |
| 7 | ABBA | 329.24 | 36.58 | +88.89% |
| 8 | BAAB | 350.32 | 27.08 | +92.27% |

### Protected lookup

These are means of the two repeat p95 values for each arm, in milliseconds. The decision uses the median of the eight B/A ratios.

| Block | Control A | Control B | Baseline | Patch | Patch / baseline |
|---:|---:|---:|---:|---:|---:|
| 1 | 13.337 | 20.974 | 29.416 | 17.424 | 0.592 |
| 2 | 15.206 | 24.003 | 29.026 | 38.215 | 1.317 |
| 3 | 10.522 | 23.296 | 13.954 | 17.206 | 1.233 |
| 4 | 11.790 | 11.688 | 12.338 | 15.206 | 1.233 |
| 5 | 8.963 | 13.645 | 20.261 | 13.652 | 0.674 |
| 6 | 11.390 | 13.581 | 7.743 | 19.236 | 2.484 |
| 7 | 10.314 | 12.500 | 12.244 | 19.474 | 1.591 |
| 8 | 6.567 | 16.841 | 10.939 | 14.569 | 1.332 |

## Separate database diagnostic

On the same 17 holdout GETs, serially and outside the timing run, Spring JdbcTemplate logged 2,803 query events on baseline and 40 on the patch (98.57% fewer). These counts come from application logs. They cannot establish an end-to-end speedup. The response hashes matched. See [all endpoints](diagnostic.json).

| GET | Baseline | Patched |
|---|---:|---:|
| `owners` | 641 | 3 |
| `visits` | 1810 | 1 |
| `owners?lastName=Green` | 81 | 3 |
| `pets` | 3 | 3 |
| `vets` | 82 | 3 |
| `owners/1` | 3 | 3 |

## Audit and repeat

From this directory, run `python3 audit.py control` with Python 3.12. Run `python3 audit.py candidate` when candidate timing files exist. The [auditor](audit.py) independently recomputes the decision from the samples and protected-route mask. A machine-readable result is in [audited.json](audited.json).

For an independent Mac replication, use a fresh full checkout of this branch, Docker Desktop with at least four CPUs, 6 GB RAM and push access. Plug in, close other apps and stop other containers. From the repository root run `bash docs/experiments/petclinic-jdbc/run.sh`. This builds the pinned upstream project twice and applies the patch only to the candidate. It extracts the frozen harness at 0642f84f5590d655aea5a5d83ac4767ac60d3042, checks the fixtures, runs the functional checks and one control, conditionally measures the candidate, audits and pushes the new evidence to a timestamped public results branch. Docker vCPU affinity does not guarantee physical exclusivity. Report each host separately. Do not repeat a failed control to select a better result.

The [upstream license](LICENSE-upstream) covers the upstream source excerpts. The patch records modifications to that source.
