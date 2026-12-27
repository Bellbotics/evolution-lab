# V5 operator guide

## What is actually running?

The Python host selects a repository snapshot, generates fixed cases, starts a synthetic HTTP dependency backed by SQLite in a probe container, and starts one candidate API in the same network namespace. No published ports, external service access or host mounts are required. Each trial gets a new database and service. Measurements come from a separate Python HTTP client. The host owns expected responses, scoring, source history and publication. Models propose code only. This is an executable test environment for a bounded workflow, not a replica of VA infrastructure.

The two reference services use the same [OpenAPI document](../enterprise/openapi.json). GET /v1/claims pages by four records. GET /v1/claims/{id} enforces owner visibility. POST /v1/receipts registers a synthetic receipt using Idempotency-Key. The strings Bearer demo-a and Bearer demo-b are test switches, not authentication suitable for a deployed system. Data includes negative amounts, zeros and nulls. The [dataset template](../web/records.json) can be changed via the UI. Use two groups of 2–40 records and distinct IDs per group. No identical records across groups. The twin simulates normal, slow, unavailable and pool-full responses. Pool-full is an injected failure, not literal exhaustion of a production database. Recovery, retry and audit checks are real requests.

### Import and run your own source

- Use an authorized ZIP, a folder or an owner/repo and optional Git ref. Remote import resolves a commit with the local GitHub CLI and downloads the project archive. To use GitHub Enterprise Server, authenticate with `gh auth login --hostname YOUR_HOST` then launch with `LAB_GITHUB_HOST=YOUR_HOST python3 app.py`. Restart to change hosts. Network and host policies apply.
- A project without an adapter opens the [V5 planner](PRIVATE-RUN.md) over Discovery. The scanner counts route declarations, source/test files and dependency hints. It recognizes common Maven, Gradle and Rails conventions. Static hints can miss dynamic routes and include false positives. Expand a route to view the matching file and line. Compose and OpenAPI filenames are inventoried. No repository scripts run during discovery. The latest 25 snapshots can be reopened under Import.
- For a monorepo enter an optional relative subdirectory. Try Bellbotics/evolution-lab at main with enterprise/example. Only that subtree is kept after the complete archive passes the limits.
- Choose the project root containing the build manifest. Maximum 6,000 files and 32 MiB expanded. Remove symlinks, secrets and build products. Only regular files are copied, without executable bits. Invoke scripts via sh, ruby or another interpreter.
- Use [enterprise/example](../enterprise/example) as the minimal contract. Include lab.json, cases.json, openapi.json and your application files at the root. Select one target source file (up to 50,000 characters). The whole service runs on each trial. Try a supported local rewrite, supply a replacement file, choose a model or run only the baseline. A version with no runnable adapter is never presented as optimized.
- For real Maven, Gradle, Rails or RSpec suites, provide a reviewed, prebuilt **local** Linux image with dependencies cached. Set image to a local name:tag. No pulls occur during tests. Include sh, sleep, tar and cat. Run as numeric UID 1000 in writable /tmp with HOME=/tmp, two CPUs, 1 GiB memory, 384 MiB tmpfs and cgroup v2. Commands run with network access only to loopback. Stage build caches in the image outside /tmp. No live services, network package managers, interactive prompts or Docker socket. A custom adapter can start its own local fixture process. Use a separate fixture for any external dependency.
- tests and start are argument arrays. tests must exit successfully within 90 seconds. start must stay in the foreground and bind to the specified loopback port within about 40 seconds. Reserve port 9091 for the claims simulator. For example, a prebuilt Maven runtime could use `["mvn","-o","-Dmaven.repo.local=/deps","test"]` followed by a project-specific offline startup command. Rails projects can run `["bundle","exec","rspec"]` then Puma against config.ru. The included reference Java and Ruby checks compile or syntax-check before HTTP verification. They are not full upstream project test suites.
- Custom cases use search and holdout arrays of 1–60 cases. Each includes name, relative path, method, status and expected JSON value. Optional headers are synthetic strings and body is a serialized request string. Mark at least one GET per group with load=true. Use disjoint request inputs. OpenAPI JSON must list the methods, path templates and exact response codes. The lab verifies these declarations plus application/json, status and exact response values, including ordering and types. It does not implement every OpenAPI or JSON Schema feature. Custom services must implement additional database invariants, event and log checks in their own suite. The twin audit gate only applies to the built-in claims protocol.
- The target code, candidate, support files and tests run in fresh containers. cases.json and records.json are held by the host. When importing bundled reference projects, keep twin set to claims only for compatible implementations. Slow profile delays only the built-in dependency.

## Optional model rounds

The language, database and resilience roles are distinct instructions within the same sequential search. Each model receives the current leading source, aggregate measurements and recent trial decisions. No holdout answer is sent. Choose rotate and three rounds with one model to run all three roles. Each round uses one generation per selected model per service, with at most three models and four rounds. Models propose one replacement file at a time. The deterministic negative control and batched implementation run first on bundled projects. These controls do not require AI.

## Decisions and evidence

| Objective | Lower is better |
| --- | --- |
| P95 latency | Candidate P95 divided by baseline P95 |
| Throughput | Baseline requests/sec divided by candidate requests/sec |
| Balanced | 50% latency, 25% CPU, 25% memory ratios |
| Cost | 75% CPU, 25% memory ratios |
| Resilience | Ratio of slowest individual contract check latencies |
| Maintainability | Ratio of branch-token counts in the selected source |
| Modernization | Equal weight for branch-token and P95 ratios |

The last two scores are heuristics. Review the diff manually. CPU comes from the API container's cgroup usage delta divided by load requests. The reading includes overhead. Memory is the larger of two cgroup readings, not a peak measurement. P95 is the nearest-rank statistic of client elapsed times after three warmup requests. The service, simulated dependency, client and machine all influence latency. Concurrent clients use a fixed request count. Failure discovery is independent of timing. The Arena includes an intentionally broken control on the bundled tasks.

Each successful challenger must improve the current score by more than 2% in search. The best challenger and original are rerun against the reserved inputs. To qualify for review, both must pass all required checks, the gain must meet the configured threshold, and P95 cannot regress by more than 10%. Inconclusive or failed trials retain the original. A single experiment is not statistical proof. Repeat with real-world distributions in an authorized test environment. Never add projected savings for alternative implementations of the same workload. CPU scenarios exclude fixed capacity, memory pricing and migration costs.

Export evidence locally. For an eligible change download the source or apply the Git patch from the root of the original application with `git apply --check path/to/change.patch` before applying. A draft PR uses gh, a single existing file on the repository default branch, exact baseline bytes and typed confirmation of the host and destination. A remote branch can remain if the final call is refused. Check GitHub before retrying. No auto-merge or deployment. Discard the draft or revert a reviewed commit and restore the prior deployment to roll back.

## Troubleshooting

- If Docker images are missing, start Docker Desktop, confirm the local Docker context and run `sh enterprise/build.sh` again. The probe uses :5 and the two reference runtimes use :4. The independent Python upload worker still uses :3.
- If a run stops during startup, read the first rejected step in Arena. Check the command, runtime, offline dependencies, port and memory. Restore the original before benchmarking.
- If you don't see a patch, inspect Compatibility, the minimum improvement and P95 guardrail. A failure is a useful outcome.
- Models use the local Ollama API and bounded context. Large source files may be truncated by the model. It can propose invalid or duplicate files. Keep AI edits small. Review every proposed change.
- To reproduce a benchmark, use the same snapshot, model versions, inputs, images, profile, count, target, and objective. Host load and model generation will vary. Historic examples reflect the linked build, not your machine.
