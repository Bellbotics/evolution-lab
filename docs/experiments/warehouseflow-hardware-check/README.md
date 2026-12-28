# WarehouseFlow frozen-input verification

**Dedicated latency test pending.** This run verifies correctness and database activity only. The available environment had no verified exclusive hardware allocation. No new latency control or candidate timing was collected. No effect estimate or significance claim is available.

## Local results

- Re-extracted the pinned WarehouseFlow archive and applied the [original Codex patch](../warehouseflow-codex/candidate.patch) to a fresh copy. Both source trees matched the corresponding earlier trees byte for byte. The harness tree, patch, driver, traffic weights and response expectations were unchanged.
- Both clean Maven packages passed their sole upstream test. Each build passed the 14 discovery and 15 holdout GET cases plus two 112-request replay batches per fixture. Each fixture also passed 14 write, read-back and authorization checks per build.
- On the [separate SQL diagnostic](../warehouseflow-codex/diagnostic.py), all 27 response comparisons matched. Hibernate logged 2,022 SELECT statements for baseline and 35 for the candidate. This repeated the prior 98.27% reduction in SELECT count. It does not establish lower end-to-end latency.
- The frozen harness passed 123 tests, five syntax checks, Chromium dashboard and mobile checks, 301 simulated trials and a 45-second endurance test. Docker, WebKit and live Ollama integrations were unavailable in this run.

[Verification evidence](verification.json) includes input hashes, test summaries and the diagnostic totals.

## Remaining measurement

Use a reserved Linux machine with CPUs 0–3 available to the frozen driver. Record the allocation evidence, CPU topology, OS, Java version, power settings and start and end times without publishing private host identifiers. CPU affinity alone does not establish exclusivity.

Follow the [frozen run instructions](../warehouseflow-codex/README.md#reproduce) in a new directory. Keep the original weights and fixtures. Use the [unchanged audit](../warehouseflow/audit.py) with the original [protected-request schedule](../warehouseflow/schedule.json). Keep the raw pairs, samples and stats for every comparison, including a failed control. No retry based on measured performance.

The identical-build control must meet the 5% absolute median and 10-point median absolute deviation limits and avoid a false acceptance. Only then score the candidate. The primary outcome is the median paired p95 reduction across eight blocks. Use the original one-sided sign test against 5%, fourfold adjustment, worst-block limit and protected lookup guard. The 3,584 requests per comparison are not independent replicates.
