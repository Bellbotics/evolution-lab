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
const fields = ["goal", "load", "minimum", "requests", "minutes", "attempts", "mode"];
click("start", async () => {
  if (!$("approve").checked) throw Error("Review the project and approve local execution first.");
  const c = Object.fromEntries(
    fields.map((k) => [k, $(k).type === "number" ? Number($(k).value) : $(k).value]),
  );
  if (c.mode !== "rules" && (!$("model").value || !$("consent").checked))
    throw Error("Choose an installed model and approve local AI access.");
  const data = { ...c, approve: true, consent: $("consent").checked, model: $("model").value };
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
  const key = [r.status, r.trials.length, !!r.baseline, ...wins.map((w) => w.approval)].join();
  if (key === last) return;
  last = key;
  $("results").hidden = false;
  $("results").innerHTML =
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
    $("results").before($("controls"));
    $("results").after($("inspection"), $("settings"));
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
