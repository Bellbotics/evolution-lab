# Blind memory A/B pilot · jsoup 1.18.3

**Both independent sessions proposed the same parser change. No latency winner can be declared.** The identical-build control exceeded the preregistered variability limit. Neither proposal was scored. Keep the original library.

## Study design

The [preregistration](https://github.com/Bellbotics/evolution-lab/commit/2066ea5fc016fe215148d24f86052d5cc1dd759e) pins the [five prior results](portfolio.json) and [protocol](protocol.md). The historical evidence remains on its original branches, including Kanzi's negative result and PetClinic's ordering qualification. No changes to those experiments or [Evolution Lab](https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042) were needed.

The evaluator selected [jsoup](https://github.com/jhy/jsoup/tree/7c56eb26c8cc772c5c3d0e052dc076a128173c85) as a sixth project outside the five source records. Two fresh Codex sessions received separate copies of the complete source, the same [instructions and discovery medians](brief.txt), and identical limits on shell calls and edits. The evaluator randomly assigned directories and the timing order. Each could abstain or submit once. Neither received earlier patches, holdout cases, test feedback or correction opportunities.

| Arm | Information available | Decision |
|---|---|---|
| [A · birch](A.patch) | Source and discovery medians | Submit |
| [B · cedar](B.patch) | Same plus [five summarized records](memory.txt) | Submit |

Memory was a static digest included in the prompt. This tests exposure to those examples. It does not test automatic retrieval, training or persistent learning. Sessions lacked the earlier conversation, but B could see its memory text. The evaluator knew the assignment. Directory separation was procedural on a shared filesystem. Pretraining exposure, exact tokens and actual inference cost are unknown.

## Same decision, different source text

Both sessions replaced repeated binary searches for delimiters in attribute names and unquoted values with two precomputed boolean lookup tables. Both modified CharacterReader and TokeniserState. The source differences were comments, a local final modifier and the name of a private field. Neither session abstained. Both submissions compiled on the first attempt with zero human code corrections.

Across 279 production class files, 278 were byte-identical. In the remaining file, normalizing the single private field name and its encoded length in memory made the entire class match. No compiled file or patch was rewritten. See [comparison](equivalence.json) and [verification code](equivalence.py). The field name remains observable via reflection.

## Timing stopped at the control

| Identical-build check | Observed | Required |
|---|---:|---:|
| Absolute median difference | 3.65% | ≤5% |
| Median absolute deviation | 14.07 points | ≤10 points |
| False acceptance | No | No |

The eight control blocks spanned −13.13% to +29.20% across 3,584 timed requests. The one-sided sign test for a spurious gain above 5% gave p = 0.636719, adjusted p = 1. These are control statistics only. No stock comparison or direct A/B p-value exists. There was no timing retry. Discovery medians and functional verification batches were excluded from inference. Host exclusivity was unverified.

The observed decision was the same in this pair. A single pair cannot establish equivalence, general memory benefit or harm. Even a stable host would compare effectively identical implementations here. Independent projects and repeated fresh assignments would be needed to estimate the effect on agent decisions.

## Tests and audit

- Baseline, A and B each passed 1,347 upstream tests with 46 skipped and no failures. JDK 21 used Java 8 source and target settings. JUnit discovery included integration tests.
- All three builds matched the same oracle on 14 routes for each of two fixtures, with 336 additional concurrent checks per fixture per build. Checks covered HTML and XML rendering, text extraction, selection and cleaning. The adapter verifies status, MIME, length and output byte digest. The oracle checks behavioral equivalence to stock.
- An additional 75 output comparisons per submission matched on 15 upstream HTML resources read as UTF-8 across five operations. See [test evidence](tests.json) and [corpus digests](baseline.corpus).
- The frozen harness passed 123 unit tests, five JavaScript syntax checks, Chromium dashboard checks, 301 simulated trials and a 45-second offline endurance run.

From this directory, run `python3 audit.py control` to verify [raw samples](control-samples.json) against the [summary](summary.json). The [jsoup license](LICENSE-upstream.txt) covers upstream excerpts.

## Independent host replication

From a full clean checkout of the results branch with push access and Docker Desktop allocated at least four CPUs, stop other containers and run `bash docs/experiments/memory-ab/run.sh` from the repository root. This reuses the fixed proposals without calling a model. It verifies inputs, compiles and tests all builds, and runs one new host control. If stable, it measures B against stock, A against stock, and the two separately submitted source variants directly. Treat the direct comparison as a check for noise given their matching logic. It automatically publishes the evidence to a timestamped results branch. Keep the host results separate. Script syntax, checksums, clean patch application and local components were checked here. Docker Desktop execution is unverified.
