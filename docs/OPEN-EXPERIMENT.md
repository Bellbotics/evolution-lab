# Open-ended performance experiment against a frozen baseline

**One proposal passed the existing statistical and functional gates.** The application baseline and Evolution Lab are unchanged. This branch records the experiment only.

## Research question

Can a coding agent find a measurable performance improvement when it can inspect the complete application, choose the target and change any application layer? No optimization category, file list or minimum number of improvements was specified for this run.

## What happened

Codex inspected the local application archive, runtime samples and response construction. It found a mismatch between how much data the application loaded and how much the response path consumed. The agent proposed a narrower read, preserving the original path where ordering could change. The first proposal compiled and passed without human code corrections. The agent had context from previous experiments, so this was an open-ended rerun rather than a blind replication.

The coding agent worked outside the statement generator. The benchmark used the unchanged harness at `0642f84f5590d655aea5a5d83ac4767ac60d3042` and the existing V8 application build. This experiment does not compare model sizes or establish that a different generator would produce the same change.

## How the decision was made

1. Keep fixtures, response expectations, traffic weights and acceptance thresholds fixed.
2. Measure two unchanged builds on separate databases and JVMs. Require absolute median change at most 5%, median absolute deviation at most 10 percentage points and no false acceptance.
3. Check the proposal against the same functional suite, expected response bodies, pagination metadata and error responses.
4. Compare the proposal with V8 in eight balanced, randomized ABBA or BAAB blocks. Each letter represents 112 requests at six clients. Compare the mean of each arm's two p95 measurements within each block.
5. Use the existing one-sided exact sign test against a 5% reduction, with the fixed four-comparison correction. Require adjusted p at most 0.05, no block more than 10% slower and a protected-route median ratio no higher than 1.10.
6. Recalculate the verdict from raw requests. Compare additional boundary cases separately from the scored workload.

The unchanged-build control passed. The proposal cleared the practical threshold in every block and met the protected-route guard. The additional response checks matched. These observations concern one proposal and one synthetic workload. They do not establish separate improvements for each request family.

## Scope

The native run used Java 21 and PostgreSQL 16 on a shared CPU host. The application build covered the benchmark modules with synthetic dependencies. Chromium tests and offline harness checks ran separately. Container-only integrations, WebKit, live model backends and the original deployment integration suite were outside this run.

Source, patches, private fixtures, prompts, measurements and profiles remain outside the repository. Replicate on an independent host and exercise deployment-specific integrations before considering promotion.

The offline suite, dashboard checks and simulated browser trials passed. A separate browser test timed out when launching a custom upload, which requires the unavailable Docker worker. This is a partial integration result.
