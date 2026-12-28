"use strict";
const $ = (id) => document.getElementById(id),
  esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";"),
  pretty = (o) => esc(JSON.stringify(o, null, 2));
let id = location.hash.slice(1),
  input,
  preview,
  run,
  last = "",
  timer;
async function api(action, data = {}) {
  const res = await fetch("/api6/" + action, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Lab": document.querySelector("[name=token]").content },
    body: JSON.stringify(data),
  });
  const r = await res.json();
  if (!res.ok) throw Error(r.error || "Request failed");
  return r;
}
function click(name, fn) {
  $(name).onclick = async () => {
    const el = $(name);
    el.disabled = true;
    $("error").textContent = "";
    try {
      await fn();
    } catch (e) {
      $("error").textContent = e.message;
    } finally {
      el.disabled = false;
    }
  };
}
function table(headers, rows) {
  return (
    '<div class="table"><table><thead><tr>' +
    headers.map((x) => "<th>" + esc(x) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows.map((r) => "<tr>" + r.map((x) => "<td>" + esc(x) + "</td>").join("") + "</tr>").join("") +
    "</tbody></table></div>"
  );
}
function inspect(v) {
  twin(v);
  $("inspection").hidden = false;
  $("inspection").innerHTML =
    "<h2>" +
    v.rank.length +
    " source files · " +
    v.rules.length +
    " rule targets</h2><p>" +
    v.files +
    " prepared files · " +
    Number(v.cases.search) +
    " initial and " +
    Number(v.cases.holdout) +
    " reserved checks. Ranking uses static patterns. Actual gains require replay.</p><details><summary>Source inventory and suspected bottlenecks</summary>" +
    table(
      ["File", "Line", "Signals", "Rule"],
      v.rank.map((r) => [
        r.path,
        r.line,
        r.signals.join(", ") || "No signal",
        v.rules.includes(r.path) ? "Yes" : "—",
      ]),
    ) +
    "</details><details><summary>Review test and startup commands</summary><pre>" +
    pretty(v.spec) +
    "</pre></details>" +
    (v.baselineDiff ? "<details open><summary>Starting change · excluded from new gains and patch export</summary><pre>" + esc(v.baselineDiff) + "</pre></details>" : "") +
    (v.assets
      ? "<details><summary>Review profile files</summary><pre>" +
        esc(
          Object.entries(v.assets)
            .map(([k, v]) => k + "\n" + v)
            .join("\n\n"),
        ) +
        "</pre></details>"
      : "");
}
function clear() {
  $("map").hidden = true;
  preview = null;
  $("approve").checked = false;
  $("settings").hidden = $("inspection").hidden = true;
}
$("zip").onchange = $("profile").onchange = clear;
async function scan(demo) {
  clear();
  const z = $("zip").files[0],
    p = $("profile").files[0];
  if (!demo && (!z || !z.size || z.size > 33554432 || p?.size > 1000000))
    throw Error("Choose a ZIP up to 32 MiB and an optional JSON profile up to 1 MB.");
  input = demo
    ? { demo: true }
    : {
        zip: await new Promise((ok, bad) => {
          let r = new FileReader();
          r.onload = () => ok(r.result.split(",")[1]);
          r.onerror = bad;
          r.readAsDataURL(z);
        }),
        profile: p ? await p.text() : "",
      };
  const data = input,
    v = await api("preview", data);
  if (input !== data || (!demo && (z !== $("zip").files[0] || p !== $("profile").files[0]))) return;
  preview = v;
  inspect(v);
  $("phase").textContent = demo ? "Synthetic store · ready to review" : "Private import · ready to review";
  $("settings").hidden = false;
  $("inspection").scrollIntoView();
}
click("scan", () => scan(false));
click("demo", () => scan(true));
click("night", () => {
  $("minutes").value = 480;
  $("attempts").value = 100;
});
async function models() {
  const on = $("mode").value !== "rules";
  $("ai").hidden = $("consentBox").hidden = !on;
  $("consent").checked = false;
  if (on) {
    let m = (await api("models")).models;
    $("model").replaceChildren(...m.map((x) => new Option(x, x)));
    if (!m.length) $("model").add(new Option("No local model found", ""));
  }
}
$("mode").onchange = models;
click("refresh", models);
$("focused").onchange = async () => {
  if (!$("focused").checked) return;
  $("mode").value = "model";
  $("goal").value = "performance";
  $("traffic").value = "balanced";
  $("requests").value = Math.max(280, Number($("requests").value));
  $("research").checked = $("validate").checked = true;
  await models();
};
const fields = ["goal", "load", "minimum", "requests", "minutes", "attempts", "mode"];
click("start", async () => {
  if (!$("approve").checked) throw Error("Review the project and approve local execution first.");
  const c = Object.fromEntries(
    fields.map((k) => [k, $(k).type === "number" ? Number($(k).value) : $(k).value]),
  );
  if (c.mode !== "rules" && (!$("model").value || !$("consent").checked))
    throw Error("Choose an installed model and approve local AI access.");
  const data = {
    ...c,
    research: $("research").checked,
    traffic: $("traffic").value,
    validate: $("validate").checked,
    focused: $("focused").checked,
    approve: true,
    consent: $("consent").checked,
    model: $("model").value,
  };
  const r = await api(
    id ? "continue" : "start",
    id ? { id, ...data } : { ...input, token: preview.token, ...data },
  );
  location.replace("/evolve#" + r.id);
  location.reload();
});
for (const action of ["pause", "stop"])
  click(action, async () => {
    await api(action, { id });
    $("hint").textContent = action + " requested · finishing current operation";
  });
const metrics = (m) => [m.p95, m.rps, m.cpu, m.memory, m.downstream, m.passed ? "Passed" : "Failed"];
const headers = ["Version", "p95 ms", "Req/s", "CPU ms/req", "MiB", "Calls/req", "Checks"];
function draw(r) {
  const wins = r.trials.filter((t) => t.status === "Retained"),
    busy = r.status === "running";
  $("controls").hidden = !busy;
  $("settings").hidden = busy;
  $("status").textContent = r.status.toUpperCase();
  $("phase").textContent = r.phase;
  $("hint").textContent =
    r.config.goal +
    " · " +
    r.config.mode +
    " · " +
    r.config.requests +
    " requests per replay · " +
    (busy
      ? "Scheduling until " + new Date(r.deadline * 1000).toLocaleTimeString()
      : "Checkpoint stored on this computer");
  $("stats").innerHTML = [
    ["Eligible files", r.rank.length],
    ["Proposals", r.trials.length],
    ["Rejected", r.trials.length - wins.length],
    ["Retained", wins.length],
  ]
    .map(([k, v]) => "<div>" + k + "<strong>" + v + "</strong></div>")
    .join("");
  const series = r.baseline ? [r.baseline.holdout, ...wins.map((w) => w.validation)] : [];
  const max = Math.max(0.001, ...series.map((x) => x.p95));
  $("plot").innerHTML = series
    .map(
      (m, i) =>
        '<div class="bar"><span>' +
        (i ? "Gen " + i : "Original") +
        '</span><i style="width:' +
        (100 * m.p95) / max +
        '%"></i><span>' +
        Number(m.p95) +
        " ms p95</span></div>",
    )
    .join("");
  profilePanel(r);
  const key = [r.status, r.trials.length, !!r.baseline, ...wins.map((w) => w.approval)].join();
  if (key === last) return;
  last = key;
  $("results").hidden = false;
  $("results").innerHTML =
    scorecard(r, wins) +
    "<h2>Reserved workload</h2>" +
    (series.length
      ? table(
          headers,
          series.map((m, i) => [i ? "Gen " + i : "Original", ...metrics(m)]),
        )
      : "Verifying baseline…") +
    "<p>Gain uses the smaller improvement against two reserved measurements of the parent. Repeated use of reserved cases can overfit. Recheck finalists on new data.</p><h2>Proposal history</h2><p>Review retained generations in order. Approvals record local decisions only. A rejected ancestor blocks dependent patches. No repository writes.</p>" +
    r.trials
      .slice()
      .sort((a, b) => (a.generation || Infinity) - (b.generation || Infinity) || b.number - a.number)
      .map((t) => {
        let m = [
          ["Parent", t.before],
          ["Candidate", t.search],
          ["Earlier parent", t.prior],
          ["Reserved parent", t.control],
          ["Reserved candidate", t.validation],
        ].filter((x) => x[1]);
        return (
          "<details><summary>#" +
          t.number +
          " · " +
          esc(t.status) +
          " · " +
          (t.topic ? esc(t.topic) + " · " : "") +
          esc(t.source) +
          " · " +
          esc(t.path) +
          (t.gain != null ? " · " + Number(t.gain) + "% gain" : "") +
          " " +
          esc(t.approval) +
          "</summary><p>From generation " +
          t.parent +
          " · " +
          esc(t.reason) +
          " " +
          esc(t.note) +
          (t.standalone ? "<h3>Alone against starting version</h3><pre>" + pretty(t.standalone) + "</pre>" : "") +
          (t.compilerRepairs ? "<h3>Compiler repairs</h3><pre>" + pretty(t.compilerRepairs) + "</pre>" : "") +
          (t.statistics ? "<h3>Paired validation · " + t.statistics.wins + "/8 above threshold · median " + t.statistics.median + "% · one-sided p = " + t.statistics.p.toFixed(4) + "</h3><pre>" + pretty({ protectedP95Ratios: t.statistics.protectedRatios, blocks: t.statistics.blocks }) + "</pre>" : "") +
          (t.paths ? "<p>Changed files · " + esc(t.paths.join(", ")) + "</p>" : "") +
          (t.review ? "<p>Review · " + esc(t.review.join(" · ")) + "</p>" : "") +
          (t.evidence
            ? "<pre>" + pretty({ role: t.role, evidence: t.evidence, context: t.context }) + "</pre>"
            : "") +
          "</p>" +
          table(
            headers,
            m.map(([k, v]) => [k, ...metrics(v)]),
          ) +
          "<details><summary>Compatibility checks</summary><pre>" +
          pretty(m.map(([k, v]) => [k, v.checks])) +
          "</pre></details><pre>" +
          esc(t.patch) +
          "</pre>" +
          (!busy && t.generation
            ? '<button data-i="' +
              (t.number - 1) +
              '">Approve</button> <button class="light" data-i="' +
              (t.number - 1) +
              '">Reject</button>'
            : "") +
          "</details>"
        );
      })
      .join("") +
    '<button id="export" class="light">Save approved patches locally</button>';
  $("export").disabled = busy || !wins.length || wins[0].approval !== "Approve";
  click("export", async () => {
    const { patch } = await api("patch", { id });
    const a = document.createElement("a");
    a.download = "private-" + id + ".patch";
    a.href = URL.createObjectURL(new Blob([patch], { type: "text/plain" }));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });
  document.querySelectorAll("[data-i]").forEach(
    (btn) =>
      (btn.onclick = async () => {
        try {
          draw(await api("review", { id, index: +btn.dataset.i, decision: btn.textContent }));
        } catch (e) {
          $("error").textContent = e.message;
        }
      }),
  );
}
async function state() {
  const s = await api("state", { id });
  $("history").replaceChildren(new Option("New session", ""), ...s.ids.map((k) => new Option(k, k)));
  $("history").value = id;
  if (!id) return;
  if (!run) {
    $("setup").hidden = true;
    inspect(s.run);
    $("research").checked = !!s.run.config.research;
    $("research").disabled = true;
    $("traffic").value = s.run.config.traffic || "original";
    $("traffic").disabled = true;
    $("validate").checked = !!s.run.config.validate;
    $("validate").disabled = true;
    $("focused").checked = !!s.run.config.focused;
    $("focused").disabled = true;
    $("step").textContent = "Continue from checkpoint";
    $("start").textContent = "Continue evolution →";
    for (let k of fields) {
      $(k).value = s.run.config[k];
      $(k).disabled = ["goal", "load", "requests", "minimum"].includes(k);
    }
    if (s.run.config.mode !== "rules") {
      await models();
      $("model").value = s.run.config.model;
    }
    $("results").before($("controls"), $("instrument"));
    $("results").after($("map"), $("inspection"), $("settings"));
  }
  run = s.run;
  draw(run);
  if (run.status === "running") timer = setTimeout(() => state().catch(show), 1600);
}
function show(e) {
  $("error").textContent = e.message + " · Reload to retry.";
}
$("history").onchange = () => {
  location.href = "/evolve#" + $("history").value;
  location.reload();
};
state().catch(show);
function twin(v) {
  const graph = v.graph;
  if (!graph) return;
  const nodes = graph.nodes,
    box = $("map");
  const paths = Object.keys(nodes);
  const entry = v.rank.find((row) => nodes[row.path]?.roles.includes("Controller"))?.path || paths[0];
  box.hidden = false;
  box.innerHTML =
    '<div class="row"><h2>Architecture twin</h2><small>INFERRED FROM SOURCE</small></div><p>' +
    paths.length +
    " files · " +
    graph.links +
    " references · " +
    graph.contract.length +
    " declared paths · " +
    graph.exercised.length +
    ' example URLs</p><label>Inspect a component<select id="node"></select></label><div id="neighbors"></div><details><summary>Declared API and example coverage</summary>' +
    table(
      ["OpenAPI path", "Matched example URLs"],
      graph.contract.map((path) => [
        path,
        graph.exercised.filter((x) => {
          const a = x.split("/"),
            b = path.split("/");
          return a.length === b.length && b.every((s, i) => s === a[i] || s.startsWith("{"));
        }).length,
      ]),
    ) +
    "<p>Route hints and test references are textual matches. Request results appear in the trial checks.</p></details>";
  $("node").replaceChildren(...paths.map((p) => new Option(p, p)));
  function showNode(p) {
    const node = nodes[p];
    $("node").value = p;
    const side = (title, keys) =>
      '<div class="rail"><b>' +
      title +
      "</b>" +
      (keys
        .map((k) => '<button class="link" data-path="' + esc(k) + '">' + esc(nodes[k].name) + "</button>")
        .join("") || "<p>None inferred</p>") +
      "</div>";
    $("neighbors").innerHTML =
      '<div class="network">' +
      side(
        "Referenced by",
        paths.filter((k) => nodes[k].refs.includes(p)),
      ) +
      '<div class="core"><small>' +
      esc(node.roles.join(" · ")) +
      "</small><h3>" +
      esc(node.name) +
      "</h3>" +
      node.queries +
      " query hints · " +
      node.tests +
      " test references<p>" +
      esc(node.routes.join(" · ")) +
      "</p></div>" +
      side("References", node.refs) +
      "</div>";
    box.querySelectorAll("[data-path]").forEach((el) => (el.onclick = () => showNode(el.dataset.path)));
  }
  $("node").onchange = () => showNode($("node").value);
  showNode(entry);
}
function profilePanel(r) {
  const list = r.profiles || [],
    area = $("instrument");
  if (!r.config.research || !list.length || area.dataset.n === String(list.length)) return;
  area.dataset.n = list.length;
  area.hidden = false;
  area.innerHTML =
    '<div class="row"><h2>Runtime evidence</h2><select aria-label="Diagnostic generation" id="gen"></select></div><div id="evidence"></div>';
  $("gen").replaceChildren(
    ...list.map((m, i) => new Option("Generation " + m.generation + " · pass " + (i + 1), i)),
  );
  function render(i) {
    const m = list[i],
      f = m.trace,
      top = m.rank.slice(0, 10);
    $("evidence").innerHTML =
      '<div class="tiles">' +
      [
        ["CPU samples", f.samples],
        ["GC time (ms)", f.gcMs],
        ["JDBC executions", f.jdbc],
        ["JDBC time (ms)", f.jdbcMs],
      ]
        .map(([k, v]) => "<div>" + k + "<strong>" + esc(v ?? "—") + "</strong></div>")
        .join("") +
      "</div><p>Separate diagnostic pass · " +
      m.requests +
      " requests · " +
      m.checks +
      " checks · " +
      m.cpu +
      " CPU ms/request · " +
      m.memory +
      " MiB sampled · " +
      m.calls +
      " mock calls/request</p><small>Missing data is marked with a dash. Sample counts include callers. They are not percentages. Timing here is excluded from acceptance decisions.</small><h3>Investigation order</h3>" +
      table(
        ["Component", "Line", "CPU frames", "Allocation frames", "Signals"],
        top.map((x) => [x.path.split("/").pop(), x.line, x.cpu, x.allocation, x.signals.join(" · ")]),
      ) +
      (m.pages?.length ? "<h3>Verified pages</h3>" +
        table(["Case", "Matches", "Page", "Rows", "Body bytes"],
          m.pages.map(x => [x.name, x.page.total, x.page.page, x.page.rows, x.bytes])) : "") +
      (f.plans?.length ? "<h3>Representative H2 plans</h3>" +
        table(["Probe", "Table", "Access", "Scan count", "Filters", "Review"],
          f.plans.map(x => [x.probe, x.table, x.access, x.scans, x.predicates.join(", "), x.review])) +
        "<p>Fixture queries only. Confirm any index with paired HTTP measurements.</p>" : "") +
      "<details><summary>Request measurements, SQL activity and sampled call paths</summary>" +
      table(
        ["Request", "Count", "Mean ms", "p95 ms"],
        Object.entries(m.routes).map(([p, k]) => [p, k.count, k.mean, k.p95]),
      ) +
      "<pre>" +
      pretty({ sql: f.sql, stacks: f.traces }) +
      "</pre></details>";
  }
  $("gen").value = list.length - 1;
  $("gen").onchange = () => render(+$("gen").value);
  render(list.length - 1);
  twin(r);
}
function scorecard(r, wins) {
  const ai = r.trials.filter((t) => t.source !== "Rule"),
    accepted = ai.filter((t) => t.status === "Retained");
  const paths = new Set(accepted.flatMap((t) => t.paths || [t.path]));
  if (r.config.focused) {
    const verified = new Set(accepted.filter(t => t.statistics?.passed && t.standalone?.passed).map(t => t.topic));
    return "<h2>Independent discovery</h2><p>" + verified.size +
      "/3 topics passed paired validation alone and cumulatively. Review causality and replicate on unseen data.</p><p>" +
      esc([...verified].join(" · ")) + "</p>";
  }
  const qualified =
    r.config.mode === "model" &&
    r.trials.every((t) => t.source !== "Rule") &&
    new Set(ai.filter((t) => t.patch).map((t) => t.fingerprint)).size >= 20 &&
    accepted.length >= 3 &&
    paths.size >= 3;
  return (
    "<h2>AI experiment record</h2><p>" +
    ai.length +
    " model attempts · " +
    new Set(ai.filter((t) => t.patch).map((t) => t.fingerprint)).size +
    " distinct model patches · " +
    accepted.length +
    " retained AI generations across " +
    paths.size +
    " files · " +
    (wins.length - accepted.length) +
    " retained rules</p><p><b>" +
    (qualified
      ? "AI-only numerical target reached · verify independence manually"
      : "Independent three-change demonstration pending") +
    "</b></p><small>Target: AI only, 20 distinct patches and three retained generations spanning at least three files. Failed responses do not count as patches.</small>"
  );
}

// Campaign reports stay in the browser. They never alter the active V8 session.
$("campaign").onchange = async function () {
  const output = $("campaignReport");
  output.replaceChildren();
  try {
    const file = this.files[0];
    if (!file) return;
    if (file.size > 1000000) throw Error();
    const data = JSON.parse(await file.text());
    if (![9, 10, 11].includes(data.version) || !Array.isArray(data.trials) ||
        !Number.isInteger(data.budget) || data.budget < 1 || data.budget > 8 ||
        data.trials.length > data.budget) throw Error();
    const rows = data.trials.map((trial) => {
      if (typeof trial.passed !== "boolean" || typeof trial.target !== "string") throw Error();
      const gain = Number.isFinite(trial.median) ? trial.median.toFixed(2) + "%" : "—";
      const p = Number.isFinite(trial.adjusted) ? trial.adjusted.toFixed(4) : "—";
      return "<tr><td>" + esc(trial.site || trial.target) + "</td><td>" + esc(trial.role) +
        "</td><td>" + gain + "</td><td>" + p + "</td><td>" +
        (trial.passed ? "Confirmed" : esc(trial.rejection || (trial.eligible && !Number.isFinite(trial.adjusted) ? "Unscored" : "Not confirmed"))) + "</td></tr>";
    });
    const wins = data.trials.filter((t) => t.passed).length;
    let profile = "";
    if (data.version >= 10) {
      const {stages, samples, gcMs} = data.attribution;
      const labels = {orm:"ORM", jdbc:"JDBC", serialization:"Serialization", mapping:"Mapping",
        application:"Application", runtime:"Runtime"};
      profile = "<h2>Where the samples landed</h2><p>CPU and allocation samples have separate totals. " +
        "Neither is elapsed request time.</p>";
      for (const kind of ["cpu", "allocation"]) {
        const entries = Object.entries(labels).sort(([a], [b]) =>
          (stages[kind][b] || 0) - (stages[kind][a] || 0));
        profile += '<div class="samples"><b>' + (kind === "cpu" ? "CPU" : "Allocation") +
          " · " + esc(samples[kind]) + "</b>" + entries.map(([key, name]) => {
            const pct = 100 * (stages[kind][key] || 0) / Math.max(1, samples[kind]);
            if (!Number.isFinite(pct) || pct < 0 || pct > 100) throw Error();
            return "<label>" + name + '<meter min="0" max="100" value="' + pct + '"></meter>' +
              pct.toFixed(1) + "%</label>";
          }).join("") + "</div>";
      }
      profile += "<p>GC events totaled " + esc(gcMs) + " ms during diagnostics.</p>";
    }
    if (data.version === 11) {
      const control = data.control;
      let gate = "Awaiting control";
      if (control && Number.isFinite(control.median) && Number.isFinite(control.mad)) {
        gate = (control.stable === true ? "Stable" : "Scoring blocked") +
          " · median change " + control.median.toFixed(2) + "% · median absolute deviation " +
          control.mad.toFixed(2) + " percentage points";
      }
      profile += "<h2>Unchanged baseline control</h2><p>" + gate + "</p><p>" +
        data.trials.filter(t => t.eligible === true).length + " eligible for timing · " +
        data.trials.filter(t => Number.isFinite(t.adjusted)).length + " scored</p>";
    }
    output.innerHTML = profile + "<p>" + esc(data.model) + " · " + rows.length + " of " + data.budget +
      " trials complete · " + wins + " confirmed against baseline</p>" +
      '<div class="table"><table><thead><tr><th>Target</th><th>Role</th><th>Median p95 gain</th>' +
      "<th>Adjusted p</th><th>Outcome</th></tr></thead><tbody>" + rows.join("") +
      "</tbody></table></div>";
  } catch {
    output.textContent = "Select a valid V9, V10 or V11 campaign report under 1 MB.";
  }
};
