# WarehouseFlow with a fresh Codex session

**No statistically validated latency gain.** The unchanged-build control failed the frozen stability rule. The candidate passed functional checks but received no timing verdict. There is no candidate effect size or p-value.

## What the agent did

The agent independently added Spring Data JPA entity graphs to three repository interfaces. Inventory, low-stock, movement and product list queries can fetch related data in the same operation. These edits form one candidate. The [patch](candidate.patch) compiled on the first submission with zero human corrections and no retries. Applying it to the pinned clean source reproduced the submitted files byte for byte.

The [brief](protocol.md) went to a fresh Codex context without the earlier conversation, proposed solutions, rejected patches or holdout evidence. The agent had a separate source copy in a shared workspace. Blindness was procedural, with no physical filesystem isolation. The evaluator knew the history. Compared with the [earlier run](../warehouseflow/README.md), both the proposing model and editing interface changed. This cannot isolate the effect of model choice.

## Timing evidence

The unchanged-build control **failed**. Absolute median limit 5%, median absolute deviation limit 10 percentage points. Observed signed median +10.23% and deviation 6.88 points. Control p = 0.363281, adjusted p = 1.000000. This comparison cannot measure candidate speed.

Each comparison contains 3,584 timed GETs from six clients. The eight paired blocks are the units of inference. Each arm averages two nearest-rank p95 values from 112 requests each. Positive changes indicate lower latency. The frozen sign test uses a 5% practical margin and fourfold correction, with regression guards on the worst block and single-item lookup. No repeated attempts after an unfavorable control.

### Control

Protected lookup ratio 1.1544 (maximum 1.10).

| Block | Order | Baseline ms | Repeat ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 83.99 | 72.20 | +14.04% |
| 2 | ABBA | 70.73 | 56.44 | +20.20% |
| 3 | ABBA | 61.43 | 50.22 | +18.24% |
| 4 | BAAB | 58.95 | 55.16 | +6.43% |
| 5 | ABBA | 55.69 | 46.79 | +15.99% |
| 6 | BAAB | 50.53 | 48.18 | +4.67% |
| 7 | ABBA | 61.58 | 91.38 | -48.40% |
| 8 | BAAB | 58.80 | 64.62 | -9.89% |

## Separate SQL diagnostic

After scoring, a fresh pair of servers logged SELECT statements on the 320-product fixture. Across 27 serial requests, Hibernate logged 2,022 SELECTs on the baseline and 35 on the candidate (98.27% fewer). The requests had matching HTTP status, MIME type and canonical JSON including array order. These diagnostic counts do not establish a latency improvement. The queries may transfer more columns per row. The samples below represent individual requests.

| Request | Baseline SELECTs | Candidate SELECTs |
|---|---:|---:|
| `/api/inventory-items` | 329 | 1 |
| `/api/movements` | 321 | 1 |
| `/api/reports/low-stock?threshold=7` | 57 | 1 |
| `/api/products?page=0&size=20` | 34 | 2 |
| `/api/inventory-items/1` | 1 | 1 |

## Verification and scope

- Both Maven clean packages passed the upstream project's single Spring context test. Both matched the recorded 14 discovery and 15 holdout GET cases and 14 creation, read-back and authorization requests per fixture. The functional replay included two additional 112-request batches per fixture per build.
- The four frozen harness checks covered 123 unit tests, syntax checks for five scripts, Chromium dashboard and mobile checks with 301 simulated trials, and 85 endurance trials in 45 seconds. Docker, WebKit and live Ollama integrations were not run.
- The native setup used Java 21, Spring Boot 3.5.7, Maven 3.9.9, synthetic H2 databases and shared host CPUs. The compiler launcher used Java 21 source and target flags and the test JVM preloaded Byte Buddy, as in the prior run.
- Existing unsorted queries have no contractual database ordering. Other query plans and data distributions may change row order. The tested workload cannot establish production equivalence. No upstream change or deployment was made.

## Reproduce

1. Check out [WarehouseFlow ee08188](https://github.com/marso006/WarehouseFlow/tree/ee08188f825a8e9c9aa610fb2b443230c506c0f7) into two clean directories named baseline and candidate. Apply candidate.patch only to candidate with git apply. Use the original MIT license provided here.
2. In each directory run `SPRING_DATASOURCE_URL=jdbc:h2:mem:tests mvn clean package` with JDK 21. In a new scratch directory containing both builds, copy trial.py, costs.json and discovery.json from the [prior experiment](../warehouseflow/). Set PYTHONPATH to the Evolution Lab root at 0642f84f5590d655aea5a5d83ac4767ac60d3042.
3. Run `taskset -c 0,1 python trial.py verify baseline 160`, then the same command with candidate. Run `taskset -c 0,1 python trial.py compare control` once. Repeat verify for both builds with 320. Only a stable control and passing checks allow `taskset -c 0,1 python trial.py compare candidate`. Run diagnostic.py separately afterward.
4. To audit the recorded results without rerunning the experiment, run `python ../warehouseflow/audit.py control` from this directory. If candidate timing files exist, append candidate to the command. The schedule file is the protected-request mask from the original run.
