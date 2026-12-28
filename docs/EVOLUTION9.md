# V9 · Independent discovery on PostgreSQL

Each specialist starts from the same adapted Java snapshot. The experiment answers whether each proposal improves that snapshot independently. It does not estimate the gain from stacking successful proposals.

## Run locally

Use Python 3.10+, a local JDK 21, Docker Desktop and a local Ollama server with cloud disabled. Only use trusted, synthetic fixtures. Inspect the project, seed SQL, build commands and model context before running. No production credentials or live databases. The host parses Java with the JDK compiler. The API and test commands run in disposable containers.

1. Freeze the application version you want to beat. For a V8 comparison include the accepted V8 application changes in the starting ZIP. Supply an adapted ZIP with lab.json, openapi.json, cases.json, application sources and the test and start scripts. A raw upstream ZIP with an unapplied V8 patch will give a different baseline.
2. Use the Java adapter from [the private workflow](PRIVATE-RUN.md) with database set to postgres and no environment overrides. Use local PostgreSQL at 127.0.0.1 port 5432, database lab, user postgres. Trust authentication is confined to the disposable network namespace. Configure any secondary datasources identically. Create required schemas, seed deterministic data and run ANALYZE. Check the appropriate payload mapping, order ties and collation before comparing responses.
3. Provide disjoint search and holdout cases. Give each case a family. Mark successful GETs for load and mark critical load routes with protect. Supply expectPage and an exact response digest for paginated routes. Use page and per_page parameters and the response shape in [page_cases.py](../enterprise/page_cases.py). Each response must fit 256 KiB.
4. For diagnostic runs only, have the trusted fixture print one line per probe starting with `LAB_PG ` followed by the single-line JSON array from `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` for a fixed SELECT. Check the Java system property lab.plans. EXPLAIN ANALYZE executes the query. Never use model-generated queries or writes. Zero-based probe numbers refer to log order.
5. Declare up to eight distinct targets in a private JSON array. Select the performance question and scope. Leave the implementation to the model. Example for a fictional directory service follows.

```json
[
  {"id":"page","role":"pagination","file":"src/Search.java","method":"fetchPage","context":"One-based cursor-free pages, stable ordering."},
  {"id":"json","role":"serialization","file":"src/Writer.java","method":"writeFields"},
  {"id":"objects","role":"allocation","file":"src/View.java","method":"buildView"},
  {"id":"lookup","role":"database","fixture":"resources/data.sql","probe":0,"query":"Region equality, ordered by id","table":"app.items","columns":["region","id"]}
]
```

Run from the checkout. Replace the example paths and model tag. Omit --prepare after building the images with the V9 dependency lock.

```bash
python3 -m enterprise.campaign ~/private/baseline.zip ~/private/targets.json \
  --model qwen2.5-coder:14b --prepare --approve-local-run
```

The command prints the private evidence directory under ~/.evolution-lab/private/v9. Open report.json using **Inspect a PostgreSQL campaign** at /evolve after starting python3 app.py. The browser reads it locally. Protect the output directory. Patches, cases and diagnostics may contain private project information. A patch is a proposal even when the report rejects it. No application patch is automatically applied or published.

## Controls

- The four roles use independent prompts with one installed model. The host selects the scope and enforces acceptance. A Java change must replace one concrete, uniquely named method body. The parser checks both snapshots. The compiler and test suite run before scoring. Only syntax and compilation failures get up to two retries. No human patch correction is part of this path. An index proposal must name the configured table and one to four approved columns. Review index size and write overhead separately.
- Local SQLite memory stores response hashes, target IDs and outcomes. The scope includes the ZIP bytes, targets and model tag. An identical proposal in that scope is skipped. Previous outcomes inform subsequent prompts. Use immutable local model tags. Memory does not replace the trial report.
- Calibration uses search traffic. The three slowest eligible paginated families receive new last, first, singleton and past-end pages. The baseline supplies canonical JSON digests after cardinality and boundary checks. Review the baseline independently because it can carry forward existing defects. Holdout answers never go into prompts. The load generator balances the families and reserves another quarter of requests for the two slowest families.
- Each candidate is compared with the unchanged starting tree in eight blocks of 112 requests per arm, six clients, four candidate-first and four baseline-first. Each pair uses the same shuffled GETs. Responses, ordering and pagination must match. The web dashboard reports the median paired p95 improvement. The one-sided exact sign test counts only improvements strictly above 5%. Multiply p by the declared number of targets, including failures, and cap at 1. Require adjusted p ≤ 0.05, no paired p95 regression above 10%, and no protected route median p95 ratio above 1.10. With seven targets all eight blocks must win. The block is the statistical unit. Repeated trials on one machine can be correlated. Replicate on a separate host before deployment.
- Query plans are diagnostics. Faster SELECTs alone do not establish an HTTP improvement. Holdout results do not determine the next prompt. Do not pool repeated campaigns to bypass the correction.

## Verification

```bash
python3 -m unittest discover -s tests
node --check web/evolve.js
python3 tests/app_ui.py
```

The browser test requires Playwright and Chromium. The mocked campaign test exercises orchestration and rejection. Run the command above against a trusted fixture for an actual Docker and Ollama integration test.
