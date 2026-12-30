# Bellbotics / Evolution Lab

[Optional FailureGuard checks](docs/FAILUREGUARD.md) · Verify ordering and pagination across the full synthetic claims collection.

**[Final research report · 28 December 2026](docs/FINAL-RESEARCH-REPORT.md)** · Research closed

Can a coding agent improve unfamiliar software without being told what to optimize? A Pngtastic patch reduced paired p95 latency by **44.70%** on one host and **34.91%** on another. WarehouseFlow improved **37.56%** locally. PetClinic improved **90.12%** locally, but an unresolved response-ordering difference kept the baseline in place.

The memory A/B study found **no demonstrated advantage from prior experiment summaries**. The original study had no accepted patches in either arm. A separate host accepted two of four without memory and one of four with memory. Only one matched pair differed. The replication reused the same 20 submissions.

[Five-application results](docs/FINAL-RESEARCH-REPORT.md#4-five-application-portfolio) · [Memory study](docs/FINAL-RESEARCH-REPORT.md#5-does-experimental-memory-help) · [Frozen evaluation harness](https://github.com/Bellbotics/evolution-lab/tree/0642f84f5590d655aea5a5d83ac4767ac60d3042) · [Replication data](https://github.com/Bellbotics/evolution-lab/blob/f5c7625bec82677bbf3e402cf549cd6c67c80987/docs/experiments/memory-study-runs/20261228T220921Z/summary.json)

## Run the lab

This branch contains the V7 software. The report links to the later research versions and frozen experiment records.

**[Run V7 on a Mac](docs/EVOLUTION7.md)** · Start Docker Desktop and run `python3 app.py`. Open [V7 · Autonomous run](http://127.0.0.1:8787/evolve). Explore source relationships, profile the running service and measure each change against the last retained version. Use rules for the demo or a local model for independent proposals. [Session and export guide](docs/AUTONOMOUS.md).

Compare complete running HTTP services, investigate a proposed change and export evidence for human review. The bundled Spring Boot and Rails APIs model a fictional claims workflow. They are independent examples with invented routes and identities. No VA API, production records or credentials are required.

**New in V5** — Import a Java or Ruby repository without writing an adapter first. Review a proposed run plan, check dependencies, attach JUnit results, provision optional mocks and PostgreSQL, and compare one change against a measured baseline. [Private repository walkthrough](docs/PRIVATE-RUN.md)

**Have an original Java ZIP and a private JSON profile?** Start Docker Desktop and the dashboard, then choose [Private run](docs/PRIVATE-RUN.md#private-run-with-a-matching-profile). Select both files once. After approval V5 prepares dependencies, runs the configured tests and compares a specific edit. Subsequent runs need only the unchanged ZIP and your approval.

## Start on a Mac

1. Open Terminal. Confirm `git --version` and `python3 --version` work. Use Python 3.10 or later, preferably 3.12. If Git is missing, run `xcode-select --install`. [Python for macOS](https://www.python.org/downloads/macos/).
2. For a fresh install run the commands below.

```bash
mkdir -p ~/Documents
cd ~/Documents
git clone https://github.com/Bellbotics/evolution-lab.git
cd evolution-lab
python3 app.py
```

Already have a checkout? Stop the old server with Control-C. From the existing checkout, use the commands below instead. Save any local edits first. Your existing .lab history stays in place.

```bash
git status --short
git switch main
git pull --ff-only origin main
python3 app.py
```

3. Open [API lab](http://127.0.0.1:8787/enterprise) if it doesn't open automatically. Keep Terminal running. The first view is an actual [recorded Linux run](https://github.com/Bellbotics/evolution-lab/actions/runs/52162099250). It requires no downloads beyond this repository. Local history takes precedence once you run an experiment. Use [Python lab](http://127.0.0.1:8787/) for the original V3 interface.
4. For a live run, install and start [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/). Wait for the engine to be ready. In a second Terminal window from your repository folder, run the following. Adjust the directory if you cloned elsewhere.

```bash
cd ~/Documents/evolution-lab
docker info
sh enterprise/build.sh
```

5. Wait for **Three V5 images ready**. The first build downloads dependencies. Java, Ruby, Rails, Maven and the probe runtime are inside the images. No host JDK or Ruby installation is required. Rebuild after pulling changes. Open the Docker setup panel and click **Check again**, then **Compare both APIs**. Leave the app running while the jobs execute. This uses real HTTP traffic inside Docker. No model is involved.
6. Watch **Arena**. Each service starts with repeated reads, tries a deliberately incorrect alternative and then tries a batched implementation. A faster wrong result must be rejected. Expand **Compatibility** to inspect case status, latency and calls to the simulated dependency. If a challenger leads, the host retests both builds against reserved data. A noisy run may keep the baseline. **Review** offers a diff and draft only for a qualifying change. **Export evidence** includes source and may contain private information. Keep it local.
7. Use **New experiment** to change concurrency, select an objective, set a minimum gain or upload synthetic data. The instruction goes to selected local models. It does not convert prose into test assertions. **Portfolio** reopens recent local runs. **Stop after step** is cooperative. Stop the server with Control-C once idle.

### First V5 experiment

Select **Try V5 setup**. This uses a synthetic Ruby directory and generates its missing adapter. Select **Preview local edit**. The proposed change stops searching when it finds the first match. Review the test command, check the trust box and select **Run offline build & tests**. Choose **Save as new snapshot**, leave the local edit enabled, review the final commands, approve them and select **Start experiment**. Inspect **Arena**, **Compatibility** and **Review**. The initial and reserved lookups use different regions. A draft is offered only after a qualifying measured gain.

### Bring an API

Start with [the small imported example](enterprise/example). Choose **Import API → Local folder**, select `enterprise/example`, then **Analyze application**. Inspect the adapter. Make a separate copy of status.rb outside the project and change `sleep 0.035` to `sleep 0.001`. Under **Configure experiment → Local models and custom proposal**, supply that copy, review the commands and approve. This artificial delay tests the workflow. A real project needs representative cases.

[API adapter guide, measurement definitions and limits](docs/API-LAB.md) · [Shared OpenAPI contract](enterprise/openapi.json) · [Operating boundary](SECURITY.md)

### Optional local AI and QA

Install [Ollama](https://ollama.com/download/mac), start it, and run `ollama pull qwen2.5-coder:1.5b`. Only use installed local models. Click **Check again**, open **New experiment**, expand **Local models and custom proposal**, then select a model. Model proposals may be rejected or duplicate prior work. You don't need a GitHub login for these comparisons.

```bash
python3 -m unittest discover -s tests -v
python3 tests/endurance.py
# After building the API images
python3 tests/twins.py
python3 tests/extensions.py
```

The isolated offline endurance check schedules work for 45 seconds and has a two-minute ceiling. Docker builds, full API replays and AI calls are separate jobs and can take longer. A release push containing `[live-qa]` also runs the opt-in local model checks in GitHub Actions.

---

## Python lab (V3 compatibility)

After starting the server, click **Python lab** or go to [the original dashboard](http://127.0.0.1:8787/). The following instructions apply only to that dashboard. When app.py opens the API workspace, use the Python lab link in the top bar.

![A measured offline Top ten experiment showing the winning branch, timing, memory and generated source](docs/dashboard.png)

## First install on a Mac

Start with the offline demo. You only need Git and Python 3.10 or newer. No account, Docker, Ollama or Python packages are required. If you already have a clone, skip to [upgrading](#upgrade-from-v2-on-macos).

Open Terminal and check both tools before cloning.

```bash
git --version
python3 --version
```

If Git is missing, run `xcode-select --install` and finish the installer. If Python is missing or older than 3.10, install [Python for macOS](https://www.python.org/downloads/macos/) and check again. Then run each command below in order. Stop if a command fails.

```bash
git clone https://github.com/Bellbotics/evolution-lab.git
cd evolution-lab
python3 -m unittest discover -s tests -v
python3 app.py
```

Look for `OK` at the end of the tests. For Python runs, open [127.0.0.1:8787](http://127.0.0.1:8787). Keep that Terminal open. If the port is busy, stop the previous instance before starting another. For a different port run `python3 app.py --port 8788`. Use one instance per folder.

1. Click **Run the offline experiment**. The baseline and 16 bundled programs process 20,000 synthetic transactions. Wait for **Complete** and **17 / 17 trials**. The default example should show **13 / 17** passed and **4 rejected**. Four programs intentionally get the wrong answer. Your winner and timings may vary.
2. Click a coral point. Read the failing source and follow **Parent** to see the previous leader. In offline mode the parent marks the incumbent when the fixed program was tested.
3. Click **Follow winner** and switch to **Score**. Lower is better. Check the fresh-data speed and memory at the top. A good search score can fail to generalize.
4. Select **New run** to try merging intervals or ranking integers by frequency. Change the seed, row count or timing repeats. JSON exports capture source, measurements, configuration and decisions.
5. Pause at a trial boundary before stopping with Control-C. Relaunch from the same folder and select the run in history to resume. A forced stop can lose the pending attempt. Do not launch two servers against one database.

![Inspect a selected implementation and show only failed trials](docs/scores.png)

## Upgrade from V2 on macOS

Stop the previous server with Control-C. Open Docker Desktop and run the following in Terminal. Substitute your clone's location if necessary.

```bash
cd ~/Documents/evolution-lab
git status --short
git switch main
git pull --ff-only origin main
docker build -t bellbotics-evolution:3 worker
python3 verify_docker.py
python3 -m unittest discover -s tests -v
python3 app.py
```

If you have local edits, save them separately before switching branches or pulling. The app adds a projects table to .lab/lab.sqlite and retains V2 history. A V2 image alone is insufficient for V3. Use the exact [dashboard URL](http://127.0.0.1:8787) and refresh any older browser tabs. Check [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) if Docker is missing.

## First custom experiment

Install and open [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/). Wait for the engine to start. Keep the app running. Open a second Terminal tab in the folder containing `app.py` and run these commands.

```bash
docker info
docker build -t bellbotics-evolution:3 worker
python3 verify_docker.py
```

Look for **Docker worker and independent checks passed.** Return to the dashboard.

1. Click **Upload → Load example → Save & configure**. A two-file comparison needs Docker only. No model or GitHub credentials are needed.
2. Set **Fastest median runtime** and click **Start experiment**. Trial 0 scans every store's transactions independently. Trial 1 totals each store in one pass. Compare three search cases and a separate 1,603-row holdout. Expect two correct implementations. Timing and promotion depend on your hardware.
3. Click a node and scroll to **Code comparison**. The original is on the left and the selected trial on the right. Search measurements differ from the final fresh-data cards. **Follow winner** returns to the selected champion.
4. After a challenger passes holdout, use **Save .py** or **Git patch** for local review. A custom patch targets solve.py. Inspect the code before use. **Draft PR** is optional.
5. Choose **New run** to reuse a saved challenge. The four-character suffix distinguishes duplicate names.

## Upload your own files

Use one UTF-8 Python file containing just `def solve(rows):` with no type annotations, imports, decorators or external helpers. Maximum 6,000 characters. The worker accepts a restricted set of built-ins and methods listed in worker/run.py. Do not mutate input. Return JSON-compatible values using string object keys. Wrap an existing function manually if necessary. Uploading a folder or installing third-party dependencies inside a run is unsupported.

**CSV example.** Open Upload without loading the example. Fill the name and business rules, such as “Sum valid integer amounts by store. Include refunds. Keep stores with no valid sales at zero.” Choose these files directly from the examples folder.

| Field | Example |
| --- | --- |
| Original Python | refunds.py |
| Comparison Python | one_pass.py, or leave blank for AI generation |
| Search dataset | refunds.csv |
| Expected result | `{"A":375,"B":700,"C":0}` |
| Holdout dataset | check.csv |
| Holdout expected result | `{"D":-20,"E":0,"F":0}` |

CSV headers become dictionary keys. Lowercase true, false, null and simple signed numbers are converted to JSON types. Empty fields stay empty strings. Use JSON arrays if types must be exact. Use larger datasets to measure real performance. The small CSV files demonstrate correctness.

**JSON test suites.** Choose **Test suite** for multiple cases. See [cases.json](examples/cases.json). Each case supplies rows and a trusted expected result. The last case per group is benchmarked. For example a solver summing integers would use the following file.

```json
{
  "search": [{"rows": [], "expected": 0}, {"rows": [8, -3], "expected": 5}],
  "holdout": [{"rows": [10, -10, 2], "expected": 2}]
}
```

Include 1–30 cases per group with no shared input, up to 100,000 total rows per group. The last input in each group must be nonempty. The entire request including JSON escaping must fit in 8 MB. Keep aggregate output below 1.2 MB per group. The server checks format on save. The upload form checks Python syntax first. Business results are checked in the Docker run. Written rules guide generation. Only cases with expected outputs enforce domain rules. Compare exact JSON values, including list order and numeric representation. No fuzzy matching. A wrong baseline stops the run. A failed holdout blocks publishing.

**Optimization.** Choose 100% time, 100% memory, 70/30 balanced or 30/70 memory-first. Correctness is mandatory. The 2% promotion threshold applies to the chosen score. For uploaded datasets the seed controls model sampling, leaving your data unchanged.

**Original AI generation.** Switch Search method to AI generation and select 1–4 installed local Ollama models. Each receives source, written business rules, the objective and optionally prior source and feedback. Input files and expected results are omitted from prompts, although code, rules and error messages can themselves contain sensitive information. Only use trusted models running locally. See setup below.

**Draft PR.** Install [GitHub CLI](https://cli.github.com/) and authenticate with `gh auth login --hostname github.com`. After inspecting the winning proposal, enter the owner/repository and existing Python path in Draft PR. The target on its default branch must exactly match the original normalized source (LF, single trailing newline). Type the displayed confirmation and click **Create draft PR**. This creates a new evolution/run-id branch, commits only the winner and opens a draft against the default branch. There is no automatic merge. An existing branch, mismatched source or insufficient permissions stops publication. Check the repository before retrying a partial failure. For a file that does not yet exist on GitHub, use Save .py instead.

## Enable original AI proposals

Install and open [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/) and [Ollama for Mac](https://ollama.com/download/mac). Check their current system requirements and Docker licensing for your use. Use local model tags only. Initial pulls need internet access. Open a second Terminal in the project folder.

```bash
docker info
docker build -t bellbotics-evolution:3 worker
python3 verify_docker.py
ollama pull qwen2.5-coder:3b
ollama pull qwen2.5-coder:1.5b
ollama list
```

The worker check must accept a valid implementation and reject a bad one. Rebuild after any change to worker/run.py. If the host is low on memory start with one small model. No Docker socket is passed to a candidate.

1. Open **New run → AI generation**. Reopen the dialog after installing models to refresh detection.
2. Start with Signed totals, 5 trials, 5,000 rows, 5 repeats and one model. Confirm there is source code and at least one passing AI proposal in the journal. A failed generation consumes its attempt. Increase the output allowance if JSON is cut off.
3. For a comparison, select two models and 9 total trials. The baseline runs once and each model gets four turns. Both see the current champion. Up to four models can participate. The model table counts attempts, passes, promotions and reported output tokens on parsed responses. Failed responses may consume additional tokens.
4. Leave memory on for reuse of successful and rejected examples across runs of the same task. Memory retrieves up to two of each from the most recent 50 attempts. Disable it for a clean historical comparison. The incumbent is still provided. This is retrieval, without model retraining.
5. Use separate one-model runs with identical settings, memory off, swapped order and several seeds for a fairer comparison. Run one compute-heavy job at a time.

### Overnight sessions

![The local model and time controls, as shown on a host without those services](docs/overnight.png)

First finish a short live run. Stop the server, connect power, leave the lid open and use this launch command to inhibit idle sleep while the process runs.

```bash
caffeinate -i python3 app.py
```

Select AI generation and **8 hours · 301 trials**. That is one baseline and up to 300 model requests, each requesting at most 768 output tokens by default. Adjust the limits before starting. The app ends at the trial limit or time budget, reserving time for final checks. Startup, cleanup or an in-flight call can extend the wall time. Closing the browser is fine. Keep the Terminal, Docker and Ollama running. Pause waits for the current attempt. Three consecutive missing proposals stop a long run for inspection. Run data is in `.lab/lab.sqlite`, excluded from Git. Keep the folder on local storage.

### Review changes with Git

The Git patch button appears after a non-baseline winner passes fresh correctness checks. It is a proposal even if timing regresses. Open the downloaded patch as text and inspect the run's raw samples. With a committed project, copy the run ID from the dashboard footer.

```bash
RUN=replace_with_run_id
python3 review.py "$RUN"
python3 review.py "$RUN" --branch
git diff HEAD "review/evolution-$RUN"
```

The second command creates a local review branch from HEAD via a temporary index. It leaves your checkout, staged work and remote untouched. It fails if the patch no longer applies or that branch exists. Do not run generated programs on the host. The offline path checks shipped references and refuses a modified baseline. Keep proposed changes on their review branches until independently reviewed and tested.

## How the experiment works

- **tasks.py** defines three synthetic problems, reference answers, edge cases and fixed offline variants. Each challenge in **challenges/** is a single Python function. The built-in challenges generate synthetic inputs. Custom challenges use the local import workflow.
- **engine.py** handles SQLite, local Ollama requests, Docker, selection and final evaluation. Local Ollama endpoints are [generate](https://docs.ollama.com/api/generate) and [tags](https://docs.ollama.com/api/tags). The application never asks for a cloud API key. Use locally downloaded models and disable cloud features in Ollama if you require offline operation.
- **worker/run.py** measures the solver only. It rejects input mutations, inconsistent outputs and unsupported syntax. It returns results to the host for comparison. A timed median excludes model generation, process startup and input generation. Memory is peak traced Python allocations in a separate pass, excluding input storage and overall process overhead.
- **Selection** defaults to 0.70 × median time ratio + 0.30 × peak allocation ratio relative to baseline. Candidates must pass every case and improve the current score by more than 2%. Holdout uses seed + 7,919. The final speed ratio is baseline time divided by winner time. Rerun with different seeds and more repeats before trusting a small win.
- **app.py and web/** provide a loopback-only dashboard with live polling, history, graph navigation and exports.
- **Scope** is optimization of pure Python functions using allowed built-ins. Models can propose new implementations. Arbitrary projects, imports, infrastructure access and deployment are outside the execution contract.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No models | Open Ollama, confirm ollama list, then reopen New run. The server expects port 11434. |
| Worker unavailable | Wait for Docker Desktop, verify the active Docker context and rerun the build and verification commands. |
| Generation error | Inspect journal feedback. Try one model, more output tokens, or a smaller local model. |
| Timeouts | Reduce rows or repeats. CPU and response limits apply to the whole worker. |
| All candidates rejected | Inspect the contract, syntax and test failures. A baseline win is legitimate. |
| No Git patch | Finish fresh-data validation and confirm that a challenger won. |
| Browser says blocked | Use the exact 127.0.0.1 URL printed by the current server and reload to refresh the session token. |

See [SECURITY.md](SECURITY.md) for isolation assumptions and [the extension guide](docs/EXTENDING.md) for adding challenges.

## Reproduce the QA checks

The standard test suite uses the Python standard library. For browser checks, install Playwright in a temporary virtual environment and build the Docker worker first.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/browser.py
python3 tests/long_ui.py
```

The long dashboard test uses 300 simulated proposals and measurements plus a baseline. It covers navigation, error correction and exporting the whole journal. To exercise real generation, run Ollama, pull qwen2.5-coder:1.5b and run `python3 tests/live_ollama.py`. A push with `[live-qa]` in the head commit message also requests this optional Linux CI job. It downloads a model and uses the bundled synthetic example. No GitHub PR is sent by these tests.

### Mac browser and endurance checks

With the Playwright environment above, run `python3 -m playwright install webkit` and `python3 tests/webkit.py`. This checks pause, reload, resume, trial inspection, export and sample setup in WebKit. It stops before the Docker step.

Run `python3 tests/endurance.py` for a short offline check. It schedules experiments for 45 seconds by default and uses a temporary database. The last experiment may finish a few seconds later. A watchdog stops the test within two minutes. A timeout is a failure. Look for the final `passed` event after the export, trial counts and SQLite integrity checks. Docker and Ollama are unnecessary. The separate overnight AI preset is optional and never starts during QA.
