# Blind experiment 4 · Pngtastic

**Passed performance gates.** Median paired end-to-end p95 reduction was **44.70%**. The median block p95 was 162.31 ms for baseline and 91.53 ms for candidate. The paired reduction uses the individual block ratios. All comparisons below are from one Linux host with unverified exclusivity.

## Scope

[Pngtastic](https://github.com/depsypher/pngtastic/tree/c9d23d32ba32c3f97956612e608440c61e0466e8) is an MIT-licensed Java CLI and library for PNG processing. The measured application has no database, external service or disk reads on the request path. An external [HTTP adapter](Bridge.java) preloads immutable images and calls the public in-memory API for every request. The timer includes HTTP round-trip, image processing, Base64 output, transfer and JSON parsing. It excludes JVM startup, file access and independent pixel verification. This measures a service wrapping the library. CLI startup and standalone file processing were tested separately for correctness only.

The application process consumed 1.58 CPU seconds per second of wall time on its two assigned cores during the larger baseline verification batch. This comes from user and system ticks for the JVM divided by wall time. The experiment measures latency, without attributing savings to individual changes or claiming lower CPU consumption per image.

The [frozen protocol](protocol.md) used the Evolution Lab [harness](https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042). Workload, transport and output checks were external. The [manifest](freeze.sha256) was locked locally before generation. No external timestamp or process sandbox enforced blindness. During preflight both layering examples from the stock application failed PNG verification as truncated. Layering was excluded before freezing and remains untested on the candidate.

## Autonomous submission

A fresh Codex session received the entire upstream project and [brief](brief.txt) with three family medians. It had no prior experiments, prescribed solutions, improvement quota or holdout data in context. The evaluator knew the design. Filesystem separation was procedural and prior training exposure is unknown.

The agent submitted [one six-file Java patch](candidate.patch). It reused compression workers, streamlined filtering and scanline handling, simplified Paeth prediction and added direct 8-bit decoding. First build succeeded. Zero retries, manual corrections or timing reruns. The combined patch is one hypothesis. Its individual edits have no separate significance claims.

## Evidence

The identical-build control median was -0.31%, MAD 7.93 percentage points. It met both stability thresholds without a false positive. The candidate beat 5% in 8/8 blocks. Exact one-sided p = 0.00390625, fourfold adjusted p = 0.015625. Protected tile p95 ratio = 0.4036 against a 1.10 ceiling. No timing exclusions.

| Block | Order | Baseline p95 ms | Candidate p95 ms | Reduction |
|---:|:---:|---:|---:|---:|
| 1 | BAAB | 173.070 | 86.669 | +49.92% |
| 2 | ABBA | 185.372 | 95.713 | +48.37% |
| 3 | ABBA | 173.428 | 91.752 | +47.09% |
| 4 | BAAB | 152.647 | 85.338 | +44.09% |
| 5 | ABBA | 158.992 | 91.303 | +42.57% |
| 6 | BAAB | 165.626 | 93.933 | +43.29% |
| 7 | ABBA | 158.695 | 94.275 | +40.59% |
| 8 | BAAB | 155.595 | 85.088 | +45.31% |

Six clients, two separate warmed JVMs, 112 requests per letter. Each block averages two nearest-rank p95s per arm. The two comparisons total 7,168 timed requests. The sign test treats eight paired blocks as independent. They share JVMs, which limits inference. The [schedule](paths.json) deliberately emphasizes the two slowest discovery families. Results cover this image mix, Java 21 with tiered compilation capped at level 1, and six concurrent clients.

## Correctness and limits

- The complete upstream JUnit suite has one test method comparing 85 PNG decodes with reference RGBA files. Both builds passed. Compilation used Java 21 with Java 8 source and target flags. No Java 8 runtime was tested.
- Each build passed ten discovery and ten holdout checks plus three concurrent batches of 112 per set. All timed and warmup responses were checked. Widths were 103 and 157, with a 61×47 protected tile in both sets. The driver compared status, MIME, output length, PNG header and decoded RGBA digest. Pillow also verified PNG integrity and source pixels. Equal-size compressed representations may differ byte for byte.
- [CLI checks](cli.json) covered 28 images at levels 0, 1, 6, 9 and default. All 140 pairs preserved dimensions and source pixels and matched baseline byte counts. These checks include narrow, transparent, interlaced and indexed inputs. [Harness results](tests.json) include 123 tests, five syntax checks, Chromium, 301 simulated trials and offline endurance.
- Review the shared pool under sustained high concurrency. Its queue is unbounded and completion order can affect equal-size compression ties. No claim of production readiness, byte identity, or coverage of every optional compressor. No upstream change or merge.

## Reproduction

From this directory run `python3 audit.py control candidate` to recompute the [summary](summary.json) from raw samples. For a separate run on a Mac with Docker Desktop, use a clean full checkout of this branch, four or more Docker CPUs, no other running containers and push access. Run `bash docs/experiments/pngtastic/run.sh` at repository root. This verifies source, dependencies, frozen files and patch, builds both versions and automatically pushes results to a new timestamped branch. A failed control leaves candidate timing unscored. Keep host results separate. The Docker launcher was checked locally in parts. It was not run on Docker Desktop.

The upstream [MIT license](LICENSE-upstream.txt) covers the application source. No upstream images or JARs are redistributed here.
