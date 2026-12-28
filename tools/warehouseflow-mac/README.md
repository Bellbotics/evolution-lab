# WarehouseFlow on a MacBook Pro

This launcher uses the Mac as a local benchmark host. It runs Linux taskset inside a native-architecture Docker Desktop VM. CPU assignments are Linux vCPUs. macOS can still schedule other work on the physical cores. The launcher neither registers a persistent runner nor accepts jobs from GitHub.

## Start

Use a clean checkout with Git push access to Bellbotics/evolution-lab, Docker Desktop running locally with at least four CPUs and preferably 6 GB RAM, and AC power. Stop other containers and heavy apps, pause background jobs, leave the lid open and let the Mac cool. Do not use a remote Docker daemon. No Java, Python or Maven installation is needed on macOS.

From the repository root run

```bash
bash tools/warehouseflow-mac/run.sh
```

Docker downloads a pinned multi-architecture Maven/JDK image, Linux packages and dependencies. The build uses a new temporary context with the pinned application, frozen Git inputs and launcher files. The measurement runs with external networking disabled. Only the results folder is mounted. The Mac handles Git authentication after measurement.

The script creates a **public results branch** on origin. It commits the audited summary, per-request latency arrays, paired blocks, verdicts, protected-route mask, synthetic response hashes and SQL counts. Host names, personal file paths, source trees, credentials and application logs are excluded. If push fails, use the displayed retry command from the same checkout. Do not rerun to get a different result.

## What counts

The launcher extracts the original V11 tree and the previously published WarehouseFlow driver, workload, oracle and patch by Git object ID. A clean build and upstream test run for each version precede 160-product and 320-product functional checks. The original control and candidate comparisons, when allowed, each contain 3,584 timed requests. The frozen driver includes HTTP transfer and JSON parsing. It excludes the response hash calculation.

The identical-build control must stay within 5% absolute median change and 10 percentage points of median absolute deviation, with no false acceptance. If it fails, the script still checks functional behavior and publishes the failed control. It skips candidate timing. If stable, the candidate needs all eight paired blocks to exceed 5% improvement, adjusted one-sided p at most 0.05 and the original regression guards. The summary distinguishes a failed control from a measured candidate that missed the threshold. The untimed SQL diagnostic runs separately.

## Validation scope

The Linux rehearsal rebuilt both versions, reran functional and SQL checks and used archived timings to exercise the failed-control reporting path. No new laptop measurements were obtained during preparation. The Mac Docker launch and authenticated result push require the user's machine. The previous [control and patch](../../docs/experiments/warehouseflow-codex/) remain unchanged.

## Movement timestamp compatibility

The frozen fixture inserts a SQL TIMESTAMP with no offset. The application maps that value to a Java Instant. The reference run interpreted January 1, 2025 at noon in America/New_York, yielding 17:00Z. A JVM running in UTC instead returned 12:00Z and failed verification on the unmodified baseline.

The measurement entrypoint now sets the JVM time zone to America/New_York for both builds and the SQL diagnostic. This does not change your Mac's clock, the fixture, the patch, the expected hashes or any acceptance rule. A failure during initial discovery verification produces no latency measurement. Pull the updated branch and launch again. Keep the original response files intact.
