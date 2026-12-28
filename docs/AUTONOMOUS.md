# Evolution Lab 6 | Autonomous runs

## First run on a Mac

Use Python 3.10+ and a local Docker Desktop engine and builder. Start Docker Desktop first. From the checkout run `caffeinate -i python3 app.py`. Leave Terminal running, the Mac plugged in and the lid open. Choose **V7 · Autonomous run** in the API workspace or open [the dashboard](http://127.0.0.1:8787/evolve).

1. Click **Try a two-file Java example**. Expand the inventory and commands. Two helpers use a regular expression inside a loop where literal replacement may work. The example runs a small Java test, then starts an HTTP server. It needs no private inputs or model.
2. Use **Local rules only**, two attempts and 30 requests to get familiar with the workflow. Approve the trusted demo and start. Cold setup needs network access to fetch public Java libraries and Docker base images. Do not run other benchmarks at the same time.
3. Observe baseline checks, initial traffic, candidate measurements and reserved traffic. A run can legitimately retain zero, one or two changes. Expand each proposal to compare parent and candidate metrics and see the actual diff. A result with two retained generations means the second change was tested with the first already applied.
4. Pause or stop at an operation boundary. Reload or restart the app and select your session in the history menu. Continue rechecks the last retained tree and starts a new time and proposal allowance. Each budget allows up to 500 attempts. Continue with another budget as needed. Larger sessions use more local disk and memory. Close the browser without stopping the server if desired. Restarting the server requires manual continuation.
5. Review retained generations from oldest to newest. Approving a contiguous prefix enables a local patch for that prefix. Rejection blocks export of that generation and its descendants and blocks continuation until resolved. Start a new session to try a separate branch. Approvals never edit, commit or publish anything. Apply only in a separate private working copy after independent review, first checking with `git apply --check` from the project root.

## Use your own project

Choose an unchanged ZIP up to 32 MiB with its matching V5 Java JSON profile the first time, then click **Scan project**. The approved profile is remembered by archive digest. V6 reads the included files, fixture overlay and test commands. It ignores any predefined edit. Preserve the original ZIP bytes. Changing a profile or archive requires a fresh review. Only included files participate in the build.

Alternatively use a ZIP containing lab.json, cases.json and openapi.json as described in [the adapter guide](PRIVATE-RUN.md). Use embedded data or loopback mock routes. Java uses the verified Java 21 runtime with the public classpath under /opt/fixtures. For Ruby build the V5 images first with `sh enterprise/build.sh`. Only projects compatible with these offline images can run. Ordinary repositories without a profile or adapter need V5 preparation. An arbitrary dependency graph cannot be recreated automatically.

## Optional AI

Run a trusted local Ollama installation with cloud access disabled. With any old Ollama instance stopped, use a separate Terminal to run `OLLAMA_NO_CLOUD=1 ollama serve`. In another window install a local coding model with `ollama pull qwen2.5-coder:7b` if the machine has enough memory. Model downloads are public network activity. Confirm the model is installed locally. Do not use remote inference, forwarding services or an untrusted local endpoint. Use rules only if source cannot be shared with a local model.

Choose **Rules + local AI** or **Local AI only**, refresh models, choose an installed model and check the consent box. Only this mode sends code excerpts to a local model. V6 contacts the fixed loopback port 11434 with direct HTTP, ignores cloud-tagged models and does not follow redirects. A service listening there must itself be trusted to stay offline. No API key is needed. Try a short run before choosing the eight-hour preset. Approval is per run. Settings for duration and attempts can change on continuation.

## What the numbers mean

* Static patterns prioritize suspected costs across eligible Java and Ruby files. This is not a runtime profiler. A generation changes one source file. Rules target specific expression patterns and a narrow JPA key-filter case. Check ordering, nulls, transaction scope and database plans independently. Test and fixture exclusions use path conventions. Inspect unusual layouts.
* In mixed mode the engine alternates available rules and model edits, then continues model exploration if rules run out. The model receives the current code excerpt, goal, signals and up to six trial outcomes. The session skips identical proposals. It does not train weights or share memory with other projects.
* Each build and command runs inside the existing restricted containers. HTTP scenarios compare expected status, JSON and content type. The current version must pass initial and reserved checks. Each candidate must pass initial checks and the selected minimum gain, then pass reserved checks and beat both the previously recorded and fresh parent measurement. A p95 regression above 10% fails the gate. Gains are relative to the parent, never additive. Each new retained version is the next parent.
* CPU is measured in milliseconds per request, memory is sampled container usage, throughput is requests per second, downstream counts are instrumented mock calls. Balanced weights p95 at 50%, CPU and memory at 25% each. Repeated reserved cases can overfit. Use fresh validation workloads before production review. Command success alone cannot show full coverage or projected savings.
* Time limits stop scheduling between operations. An active build, model call, download or trial may finish later. Trials inherit container caps of two CPUs and 1 GiB per container. Docker image builds, host processes and Ollama are outside these caps. Select smaller models for limited hardware.

## Privacy and recovery

Keep private inputs and downloads outside the public repository and synced folders. Use a single-user approved device. Only run trusted source and profiles. Container isolation does not make untrusted code safe. The app stores original ZIPs, profile copies, patches, diagnostics and history unencrypted in `~/.evolution-lab/private/evolution/<session>/`. Saved profiles reside in the adjacent profiles directory. With the server stopped you can remove a specific session and matching profile to forget them. Do not post screenshots or session files publicly. If startup fails, check Docker Desktop, public downloads and reviewed commands, then continue. A baseline mismatch requires checking the fixtures before trying a new session.
