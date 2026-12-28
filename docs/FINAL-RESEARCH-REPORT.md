# Evolution Lab | Final research report

**Research closed · 28 December 2026 · Bellbotics**

Can a coding agent find useful performance changes on unfamiliar software without being told what to optimize? **Yes, on some workloads.** Can we improve its acceptance rate by giving it records of earlier experiments? **This study could not establish a benefit.**

The strongest replication was Pngtastic. A fresh session changed a CPU-intensive image processor, and the same patch reduced paired end-to-end p95 latency by **44.70%** on the first host and **34.91%** on the second. Both runs passed the performance criteria. WarehouseFlow also passed on the second host. PetClinic produced the largest measured reduction, **90.12%**, yet a response-ordering discrepancy kept the baseline in place. Kanzi showed no reliable gain.

These are individual benchmark decisions. No production release, cross-application average speedup or general model success rate follows from them. The research closed with the [local memory replication][local]. This report changes no benchmark, workload, proposal or result. The repository's default branch retains the V7 software. Later versions and evidence are linked by commit.

## 1. What the experiments measured

The early Java discovery campaigns set a target of three improvements. That target encouraged increasingly specific instructions and conflated the number of edits with the number of independent discoveries. The final design let an agent inspect the application, choose its own target and submit a combined patch. Later trials explicitly allowed abstention. A patch that changed several methods received one verdict.

| Question | Decision | Evidence boundary |
|---|---|---|
| Can the agent improve an existing optimized baseline? | Yes, in the Facilities rerun | Prior context was available. |
| Can it transfer to unfamiliar applications? | Demonstrated on an inventory service and an image processor | Fresh contexts, selected synthetic workloads and limited tests. |
| Does a faster aggregate p95 justify adoption? | No | PetClinic failed a route guard on one host and supplemental response checks on both. |
| Does a larger reasoning model guarantee usable Java? | No such guarantee emerged | The 32B runs produced no eligible patch. The experiments did not isolate model size. |
| Does exposure to prior results increase acceptance? | Inconclusive | No discordant pairs originally and only one on replication. |

## 2. From prototypes to a frozen baseline

The early work changed the software, application baseline and measurement design. Results in this section are historical engineering evidence. Later statistical rules apply only where explicitly stated. The Facilities source, raw private profiles and generated application diffs remain private. Its figures below summarize local records and cannot be fully reproduced from GitHub alone.

| Stage | Design and result |
|---|---|
| [V1–V3][early] | Python experiments evolved from candidate comparison to repeatable local projects, correctness checks, time and memory scoring, model proposals and reviewed export. These runs established the workflow. They contribute no Java latency claims. |
| [V4][api] and [V5][private] | Spring Boot and Rails examples moved measurement to HTTP services. Repository intake added profiles, dependencies, tests, fixtures and mocks. These were integration exercises. |
| [V6][auto] | A built-in rule pushed a category filter into the database. The clean release measured a 58.58% reserved p95 reduction against the faster unchanged measurement. The next model proposal was rejected. Selected tests passed, while a broader diagnostic suite had 18 unresolved failures among 591 tests. |
| [V7][v7] | Profiling, repeated controls and retained generations exposed workload sensitivity. The rule failed the 6,000-row screen and showed 91.78%, 93.81% and 93.07% gains on three 60,000-row mixed screens. These were short two-client trials of the same idea. A review-tool defect excluded a 20-attempt 1.5B run. Five corrected attempts retained no AI edit. A subsequent 7B rediscovery of the query change conflicted with an expanded mock-based test. |
| [V8][v8] | The retained filtered-ID change became the starting point. The lab added compiler feedback, plan inspection, workload generation and paired testing. Four early screens measured +8.09%, −9.10%, −1.18% and −3.80%. None qualified. Two received assistance with imports or syntax and are excluded from autonomous claims. |
| [V9][v9] | A 14B coding model worked within operator-selected scopes on PostgreSQL against the accepted V8 baseline. Postal pagination, geographic indexing and service filtering measured +2.71%, +4.61% and +3.90%. All three failed, with adjusted p = 1 each. Other scopes produced no scored change. |
| [V10][v10] | Runtime attribution and quantized Qwen3-32B (IQ1_S) produced six ineligible proposals. The identical-build median was +10.61%. No candidate timing verdict. |
| [V11][v11] | Hibernate-first selection, multi-statement edits and Qwen3-32B (IQ2_XXS) produced four ineligible proposals. Identical builds differed by +8.24% with median absolute deviation of 13.56 points. Empty edits, duplicates and compiler failures persisted across the 32B runs. |

### Why the V8 workload mattered

After the dominant query was addressed, many requests took roughly five milliseconds. A broader mix gave the service substantial work in geographic searches, filtering, lookups, deep pagination and serialization. The 60,000-row H2 fixture included 6,000 reserved postal matches, page 501 at ten rows per page, 4,000 geographic matches, 3,000 service matches and responses of up to 1,000 rows. Changing the workload changed the research question. The percentages below cannot be added to V7 gains.

| V8 deep workload, 14B model | Median paired p95 reduction | Pairs above 5% | One-sided p | Decision |
|---|---:|---:|---:|---|
| Database pagination and page-only mapping | 53.04% | 8/8 | 0.003906 | Advance to replication |
| Same patch, new JVMs and different pages | 39.82% | 8/8 | 0.003906 | Retain as experimental baseline |
| Distance allocation and comparator change | 12.63% | 5/8 | 0.363281 | Reject |
| Serialization helper change | 8.89% | 6/8 | 0.144531 | Reject |

V8 used unadjusted exploratory tests. Its one successful bundle also changed stream handling, so database pagination has no isolated effect estimate. Another serializer passed all 159 selected Java tests yet failed 22 of 30 HTTP checks. A repair generated unchanged instructions. These failures explain why compilation, tests and response comparisons remained separate requirements.

## 3. Frozen evaluation method

The [open-ended experiment][open] fixed the [V11 harness][harness] at commit `0642f84f5590d655aea5a5d83ac4767ac60d3042` and the existing V8 application baseline for Facilities. Subsequent projects used their own pinned stock versions, adapters and fixtures. The common decision procedure stayed fixed. The [portfolio manifest][manifest] identifies the five evidence snapshots.

1. **Discovery.** Give the agent application access and discovery measurements. Keep the reserved workload and evaluator feedback out of generation. The initial Facilities rerun retained conversation history. Fresh sessions followed for unfamiliar projects. No human repaired those submitted patches. Early and automated repair attempts are identified separately.
2. **Correctness.** Build the candidate, run selected upstream tests and compare responses with expected results. Depending on the application these checks included ordering, error cases, writes, concurrent replay, image pixels or compressed-data compatibility. Supplemental failures remain visible even when the scored workload passes.
3. **Noise control.** Compare identical builds first. Require an absolute median difference at most 5%, median absolute deviation (MAD) at most 10 percentage points and no false acceptance. An unstable control removes that application's timing verdict. It does not count as a failed patch.
4. **Timing.** Use eight balanced randomized ABBA or BAAB blocks. Each letter represents 112 timed requests at six clients. Compute nearest-rank p95 (observation 107) per repeat and average the two p95s for each build inside a block. Each comparison contains 3,584 timed requests. The eight blocks are the statistical units.
5. **Decision.** Calculate each block's reduction as `100 × (1 − candidate p95 / baseline p95)` and report the median of eight reductions. Test wins strictly above 5% using the exact upper tail of a binomial distribution with eight trials and probability 0.5. Multiply p by four, capped at one. Require adjusted p ≤ 0.05, worst reduction ≥ −10% and median protected-route candidate/baseline ratio ≤ 1.10.

With this design, 7/8 wins give adjusted p = 0.140625. Only 8/8 clear the statistical threshold (raw p = 0.00390625, adjusted p = 0.015625). The correction applies to the planned candidate comparisons within a workload. It provides no study-wide guarantee across projects, versions or replications.

## 4. Five-application portfolio

Positive values mean lower latency. All numeric results in this table except Kanzi cleared the adjusted statistical threshold. The other gates still apply. A dash indicates no scored second measurement.

| Application | First measurement | Separate local replication | Final interpretation |
|---|---:|---:|---|
| [Facilities][open], Java and PostgreSQL | +46.07% | — | Passed against V8. Prior context, private inputs, one host. |
| [WarehouseFlow][wf], Spring Data JPA | Control unstable | [+37.56%][wfr] | One validated host. The control failure leaves the first host unscored. |
| [PetClinic REST][pet], JDBC and HSQLDB | +89.03% | [+90.12%][petr] | First route guard failed. Local latency passed. Keep baseline pending equivalence. |
| [Pngtastic][png], CPU-bound PNG processing | +44.70% | [+34.91%][pngr] | Passed twice with the same combined patch. |
| [Kanzi][kan], compression | +0.79% | [−1.78%][kanr] | Neither run passed. Adjusted p = 1 on both hosts. |

**Facilities.** The agent narrowed reads to the data the response consumed, retaining a fallback for order-sensitive paths. The identical-build median was +1.41% with MAD 9.36 points. All eight candidate blocks exceeded 5%, the protected ratio was 0.8458 and additional boundary checks matched. This was an open-ended demonstration with prior knowledge. The public account describes the method and verdict. The percentage comes from the private run summary.

**WarehouseFlow.** The [first blind 7B attempt][wf0] exhausted its generation budget and ultimately returned no changed source. Its control also exceeded the MAD limit. Fresh Codex then submitted a single patch using entity graphs in three repositories. The first control median was +10.23%. A [separate hardware check][hw] verified functionality but could not establish dedicated timing. The untimed diagnostic matched 27 responses and reduced SELECT statements from 2,022 to 35. The successful local comparison had a +2.80% control median and a 0.9902 protected ratio. An earlier local attempt stopped on a movements response mismatch before scoring. Only the completed run supplies the latency estimate.

**PetClinic.** The agent batched owners, joined visit data and loaded associations together. The initial owner lookup ratio of 1.2748 breached the 1.10 ceiling despite a large aggregate gain. The control itself showed substantial noise on that route. The local ratio was 0.9728. Supplemental comparisons matched 31/33 initially and 32/33 locally. Ordering with ties remained unresolved. Matching HTTP status alone could have concealed the difference.

**Pngtastic.** The proposal combined worker reuse, filtering, scanline handling, Paeth prediction and direct decoding. Local command-line checks matched all 140 cases and preserved the source pixels on both builds. The first and second protected ratios were 0.4036 and 0.5653. Neither run isolated the contribution of any one edit. The shared worker queue and tie handling still warrant review under sustained load.

**Kanzi.** A fresh session could abstain and instead submitted a typed VarHandle access change. Only 3/8 blocks initially and 0/8 locally beat the 5% threshold. All 24 local compressed-byte comparisons and both directions of cross-reading passed. The negative local estimate does not establish a statistically reliable slowdown.

## 5. Does experimental memory help?

The intervention was a [fixed digest][digest] of five previous outcomes, including failures. Arm A received source, the task brief and discovery measurements. Arm B also received the digest. The experiment tested prompt context. It did not evaluate retrieval, changing weights, persistent learning or an agent updating its own memory.

### Pilot and expanded study

In the [jsoup pilot][pilot], both fresh sessions independently replaced delimiter searches with lookup tables. Both compiled on the first attempt. Baseline and both proposals each passed 1,347 tests with 46 skipped. The control MAD reached 14.07 points, so neither patch was timed against stock. This pilot was excluded from the expanded comparison.

The [preregistered study][protocol] used five unfamiliar Java modules, two matched rounds per module and one fresh session per arm per round. Assignment was randomized within pairs. Sessions shared model and call limits and had no holdout or compiler feedback. Each could abstain or submit once. All 20 submitted, with no human code corrections. Neither pilot results nor new study outcomes entered memory.

| Outcome | [Original study][study] | [Mac replication][local] |
|---|---:|---:|
| Distinct submissions evaluated | 20 | Same 20 |
| Compiled, A / B | 10/10 and 10/10 | 10/10 and 10/10 |
| Eligible after selected tests and response checks, A / B | 10/10 and 8/10 | 10/10 and 10/10 |
| Stable applications | 3 of 5 | 2 of 5 |
| Matched pairs scored | 6 | 4 |
| Accepted without memory (A) | 0/6 | 2/4 |
| Accepted with memory (B) | 0/6 | 1/4 |
| Acceptance difference, B minus A | 0 percentage points | −25 percentage points |
| A only / B only / ties | 0 / 0 / 6 | 1 / 0 / 3 |
| One-sided exact p for B superiority | Undefined, no discordance | 1.00 |

**The primary outcome was acceptance within matched pairs.** A rejection or abstention on a stable application counts as zero. An unstable application excludes both arms for both rounds. In the original run every scored pair tied. Locally, both arms passed exp4j round one, only A passed round two and both CommonMark rounds tied at zero. Flipping the signs by application also gave p = 1.00. One informative pair cannot establish benefit, harm or equivalence. Even four unanimous wins for B would give a minimum one-sided paired p of 0.0625 on this replication.

### Which applications contributed evidence?

Entries show the identical-build median percentage change and MAD in percentage points. Exclusions follow the same thresholds on each host.

| Project | Original median / MAD | Local median / MAD | Interpretation |
|---|---:|---:|---|
| exp4j | +3.31 / 4.12 | −3.32 / 1.32 | Stable twice. Three local passes only. |
| JSON-java | −9.35 / 6.26 | +1.10 / 10.51 | Excluded twice. Two B edits overflowed the stack on the original 1,000-level nesting test. Local tests passed. |
| diff-match-patch | +12.93 / 15.91 | −25.11 / 18.04 | Excluded twice. |
| CommonMark | +1.60 / 4.81 | +2.68 / 5.18 | Stable twice. No passes. |
| ZXing | −4.86 / 6.39 | −10.33 / 12.82 | Stable only originally. No original passes. |

### exp4j exposes host sensitivity

| Round | Arm | Submission | Original reduction | Local reduction | Local adjusted p | Local decision |
|---|---|---|---:|---:|---:|---|
| 1 | A | [s02][s02] | +20.62% | +25.46% | 0.015625 | Pass |
| 1 | B | [s01][s01] | +4.08% | +32.01% | 0.015625 | Pass |
| 2 | A | [s04][s04] | −2.05% | +40.35% | 0.015625 | Pass |
| 2 | B | [s03][s03] | +3.36% | +17.18% | 0.578125 | Reject |

The three passing submissions all replaced the parser's `Stack` with `ArrayDeque` in `ShuntingYard`. They represent convergent proposals for one mechanism. No proposal passed on the original host. Pooling the runs would double-count the same 20 submissions.

**Protocol amendment.** The first Mac attempt stopped before timing on an unchanged trigonometric response. The [runner amendment][portable] evaluated trigonometric and power formulas independently with host Java Math after checking the 18 fixture hashes. Three trigonometric references changed in each fixture set. Baseline and candidates had to match identical local byte lengths and digests. The [audit record][oracle] preserves both reference sets. The reference policy changed for this replication even though the core harness, patch hashes and scoring rules stayed fixed. The exact reason for the original Mac mismatch remains unconfirmed.

## 6. Limits and final disposition

- **Workload selection.** The end-to-end measure includes the HTTP adapter and response work. Synthetic data, hot JVMs, loopback traffic and a small number of protected requests can magnify particular effects. At three or four observations, a route's p95 equals its maximum. No result establishes production tail latency, sustained throughput, resource cost or safety under writes.
- **Statistical scope.** Eight blocks reuse warmed processes. Serial dependence, host contention and JVM behavior can affect the sign test. Docker CPU affinity did not prove exclusive physical hardware. Changes in which controls passed reduced the effective sample and changed the application mix. Failed controls remain in the record.
- **Autonomy and blinding.** People chose projects, adapters, tests and budgets. The evaluator knew the assignments. Fresh contexts limit conversation leakage but cannot exclude prior model exposure to public source. Filesystem separation was procedural. Equal call limits do not guarantee equal token use or cost.
- **Engineering scope.** Selected tests leave gaps. Correct output on fixtures cannot settle every ordering, transaction, error or compatibility case. No proposed change was approved for deployment by this research. A passing patch merits engineering review for the measured workload.

**Decision at close.** Retain the harness as an evaluation tool. Preserve successful proposals alongside unresolved and negative outcomes. The evidence does not justify enabling experimental memory by default. This study ends here.

## 7. Evidence and verification

The [frozen harness][harness], [five-app manifest][manifest], [randomized assignments][assign], [original summary][original], [local summary][local] and [analysis code][analysis] preserve the chain from proposal to decision. The software on the default branch is separate from the experimental snapshots.

At closeout, 47 public comparisons were rechecked from saved request samples (9 initial application and pilot comparisons, 8 separate portfolio comparisons, 17 original memory comparisons and 13 local memory comparisons). The check recomputed block p95s, medians, sign-test probabilities, control classifications and acceptance decisions using the stored protected ratios. All agreed with the recorded outcomes. All 20 submitted patch digests agreed between memory summaries. No model sessions or timing trials were rerun for this report.

To audit a claim, open the linked experiment directory at its recorded commit. Compare the schedule, samples, paired values and statistics for the control first, then the candidate. For the memory comparison, match the application and repetition in the assignments before counting acceptances. Exclude unstable applications and keep the two hosts separate.

[early]: https://github.com/Bellbotics/evolution-lab/blob/8e5943ae04316dc32037f51e680af3277f3272f0/README.md
[api]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/API-LAB.md
[private]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/PRIVATE-RUN.md
[auto]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/AUTONOMOUS.md
[v7]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/EVOLUTION7.md
[v8]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/EVOLUTION8.md
[v9]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/EVOLUTION9.md
[v10]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/EVOLUTION10.md
[v11]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/EVOLUTION11.md
[open]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/OPEN-EXPERIMENT.md
[harness]: https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042
[manifest]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-ab/portfolio.json
[wf]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/warehouseflow-codex/README.md
[wf0]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/warehouseflow/README.md
[hw]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/warehouseflow-hardware-check/README.md
[pet]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/petclinic-jdbc/README.md
[png]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/pngtastic/README.md
[kan]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/kanzi/README.md
[pilot]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-ab/README.md
[study]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/README.md
[petr]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/petclinic-runs/20261228T204016Z/README.md
[pngr]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/pngtastic-runs/20261228T210114Z/README.md
[kanr]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/kanzi-runs/20261228T211150Z/README.md
[wfr]: https://github.com/Bellbotics/evolution-lab/blob/5da84ce44593b7d909657756f9a59f56479a5bbf/docs/experiments/warehouseflow-runs/20261228T201521Z/README.md
[digest]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/memory.txt
[protocol]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/protocol.md
[assign]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/assignment.json
[original]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/summary.json
[local]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study-runs/20261228T220921Z/summary.json
[analysis]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/analyze.py
[portable]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/PORTABILITY.md
[oracle]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study-runs/20261228T220921Z/calc-reference.json
[s01]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/calc/s01.patch
[s02]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/calc/s02.patch
[s03]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/calc/s03.patch
[s04]: https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study/calc/s04.patch
