"use strict";
const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const val = (id) => $(id).value.trim();
let health = {},
  current = null,
  snapshot = null,
  historyRows = [],
  selected = "",
  pane = "Overview",
  timer,
  publishing = 0,
  seq = 0;
async function api(path, body = {}) {
  const r = await fetch("/api4/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Lab": document.querySelector("[name=token]").content },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "Request failed");
  return data;
}
const tag = (label, kind = "") => `<span class="tag ${kind}">${esc(label)}</span>`;
const card = (title, v, note = "") =>
  `<article><small>${esc(title)}</small><b>${esc(v)}</b><span>${esc(note)}</span></article>`;
const stats = (a) => '<div class="stats">' + a.join("") + "</div>";
const table = (headers, rows) =>
  '<div class="scroll"><table><thead><tr>' +
  headers.map((h) => "<th>" + esc(h) + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows.map((row) => "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>").join("") +
  "</tbody></table></div>";
const fmt = (n) => (typeof n === "number" ? n.toLocaleString("en-US", { maximumFractionDigits: 2 }) : "—");
const names = { java: "Java · Spring Boot", ruby: "Ruby · Rails" };
const language = (s) =>
  s.project === s.language || current?.evidence ? names[s.language] : s.language.toUpperCase();
const metricRows = [
  ["p95", "P95 · ms"],
  ["mean", "Mean · ms"],
  ["rps", "Requests / sec"],
  ["memory", "Memory · MiB"],
  ["cpu", "CPU ms / request"],
  ["downstream", "Twin calls / request"],
  ["branches", "Branch tokens"],
];
const stamp = (t) => new Date(t * 1000).toLocaleString();
function diagram() {
  return `<svg viewBox="0 0 550 265" role="img" aria-label="Isolated workload replay against Java and Ruby APIs with a shared synthetic claims simulator">
 <text x="24" y="32" class="faint">01  /  REPLAY</text><text x="213" y="32" class="faint">02  /  API</text><text x="401" y="32" class="faint">03  /  TWIN</text>
 <path d="M146 126 C185 126 174 80 210 80 M146 126 C185 126 174 174 210 174 M340 80 C373 80 368 126 400 126 M340 174 C376 174 365 126 400 126"/>
 ${[
   [24, 99, "HTTP cases", "Same inputs"],
   [210, 53, "Java", "Spring Boot"],
   [210, 147, "Ruby", "Rails"],
   [400, 99, "Claims", "SQLite + faults"],
 ]
   .map(
     ([x, y, a, b]) =>
       `<g transform="translate(${x},${y})"><rect width="127" height="58" rx="10" fill="#1b4944" stroke="#64938a"/><circle cx="14" cy="20" r="4" fill="#cafa7b"/><text x="26" y="25">${a}</text><text x="14" y="44" class="faint">${b}</text></g>`,
   )
   .join("")}
 <path d="M26 224 H524"/><text x="26" y="247" class="faint">Separate containers   /   Same contract   /   Independent holdout</text></svg>`;
}
$("diagram").innerHTML = diagram();
async function check() {
  health = await api("health");
  const missing = Object.keys(health.images).filter((k) => !health.images[k]);
  $("ready").textContent = missing.length
    ? "Docker setup · missing " + missing.join(", ") + " · expand for instructions"
    : "All three Docker images found · " + health.models.length + " local models";
  $("models").innerHTML =
    health.models
      .map((m) => `<label class="check"><input type="checkbox" value="${esc(m)}">${esc(m)}</label>`)
      .join("") || "No local models detected. Start Ollama and check again.";
  $("saved").innerHTML = health.snapshots.map((k) => "<option>" + esc(k) + "</option>").join("");
  $("gh").textContent = "Using gh on " + health.host + ". Authenticate in Terminal before importing.";
}
function openConfig() {
  $("options").querySelector(".error").textContent = "";
  $("approve").checked = false;
  $("candidate").value = "";
  $("autoEdit").checked = true;
  $("records").value = "";
  $("models")
    .querySelectorAll("input")
    .forEach((el) => (el.checked = false));
  $("projects").value = snapshot?.ready ? "imported" : "both";
  approval();
  $("config").showModal();
}
function approval() {
  let custom = val("projects") === "imported";
  $("approval").hidden = !custom;
  $("commands").textContent = custom ? JSON.stringify(snapshot.spec, null, 2) : "";
}
function download(name, data) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type: "text/plain" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function inventory(p) {
  const map = p.endpoints
    .slice(0, 40)
    .map((x, i) => {
      const nearby = p.findings.filter((f) => f.file === x.file);
      return (
        "<details><summary>" +
        esc(x.text) +
        " → " +
        esc(x.file) +
        ":" +
        x.line +
        "</summary><p>File-level hints · validate actual calls using Compatibility after replay.</p><pre>" +
        esc(nearby.map((f) => f.kind + " · line " + f.line).join("\n") || "No local hints") +
        "</pre></details>"
      );
    })
    .join("");

  const pathList = (title, rows) =>
    `<details><summary>${esc(title)} · ${rows.length}</summary><pre>${esc(rows.join("\n") || "None found")}</pre></details>`;
  return `<article><div class="bar"><h3>${esc(p.origin)} · ${esc(p.languages.join(" / "))}</h3>${p.ready ? tag("Adapter found") : tag("Discovery only", "neutral")}</div>
 <p>${esc(p.reason || "Review the selected file and launch configuration before execution.")}</p>
 ${stats([card("Files", p.files), card("Source files", p.sources.length), card("Route hints", p.routeCount), card("Test files", p.tests.length)])}
 ${p === snapshot ? '<button class="dark" data-action="plan">Review V5 plan →</button> ' : ""}
 ${p.ready ? '<button data-action="configure" class="dark">Configure experiment →</button><details><summary>Launch adapter and target source</summary><pre>' + esc(JSON.stringify(p.spec, null, 2)) + "</pre><pre>" + esc(p.target) + "</pre></details>" : ""}
 <p>Static hints from filenames and patterns. Confirm routes and call paths in the source.</p>
 <details open><summary>Explore route declarations</summary>${map || "<p>None detected.</p>"}</details><details><summary>All route hints</summary>${table(
   ["File", "Line", "Declaration"],
   p.endpoints.map((x) => [esc(x.file), x.line, esc(x.text)]),
 )}</details>
 ${pathList("Dependency declarations", p.dependencies)}${pathList("Services", p.services)}${pathList("Data models", p.entities)}${pathList("Build, container and contract files", p.configs)}
 ${pathList(
   "Inspection hints · first 200",
   p.findings.map((x) => x.kind + " · " + x.file + ":" + x.line),
 )}${pathList("Test files", p.tests)}${pathList("Source files", p.sources)}
 </article>`;
}
function comparison(s) {
  const [after, before] = s.holdout?.length === 2 ? s.holdout : [null, s.trials[0]?.metrics];
  const bars = [before, after]
    .map((m, i) =>
      m
        ? `<div class="bar"><span>${i ? "Candidate" : "Baseline"} · P95</span><strong>${fmt(m.p95)} ms</strong></div><div class="track"><i class="${i ? "after" : ""}" style="width:${(m.p95 * 100) / Math.max(before?.p95 || 0, after?.p95 || 0, 0.001)}%"></i></div>`
        : "",
    )
    .join("");
  return `<article><div class="bar"><h3>${esc(language(s))}</h3>${tag(s.decision, s.decision.startsWith("Ready") ? "" : "neutral")}</div>
 <p>${after ? "Independent holdout" : "Search baseline"} · ${esc(current.config.profile)} · ${current.config.count} requests per trial</p>${bars}
 ${table(
   ["Measurement", "Original", "Candidate"],
   metricRows.map(([key, label]) => [label, fmt(before?.[key]), fmt(after?.[key])]),
 )}
 ${
   before?.profile
     ? "<details><summary>Latency by request</summary>" +
       table(
         ["Path", "Count", "Base P95", "New P95"],
         Object.entries(before.profile).map(([p, m]) => [
           esc(p),
           m.count,
           fmt(m.p95),
           fmt(after?.profile?.[p]?.p95),
         ]),
       ) +
       "</details>"
     : ""
 }
 <p>Objective gain <strong>${fmt(s.gain)}%</strong> · Annual CPU scenario <strong>${s.saved === undefined ? "—" : "$" + fmt(s.saved)}</strong></p>
 <button data-action="Compatibility">Inspect checks</button> <button data-action="Review">Review changes</button></article>`;
}
function overview() {
  const services = current.services,
    trials = services.flatMap((s) => s.trials);
  if (current.private && !services.length)
    return (
      "<article><small>PRIVATE RUN</small><h3>" +
      esc(current.phase) +
      "</h3><p>" +
      (current.status === "running"
        ? "Keep this window open or return to Portfolio. No source is sent to the package registry."
        : "Choose Private run to retry with the same archive. Your approved profile is saved locally.") +
      "</p></article>"
    );
  return (
    stats([
      card("APIs", services.length, current.config.goal + " objective"),
      card("Search trials", trials.length, "Includes original services"),
      card(
        "Rejected",
        trials.filter((t) => t.decision.startsWith("Rejected")).length,
        "Includes deliberate controls",
      ),
      card("Ready for review", current.reviews, "No automatic merge"),
    ]) +
    '<div class="grid">' +
    services.map(comparison).join("") +
    "</div><article><h3>Reading the results</h3><p>P95 is the time by which 95% of load requests finished. Memory is the larger of two container readings. CPU includes measurement overhead. Branch tokens approximate source complexity. A single replay is directional. Repeat on a representative workload before making a decision.</p><p>CPU scenario = change in CPU ms per request × annual requests × USD per CPU hour ÷ 3,600,000. Each row is an alternative, not a combined saving. Fixed capacity can leave the bill unchanged.</p></article>"
  );
}
function arena(s) {
  return `<article><h3>${esc(language(s))}</h3><p>${s.priorTrials} prior trials for this snapshot · Lower score wins. A candidate must clear the holdout and P95 guardrail.</p>
 ${table(
   ["Trial", "Parent", "Change", "P95 ms", "Score", "Decision"],
   s.trials.map((t, i) => [
     i,
     i ? t.parent : "—",
     esc(t.name) + (t.specialty ? " · " + esc(t.specialty) : ""),
     fmt(t.metrics?.p95),
     fmt(t.score),
     tag(t.decision, t.decision.startsWith("Rejected") ? "warn" : "neutral"),
   ]),
 )}
 ${s.trials.map((t, i) => (t.metrics ? `<details><summary>Trial ${i} · measured calls and response times</summary><p>${esc(JSON.stringify(t.metrics.calls))}</p><pre>${esc(t.metrics.samples.join(" · "))} ms</pre>${t.patch ? "<pre>" + esc(t.patch) + "</pre>" : ""}</details>` : "")).join("")}</article>`;
}
function compatibility(s) {
  let runs = s.trials.map((t, i) => ["Trial " + i, t.metrics]);
  if (s.reservedBaseline) runs.push(["Reserved baseline", s.reservedBaseline]);
  if (s.holdout) runs.push(["Holdout · candidate", s.holdout[0]], ["Holdout · baseline", s.holdout[1]]);
  return (
    "<article><h3>" +
    esc(language(s)) +
    "</h3>" +
    runs
      .filter((x) => x[1])
      .map(
        ([label, m]) =>
          `<details ${!m.passed ? "open" : ""}><summary>${label} · ${m.checks.filter((c) => c.ok).length}/${m.checks.length} checks passed</summary>${table(
            ["Case", "Route", "HTTP", "ms", "Twin calls", "Decision"],
            m.checks.map((c) => [
              esc(c.name),
              esc(c.path),
              c.status || "—",
              fmt(c.ms),
              esc(
                Object.entries(c.trace || {})
                  .map(([k, n]) => k + " × " + n)
                  .join(", ") || "—",
              ),
              c.ok ? tag("Pass") : tag("Fail", "warn"),
            ]),
          )}</details>`,
      )
      .join("") +
    "</article>"
  );
}
function review(s, i) {
  return `<article><h3>${esc(language(s))} · ${esc(s.file)}</h3><p>${esc(s.decision)}. ${current.evidence ? "Read-only recording. Run locally to generate a patch." : "Reproduce against representative traffic. Check changes to dependencies, authorization and writes before adopting."}</p>
 ${s.reproduce ? "<details><summary>Impact and reproduction</summary><p>" + esc(s.origin) + " · " + esc(s.runner) + "</p><p>" + esc(s.impact) + "</p><p>" + esc(s.reproduce) + "</p><p>" + esc(s.rollback) + "</p></details>" : ""}
 ${
   s.patch
     ? `<div class="row"><button data-action="patch" data-i="${i}">Git patch ↓</button><button data-action="source" data-i="${i}">Save source ↓</button><button data-action="draft" data-i="${i}" class="dark" ${current.status !== "complete" ? "disabled" : ""}>Draft PR</button></div>
 <pre>${esc(s.patch)}</pre><details><summary>Original and proposed files</summary><div class="pair"><pre>${esc(s.source)}</pre><pre>${esc(s.winner)}</pre></div></details>
 <p>Roll back an applied patch with git apply -R in a clean checkout. For a merged change, revert its commit and redeploy the previously validated build.</p>`
     : ""
 }</article>`;
}
function draw() {
  $("history").innerHTML =
    '<option value="">Latest local run</option><option value="sample">Recorded demo</option>' +
    historyRows
      .map((r) => `<option value="${r.id}">${esc(r.name)} · ${stamp(r.created)} · ${r.status}</option>`)
      .join("");
  $("history").value = selected;
  $("title").textContent =
    pane === "Discovery"
      ? "Application discovery"
      : pane === "Portfolio"
        ? "Experiment portfolio"
        : current?.name || "Application discovery";
  const globalView = ["Discovery", "Portfolio"].includes(pane);
  $("phase").hidden = globalView;
  $("history").hidden = false;
  $("eyebrow").textContent = current?.evidence
    ? "Recorded example · GitHub Actions"
    : current
      ? stamp(current.created)
      : "SYNTHETIC SERVICES";
  $("phase").textContent = current ? current.status.toUpperCase() + " · " + current.phase : "";
  if (current?.evidence)
    $("phase").innerHTML +=
      ' · <a href="https://github.com/Bellbotics/evolution-lab/actions/runs/' +
      Number(current.evidence.run) +
      '">Recorded Linux job ↗</a> · No local execution';
  $("export").hidden = !current || globalView || current.private === true;
  if (current?.private && !globalView) $("eyebrow").textContent = "PRIVATE RUN · LOCAL ONLY";
  $("stop").hidden = current?.status !== "running";
  if (globalView) $("eyebrow").textContent = "LOCAL WORKSPACE";
  const tabs = ["Overview", "Discovery", "Arena", "Compatibility", "Review", "Portfolio"];
  if (!current && !["Portfolio", "Discovery"].includes(pane)) pane = "Discovery";
  $("tabs").innerHTML = tabs
    .map(
      (x) =>
        `<button class="${x === pane ? "on" : ""}" ${!current && !["Discovery", "Portfolio"].includes(x) ? "disabled" : ""}>${x}</button>`,
    )
    .join("");
  const services = current?.services || [];
  let html = "";
  if (pane === "Overview") html = overview();
  if (pane === "Discovery")
    html =
      '<div class="stack">' +
      [...(snapshot ? [snapshot] : []), ...Object.values(health.projects || {})].map(inventory).join("") +
      "</div>";
  if (pane === "Arena") html = services.map(arena).join("");
  if (pane === "Compatibility") html = services.map(compatibility).join("");
  if (pane === "Review") html = services.map(review).join("");
  if (pane === "Portfolio")
    html =
      stats([
        card("Local runs", historyRows.length),
        card(
          "Search trials",
          historyRows.reduce((n, r) => n + r.trials, 0),
        ),
        card(
          "Rejected",
          historyRows.reduce((n, r) => n + r.blocked, 0),
        ),
        card(
          "Review candidates",
          historyRows.reduce((n, r) => n + r.reviews, 0),
        ),
      ]) +
      "<article><h3>Local experiments · latest 50</h3><p>Each run can include multiple alternative deployments. Repeated runs are listed separately.</p>" +
      table(
        ["Run", "Started", "Objective", "Services", "Status", "Ready"],
        historyRows.map((r) => [
          `<button data-action="visit" data-id="${r.id}">${esc(r.name)}</button>`,
          stamp(r.created),
          esc(r.objective),
          r.apis,
          esc(r.status),
          r.reviews,
        ]),
      ) +
      "</article>";
  $("view").innerHTML = html || "<p>Waiting for the first completed check.</p>";
  if (current?.private)
    $("view")
      .querySelectorAll("[data-action=draft],[data-action=source],[data-action=patch]")
      .forEach((b) => b.remove());
}
function warn(err) {
  $("notice").textContent = err?.message || String(err);
  $("notice").scrollIntoView({ block: "nearest" });
}
async function refresh(id = "", scroll = false) {
  clearTimeout(timer);
  const n = ++seq;
  const data = await api("state", { id: id === "sample" ? "" : id });
  let sample = id === "sample" || (!id && !data.run);
  const report = sample ? await (await fetch("/example.json")).json() : data.run;
  if (n !== seq) return;
  historyRows = data.runs;
  selected = sample ? "sample" : report?.id || "";
  if (!current || current.id !== report?.id || JSON.stringify(current) !== JSON.stringify(report) || scroll) {
    const open = Array.from($("view").querySelectorAll("details")).map((e) => e.open);
    const same = current?.id === report?.id;
    current = report;
    draw();
    if (same)
      $("view")
        .querySelectorAll("details")
        .forEach((e, i) => {
          if (i < open.length) e.open = open[i];
        });
  }
  if (scroll) $("eyebrow").scrollIntoView({ block: "start" });
  if (current?.status === "running") timer = setTimeout(() => refresh(selected).catch(warn), 1700);
}
function visit(id) {
  pane = "Overview";
  refresh(id, true).catch(warn);
}
$("tabs").onclick = (e) => {
  if (e.target.tagName === "BUTTON") {
    pane = e.target.textContent;
    draw();
  }
};
$("history").onchange = () => visit(val("history"));
$("view").onclick = (e) => {
  const btn = e.target.closest("[data-action]");
  if (!btn) return;
  const { action, i, id } = btn.dataset,
    s = current?.services[i];
  if (action === "visit") return visit(id);
  if (action === "plan") return setupPlan();
  if (action === "configure") {
    openConfig();

    const position = [...$("view").querySelectorAll("[data-action=configure]")].indexOf(btn);
    $("projects").value = [...(snapshot?.ready ? ["imported"] : []), "java", "ruby"][position];
    approval();
    return;
  }
  if (action === "patch") return download("change-" + s.language + ".patch", s.patch);
  if (action === "source") return download(s.file.split("/").pop(), s.winner);
  if (action === "draft") {
    publishing = Number(i);
    $("publish").reset();
    $("target").value = s.project === s.language ? "enterprise/" + s.language + "/" + s.file : s.file;
    $("outgoing").textContent = s.winner;
    $("publish").querySelector(".error").textContent = "";
    confirmTarget();
    $("pr").showModal();
    return;
  }
  pane = action;
  draw();
  $("tabs").scrollIntoView();
};
function confirmTarget() {
  $("confirmLabel").textContent =
    "Type " + health.host + "/" + val("owner") + "/" + val("target") + " to confirm";
}
$("owner").oninput = $("target").oninput = confirmTarget;
$("example").onclick = () => visit("sample");
$("start").onclick = openConfig;
$("projects").onchange = approval;
$("refresh").onclick = () =>
  check()
    .then(() => draw())
    .catch(warn);
$("import").onclick = () => $("imports").showModal();
$("kind").onchange = () => {
  $("projectBox").hidden = val("kind") === "saved";
  for (const id of ["zip", "folder", "git", "saved"]) $(id + "box").hidden = val("kind") !== id;
};
$("stop").onclick = () =>
  api("stop", { id: selected })
    .then(() => ($("phase").textContent = "Stopping after current step…"))
    .catch(warn);
$("export").onclick = () => download("evidence-" + current.id + ".json", JSON.stringify(current, null, 2));
for (const x of document.querySelectorAll("[data-close]")) x.onclick = () => x.closest("dialog").close();
async function begin(obj) {
  $("notice").textContent = "";
  const r = await api("start", obj);
  $("config").close();
  visit(r.id);
}
$("quick").onclick = async () => {
  $("quick").disabled = true;
  try {
    await begin({
      name: "Claims · paired comparison",
      goal: "performance",
      count: 36,
      projects: ["java", "ruby"],
    });
  } catch (e) {
    $("setup").open = true;
    warn(e);
  } finally {
    $("quick").disabled = false;
  }
};
function submit(id, fn) {
  const form = $(id);
  form.onsubmit = async (ev) => {
    ev.preventDefault();
    const btn = form.querySelector("button[type=submit]"),
      message = form.querySelector(".error");
    btn.disabled = true;
    message.textContent = "Working…";
    try {
      await fn();
      message.textContent = "";
    } catch (e) {
      message.textContent = e.message;
    } finally {
      btn.disabled = false;
    }
  };
}
submit("publish", async () => {
  const r = await api("draft", {
    id: selected,
    index: publishing,
    repo: val("owner"),
    path: val("target"),
    confirm: val("confirm"),
  });
  $("pr").close();
  $("notice").textContent = "Draft created · " + r.url;
});
submit("options", async () => {
  const k = val("projects"),
    projects = k === "both" ? ["java", "ruby"] : [k === "imported" ? snapshot.id : k];
  const models = Array.from($("models").querySelectorAll(":checked"), (x) => x.value);
  const data = Object.fromEntries(
    [
      "name",
      "goal",
      "profile",
      "count",
      "threshold",
      "volume",
      "rate",
      "rounds",
      "instruction",
      "specialty",
    ].map((k) => [k, val(k)]),
  );
  const records = $("records").files[0];
  if (records) {
    if (records.size > 100000) throw Error("Claims data must be under 100 KB.");
    data.records = JSON.parse(await records.text());
  }
  const file = $("candidate").files[0];
  if (file?.size > 50000) throw Error("50 KB maximum for a replacement file.");
  await begin({
    ...data,
    projects,
    models,
    automatic: $("autoEdit").checked,
    approve: $("approve").checked,
    candidate: file ? await file.text() : "",
  });
});
async function encode(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let s = "";
  for (let i = 0; i < bytes.length; i += 16384) s += String.fromCharCode(...bytes.subarray(i, i + 16384));
  return btoa(s);
}
submit("upload", async () => {
  const k = val("kind");
  let input = {};
  if (k === "saved") {
    if (!val("saved")) throw Error("No local snapshot. Import a project first.");
    input.id = val("saved");
  } else if (k === "git") {
    if (!val("repo")) throw Error("Enter owner/repository.");
    input = { repo: val("repo"), ref: val("ref") };
  } else {
    const files = Array.from($(k).files).filter(
      (f) => !/(^|\/)(\.git|\.lab|node_modules|target|build|\.venv|\.env[^/]*)\//.test(f.webkitRelativePath),
    );
    if (!files.length || files.length > 6000 || files.reduce((s, f) => s + f.size, 0) > 33554432)
      throw Error("Select 1–6,000 files totaling up to 32 MiB.");
    if (k === "zip") input.zip = await encode(files[0]);
    else {
      input.files = [];
      for (const file of files) input.files.push([file.webkitRelativePath, await encode(file)]);
    }
  }
  if (k !== "saved") input.projectRoot = val("projectRoot");
  await importSnapshot(input);
});
$("start5").onclick = () => importSnapshot({ sample: "regions" }).catch(warn);
async function importSnapshot(input) {
  const found = await api("inspect", input);
  if (found.privateMatch) {
    $("toPrivate").click();
    $("privateForm").requestSubmit();
    return;
  }
  snapshot = found;
  $("projectRoot").value = "";
  if (!Array.from($("saved").options).some((o) => o.value === snapshot.id))
    $("saved").add(new Option(snapshot.id, snapshot.id));
  $("projects").querySelector("[value=imported]")?.remove();
  if (snapshot.ready) $("projects").add(new Option("Imported · " + snapshot.spec.file, "imported"));
  $("notice").textContent = "";
  $("imports").close();
  pane = "Discovery";
  draw();
  $("tabs").scrollIntoView();
  if (!snapshot.ready) await setupPlan();
}
(async () => {
  await refresh();
  await check();
  draw();
})().catch(warn);

const pretty = (x) => JSON.stringify(x, null, 2);
function showQA(q) {
  $("qaSummary").innerHTML = q
    ? stats([
        card("JUnit cases", q.total),
        card("Passed", q.passed),
        card("Failed", q.failed),
        card("Skipped", q.skipped),
      ]) +
      (q.failed
        ? '<p class="error">Replay blocked · resolve failed tests first</p>' +
          table(
            ["Failing class", "Failures"],
            Object.entries(q.failures).map(([n, v]) => [esc(n), v]),
          )
        : "<p>No failures reported. Coverage and provenance are unverified.</p>")
    : "";
}
async function setupPlan() {
  $("planner").showModal();
  $("planner").scrollTop = 0;
  $("setupForm").hidden = true;
  $("error5").textContent = "";
  $("analysis").textContent = "Reading manifests…";
  $("reports").value = "";
  $("trust5").checked = false;
  $("out5").hidden = true;
  try {
    const x = await api("plan", { id: snapshot.id });
    const absent = x.dependencies.filter((d) => d.state === "Absent locally");
    $("analysis").innerHTML =
      stats([
        card("Build", x.build),
        card("Modules", x.modules.length),
        card("GET hints", x.routes.length),
        card("Local edits", x.edits.length),
      ]) +
      "<details " +
      (absent.length ? "open" : "") +
      "><summary>Dependency check · " +
      (x.build === "Maven"
        ? absent.length + " absent from local Maven cache"
        : "Verify packages in the offline image") +
      "</summary><p>Host cache hints only. The offline build checks the image. Use an approved preloaded image for missing parents and libraries.</p>" +
      table(
        ["Declared package", "Status"],
        x.dependencies.map((d) => [esc(d.name) + (d.parent ? " · parent" : ""), esc(d.state)]),
      ) +
      "</details>" +
      "<details><summary>Modules and GET routes</summary><pre>" +
      esc([...x.modules, ...x.routes].join("\n")) +
      "</pre></details>" +
      x.notes.map((n) => "<p>" + esc(n) + "</p>").join("");
    showQA(x.qa);
    $("setupForm").hidden = false;
    $("files5").replaceChildren(
      ...x.targets.map((n) => new Option((x.edits.includes(n) ? "Edit available · " : "") + n, n)),
    );
    const s = x.draft["lab.json"];
    $("files5").value = s.file;
    $("database").value = s.database || "none";
    $("spec5").value = pretty(s);
    $("cases5").value = pretty(x.draft["cases.json"]);
    $("schema5").value = pretty(x.draft["openapi.json"]);
  } catch (e) {
    $("analysis").textContent = e.message;
  }
}
function draft5() {
  return {
    "lab.json": JSON.parse(val("spec5")),
    "cases.json": JSON.parse(val("cases5")),
    "openapi.json": JSON.parse(val("schema5")),
  };
}
function operation5(id, fn, event = "onclick") {
  $(id)[event] = async () => {
    const key = snapshot.id;
    $(id).disabled = true;
    $("error5").textContent = "";
    try {
      await fn(key);
    } catch (e) {
      $("error5").textContent = e.message;
      $("error5").scrollIntoView({ block: "nearest" });
    } finally {
      $(id).disabled = false;
    }
  };
}
$("spec5").oninput = () => {
  $("trust5").checked = false;
  $("out5").hidden = true;
};
for (const [id, key] of [
  ["files5", "file"],
  ["database", "database"],
])
  operation5(
    id,
    () => {
      const s = JSON.parse(val("spec5"));
      s[key] = val(id);
      $("spec5").value = pretty(s);
      $("spec5").oninput();
    },
    "onchange",
  );
operation5(
  "reports",
  async (id) => {
    const files = Array.from($("reports").files);
    if (files.reduce((a, f) => a + f.size, 0) > 16000000) throw Error("Limit JUnit reports to 16 MB.");
    const reports = await Promise.all(files.map((f) => f.text()));
    showQA(await api("junit", { id, reports }));
  },
  "onchange",
);
for (const [button, action] of [
  ["test5", "check"],
  ["preview5", "preview"],
])
  operation5(button, async (id) => {
    const out = $("out5");
    out.hidden = false;
    out.textContent = "Checking…";
    try {
      if (action === "check" && !$("trust5").checked)
        throw Error("Review and approve the test command first.");
      const r = await api(action, {
        id,
        draft: { "lab.json": JSON.parse(val("spec5")) },
        approve: $("trust5").checked,
      });
      out.textContent =
        action === "check"
          ? "Test command exited successfully in " + r.seconds + " seconds. Verify test coverage separately."
          : r.patch || "No matching rewrite. Choose another file, a local model or an uploaded proposal.";
    } catch (e) {
      out.textContent = e.message;
    }
  });
operation5("download5", () => download("experiment-plan.json", pretty(draft5())));
operation5("save5", async (id) => {
  const s = await api("prepare", { id, draft: draft5() });
  snapshot = s;
  $("projects").querySelector("[value=imported]")?.remove();
  $("projects").add(new Option("Imported · " + s.spec.file, "imported"));
  $("saved").add(new Option(s.id, s.id));
  $("planner").close();
  pane = "Discovery";
  draw();
  openConfig();
});

let approvedProfile = null;
function clearPrivate() {
  approvedProfile = null;
  $("trustPrivate").checked = false;
  $("privateSummary").hidden = true;
  $("privateSubmit").textContent = "Review private run →";
  $("privateForm").querySelector(".error").textContent = "";
  for (const name of ["privateSpec", "privatePatch", "privateAssets", "privateInfo"])
    $(name).textContent = "";
}
$("privateButton").onclick = () => {
  clearPrivate();
  $("privateDialog").showModal();
};
$("toPrivate").onclick = () => {
  if (val("kind") === "zip" && $("zip").files.length) $("privateZip").files = $("zip").files;
  $("imports").close();
  $("privateButton").click();
};
$("privateZip").onchange = $("privateProfile").onchange = clearPrivate;
$("privateDialog").onclose = () => {
  $("privateForm").reset();
  clearPrivate();
};
submit("privateForm", async () => {
  const file = $("privateZip").files[0],
    profile = $("privateProfile").files[0];
  if (!file || !file.size || file.size > 33554432) throw Error("Select a nonempty ZIP up to 32 MiB.");
  if (profile && (!profile.size || profile.size > 1000000)) throw Error("Select a JSON profile under 1 MB.");
  const request = { zip: await encode(file), profile: profile ? await profile.text() : "" };
  if (!approvedProfile) {
    const r = await api("private-review", request);
    if (file !== $("privateZip").files[0] || profile !== $("privateProfile").files[0]) return;
    $("privateInfo").innerHTML =
      "<h3>" +
      esc(r.target.split("/").pop()) +
      "</h3><p>" +
      r.files +
      " prepared files · " +
      r.cases +
      " HTTP checks · Java 21</p>";
    $("privateSpec").textContent = pretty(r.spec);
    $("privatePatch").textContent = r.patch;
    $("privateAssets").textContent = Object.entries(r.overlay)
      .map(([path, body]) => path + "\n" + body)
      .join("\n\n");
    $("privateSummary").hidden = false;
    approvedProfile = r.fingerprint;
    $("privateSubmit").textContent = "Run comparison →";
    $("privateSubmit").scrollIntoView({ block: "nearest" });
    return;
  }
  if (!$("trustPrivate").checked) throw Error("Review the files and approve the run first.");
  const r = await api("private-start", { ...request, approve: true, fingerprint: approvedProfile });
  $("privateDialog").close();
  visit(r.id);
});
