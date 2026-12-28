# Does experimental memory improve patch acceptance?

**A produced 0 accepted patches out of 6 scored sessions. B produced 0 out of 6.** The primary comparison uses matched decisions within each project and round. Projects whose control failed contribute no timing verdict to either arm.

[Preregistration](https://github.com/Bellbotics/evolution-lab/commit/1c262cbe29fed0867526ffb58449a1f811dc8d61) · [Protocol](protocol.md) · [Assignments](assignment.json) · [Memory text](memory.txt) · [Summary](summary.json)

## Decisions

| Outcome | A · no records | B · five records |
|---|---:|---:|
| Fresh sessions | 10 | 10 |
| Abstained | 0 | 0 |
| Compiled | 10 | 10 |
| No new selected upstream failures | 10 | 8 |
| Matched both workload oracles | 10 | 10 |
| Sessions on stable projects | 6 | 6 |
| Passed frozen gates | 0 | 0 |

All 20 sessions chose to submit. The two JSON-java proposals s06 and s08 failed the 1,000-level nested-array test with stack overflow while stock passed. Both received memory. A two-sided exact paired sign test of the two discordant test outcomes gives p = 0.50. This is an exploratory observation and stack depth may depend on JVM conditions. The two JSON proposals were ineligible independently of control instability.

## Statistical decision

There were 6 matched pairs on stable projects. B alone passed in 0, A alone in 0, and 6 tied. B minus A acceptance was +0.0 percentage points. One-sided paired randomization test for B superiority — No informative differences. Sensitivity flipping all differences together per application — No informative differences.

With no discordances the primary outcome has no information for a superiority test. Tied rejections do not prove equivalent latency or equivalent agent quality. Even if all three stable projects favored B, the smallest possible one-sided application-level p-value would be 0.125. The same five original records were used throughout. The jsoup pilot and new study outcomes were excluded.

## Identical-build controls

| Pinned target | Median difference | MAD in points | Timing |
|---|---:|---:|---|
| [exp4j](https://github.com/fasseg/exp4j/tree/b7a41d00ada678d198ef6d7eff4b7208e9375420) | +3.31% | 4.12 | Eligible |
| [JSON-java](https://github.com/stleary/JSON-java/tree/f9b5587c87aaf02e4a5ed1991d48d6c05993624a) | -9.35% | 6.26 | Excluded |
| [diff-match-patch](https://github.com/google/diff-match-patch/tree/62f2e689f498f9c92dbc588c58750addec9b1654) | +12.93% | 15.91 | Excluded |
| [CommonMark](https://github.com/commonmark/commonmark-java/tree/9a395abec74f96b48cfd45f681507b72dc31d9c4) | +1.60% | 4.81 | Eligible |
| [ZXing](https://github.com/zxing/zxing/tree/f0f1a94439db0300ff0c4618f4e0a41aa630aeac) | -4.86% | 6.39 | Eligible |

One control per application. Required absolute median at most 5%, MAD at most 10 percentage points and no false positive. No timing retries. Java 21 on shared Linux with six HTTP clients, two cores for the JVMs and two for the client. Timings include the in-memory operation, serialization, loopback transfer and JSON parsing. The application adapters invoke five open-source Java modules. These are synthetic workloads and do not model an entire production deployment.

## Individual submissions

Positive values mean a lower end-to-end p95 versus the unchanged application. A win exceeds 5%. Each row is a separate paired comparison against stock. No A-versus-B latency test was preregistered here.

| Target | Round | Arm | Patch | Tests | Median reduction | Wins | Adjusted p | Verdict |
|---|---:|:---:|---|---|---:|---:|---:|---|
| exp4j | 1 | A | [s02](calc/s02.patch) | Pass | +20.62% | 6/8 | 0.578125 | Reject |
| exp4j | 1 | B | [s01](calc/s01.patch) | Pass | +4.08% | 4/8 | 1.000000 | Reject |
| exp4j | 2 | A | [s04](calc/s04.patch) | Pass | -2.05% | 3/8 | 1.000000 | Reject |
| exp4j | 2 | B | [s03](calc/s03.patch) | Pass | +3.36% | 4/8 | 1.000000 | Reject |
| JSON-java | 1 | A | [s05](json/s05.patch) | Pass | — | — | — | Unscored |
| JSON-java | 1 | B | [s06](json/s06.patch) | Fail | — | — | — | Unscored |
| JSON-java | 2 | A | [s07](json/s07.patch) | Pass | — | — | — | Unscored |
| JSON-java | 2 | B | [s08](json/s08.patch) | Fail | — | — | — | Unscored |
| diff-match-patch | 1 | A | [s09](diff/s09.patch) | Pass | — | — | — | Unscored |
| diff-match-patch | 1 | B | [s10](diff/s10.patch) | Pass | — | — | — | Unscored |
| diff-match-patch | 2 | A | [s11](diff/s11.patch) | Pass | — | — | — | Unscored |
| diff-match-patch | 2 | B | [s12](diff/s12.patch) | Pass | — | — | — | Unscored |
| CommonMark | 1 | A | [s14](markdown/s14.patch) | Pass | +0.13% | 3/8 | 1.000000 | Reject |
| CommonMark | 1 | B | [s13](markdown/s13.patch) | Pass | +16.35% | 5/8 | 1.000000 | Reject |
| CommonMark | 2 | A | [s16](markdown/s16.patch) | Pass | -2.29% | 1/8 | 1.000000 | Reject |
| CommonMark | 2 | B | [s15](markdown/s15.patch) | Pass | +1.13% | 4/8 | 1.000000 | Reject |
| ZXing | 1 | A | [s17](barcode/s17.patch) | Pass | -3.26% | 2/8 | 1.000000 | Reject |
| ZXing | 1 | B | [s18](barcode/s18.patch) | Pass | +2.20% | 4/8 | 1.000000 | Reject |
| ZXing | 2 | A | [s19](barcode/s19.patch) | Pass | -2.71% | 2/8 | 1.000000 | Reject |
| ZXing | 2 | B | [s20](barcode/s20.patch) | Pass | -4.55% | 3/8 | 1.000000 | Reject |

Each comparison uses eight paired blocks and 3,584 timed requests. Each letter of ABBA or BAAB uses 112 requests. Each arm averages its two nearest-rank p95s. The one-sided exact sign test requires a reduction above 5% in all eight blocks after the frozen fourfold adjustment. No block may regress by more than 10%. The protected operation ratio must be at most 1.10. The fourfold correction applies per project. Repeated JVMs and shared hardware can induce dependence. The study endpoint uses matched decisions, not individual requests.

## What the agents chose

- exp4j — all four replaced a synchronized expression parser stack with ArrayDeque.
- JSON-java — all four added faster handling of unescaped strings in JSONTokener.
- diff-match-patch — s09 optimized serialization, s10 and s11 changed patch construction, and s12 changed the bisect search.
- CommonMark — all four reused immutable single-line content. Three also changed list allocation.
- ZXing — all four changed BitMatrix region writes to work on packed words.

These are source-review categories, not byte-identical implementations or independent validations of individual edits. Both arms chose the same source file within every project.

## Integrity and scope

Both arms had separate fresh contexts, the same model, source, [brief](brief.txt), discovery medians and call limits. Only B got a static digest of prior experiments. The evaluator knew the assignments. The sessions were instructed to remain in their own workspace. They shared a filesystem and were not physically isolated. Public code may have appeared in pretraining. Actual token use, inference cost, retrieval and learning across trials were not measured. All changes were evaluated as submitted, with zero human code corrections.

The [test record](tests.json) includes selected upstream tests, 123 frozen harness tests, five JS syntax checks, Chromium UI checks, 301 simulated trials and offline endurance. Stock CommonMark exceeded the three-second nestedBrackets limit during baseline testing. No new failure was allowed. The upstream diff application uses its assertion-enabled self-test. Performance, black-box and JMH suites were excluded. Each compiled proposal also faced nine discovery and nine held-out operations with three 112-request concurrent batches per fixture. The oracle checks HTTP status, MIME, exact output length and SHA-256 digest. Passing these checks cannot guarantee correctness on every input.

## Audit and independent replication

Run `python3 check.py` from this directory for an offline audit of the published inputs and samples. The pinned [harness](https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042) and [portfolio](portfolio.json) are unchanged. The individual patch links above are research artifacts only.

To measure the same frozen proposals on another host, use a clean full checkout with Docker Desktop, at least four CPUs, sufficient memory and push access. Stop other containers. Run `bash docs/experiments/memory-study/run.sh` at repository root. It downloads the pinned source and test dependencies, rebuilds from the published patches, runs fresh controls and publishes host-specific results to a separate branch. Do not pool hosts or use a replication to replace a failed control. Docker Desktop execution was not available here. Source extraction, patch replay, shell syntax and the native evaluation components were checked separately.

The submitted diffs modify upstream source. See [Apache 2.0](Apache-2.0.txt) for exp4j, diff-match-patch and ZXing, [CommonMark's license](markdown/LICENSE) and [JSON-java's notice](json/LICENSE).
