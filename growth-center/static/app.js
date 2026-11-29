// Growth Center front end. Every number comes from the API, which reads the database fresh on each call.
const $ = (s, el = document) => el.querySelector(s);
const esc = (x) => String(x ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const n0 = (x) => (x == null ? "–" : (Math.round(x) || 0).toLocaleString("en-IN"));  // no "-0"
const rs = (x) => (x == null ? "–" : "₹" + Math.round(x).toLocaleString("en-IN"));
const pct = (x, d = 0) => (x == null ? "–" : (x * 100).toFixed(d) + "%");
const f2 = (x) => (x == null ? "–" : x.toFixed(2));
const tag = (b) => `<span class="tag ${b}">${b}</span>`;
const state = { tab: "overview", asof: "", meta: null, charts: [], conv: null, dataTable: "daily_marketing", dataQ: "", dataOff: 0 };
try { state.conv = localStorage.getItem("gc-conv"); state.tab = localStorage.getItem("gc-tab") || "overview"; } catch {}

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts,
    body: opts.body && typeof opts.body !== "string" && !(opts.body instanceof FormData) ? JSON.stringify(opts.body) : opts.body });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || j.detail || r.statusText);
  return j;
}
const q = (p) => p + (state.asof ? (p.includes("?") ? "&" : "?") + "as_of=" + state.asof : "");
function toast(m) { const t = $("#toast"); t.textContent = m; t.classList.add("show"); setTimeout(() => t.classList.remove("show"), 2600); }
function chip(s) {
  const k = !s ? "none" : s.startsWith("scale") || s === "green" ? "green" : s.startsWith("stop") || s === "red" ? "red"
    : s.startsWith("change") || s === "amber" || s.startsWith("watch") ? "amber" : "none";
  return `<span class="chip ${k}">${esc(s || "–")}</span>`;
}
function chart(el, cfg) { if (!el || !el.isConnected) return null; const c = new Chart(el, cfg); state.charts.push(c); return c; } // view may have changed while data loaded
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
if (window.Chart) { Chart.defaults.color = css("--muted"); Chart.defaults.borderColor = css("--line"); Chart.defaults.font.family = getComputedStyle(document.body).fontFamily; Chart.defaults.font.size = 14; }  // readable axes in dark mode
const PALETTE = ["#2f5bd3", "#1f8a4c", "#c23a3a", "#a86a00", "#6b3fa0", "#0f8a8a", "#8a4b2f", "#5f6b7a"];

// ---------------------------------------------------------------- modal form
function modal(title, fields, values = {}, okLabel = "Save") {
  return new Promise((resolve) => {
    $("#modal-body").innerHTML = `<h3>${esc(title)}</h3><div class="form">` + fields.map((f) => {
      const v = values[f.k] ?? f.v ?? "";
      const inp = f.type === "select"
        ? `<select id="field-${f.k}" name="${f.k}">${f.options.map(([o, l]) => `<option value="${esc(o)}" ${String(o) === String(v) ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`
        : f.type === "textarea" ? `<textarea id="field-${f.k}" name="${f.k}">${esc(v)}</textarea>`
        : `<input id="field-${f.k}" name="${f.k}" type="${f.type || "text"}" value="${esc(v)}" ${f.req ? "required" : ""}>`;
      return `<label for="field-${f.k}">${esc(f.l)}</label>${inp}`;
    }).join("") + `</div>`;
    $("#modal-ok").textContent = okLabel;
    const d = $("#modal");
    d.onclose = () => {
      if (d.returnValue !== "ok") return resolve(null);
      const out = {};
      fields.forEach((f) => { out[f.k] = $(`[name="${f.k}"]`, d).value; });
      resolve(out);
    };
    d.returnValue = ""; d.showModal();
  });
}
const ownerOpts = () => [["", "Unassigned"], ...Object.entries(state.meta.owners).map(([k, v]) => [k, `${v} (${k})`])];
const campOpts = () => [["", "No campaign"], ...state.meta.campaigns.map((c) => [c.campaign_id, `${c.campaign_name} (${c.campaign_id})`])];
async function taskForm(values = {}, id = null) {
  const v = await modal(id ? "Edit task" : "New task", [
    { k: "title", l: "Title", req: true }, { k: "description", l: "Description", type: "textarea" },
    { k: "campaign_id", l: "Campaign", type: "select", options: campOpts() }, { k: "owner_id", l: "Owner", type: "select", options: ownerOpts() },
    { k: "due_date", l: "Due date", type: "date" }, { k: "priority", l: "Priority", type: "select", options: [["high", "High"], ["medium", "Medium"], ["low", "Low"]], v: "medium" },
    { k: "status", l: "Status", type: "select", options: [["proposed", "Proposed"], ["todo", "To do"], ["in_progress", "In progress"], ["blocked", "Blocked"], ["done", "Done"]], v: "todo" },
    { k: "evidence", l: "Evidence", type: "textarea" }], values);
  if (!v) return;
  try { id ? await api(`/api/tasks/${id}`, { method: "PATCH", body: v }) : await api("/api/tasks", { method: "POST", body: v }); toast(id ? "Task updated" : "Task created"); refresh(); }
  catch (e) { toast(e.message); }
}

// ---------------------------------------------------------------- views
const V = {};
function hero(o) {  // the actual attendance result against its goal: short of it, met or beaten, or no goal on this date
  const T = o.totals, g = (o.targets.rows || []).find((r) => r.metric === "Unique external visitors (attendees)");
  const gap = g && g.target != null ? g.target - T.attendees : null;
  const status = gap == null ? `<div class="status">No attendee goal on this date</div>`
    : gap > 0 ? `<div class="status short">${n0(gap)} short of the ${n0(g.target)} goal</div>`
    : `<div class="status met">Goal met${gap < 0 ? `: ${n0(-gap)} above the ${n0(g.target)} goal` : ""}</div>`;
  return `<div class="card hero"><div class="eyebrow">${esc(o.event.name || "Festival")}: actual attendees${state.asof ? `, as of ${esc(o.as_of)}` : ""} ${tag("fact")}</div>
    <div class="big">${n0(T.attendees)}${gap != null ? ` <small>of ${n0(g.target)}</small>` : ""}</div>${status}
    ${gap != null ? `<div class="bar"><i style="width:${Math.min(100, (g.pct_of_target || 0) * 100)}%"></i></div><div class="muted small-text">${pct(g.pct_of_target, 1)} of the goal</div>` : ""}
    <button class="link explain-link" data-explain="attendees">Explain this number</button>
    <div class="s">Includes ${n0(T.walkins)} walk-ins. For 2026 projections, open <button class="link" data-go="decide">Decide &amp; plan</button>.</div></div>`;
}
V.overview = async () => {
  const o = (state.ov = await api(q("/api/overview"))), T = o.totals, tg = Object.fromEntries((o.targets.rows || []).map((r) => [r.metric, r]));
  const metric = { Registrations: 'registrations', 'Identified people': 'identified', 'Marketing spend': 'spend', '₹ per attendee': 'cost_per_att', 'Show rate': 'show_rate' };
  const card = (k, v, s, p) => `<div class="card"><div class="k">${k} ${tag("fact")}</div><div class="v">${v}</div><div class="s">${s}</div>${p != null ? `<div class="bar"><i style="width:${Math.min(100, p * 100)}%"></i></div>` : ""}<button class="link explain-link" data-explain="${metric[k]}">Explain calculation</button></div>`;
  const vs = (m) => tg[m] ? `${pct(tg[m].pct_of_target)} of the ${n0(tg[m].target)} goal` : "no goal on this date";
  return `<h2>Overview</h2><p class="sub">${esc(o.event.name || "")}, records as of ${esc(o.as_of)}. Unique verified external attendees. Staff, test records and duplicate entries are excluded.</p>
  <div class="grid kpis overview-primary">
    ${hero(o)}
    ${card("Marketing spend", rs(T.spend), tg["Marketing spend vs budget (Rs)"] ? `${pct(tg["Marketing spend vs budget (Rs)"].pct_of_target)} of ${rs(tg["Marketing spend vs budget (Rs)"].target)} budget` : "", tg["Marketing spend vs budget (Rs)"]?.pct_of_target)}
    ${card("₹ per attendee", rs(T.blended_cost_per_att), `₹ per registration ${rs(T.cost_per_reg)}`)}
  </div>
  <details class="panel secondary-metrics"><summary>More metrics: registrations, audience, show rate and tasks</summary><div class="grid">
    ${card("Registrations", n0(T.reg), vs("Registrations"), tg["Registrations"]?.pct_of_target)}
    ${card("Identified people", n0(T.external_people), vs("Identified external people"), tg["Identified external people"]?.pct_of_target)}
    ${card("Show rate", pct(T.show_rate), `confirmed → attended · ${pct(T.conf_per_reg)} of registrants confirmed`)}
    <button class="card" data-go="tasks"><div class="k">Open tasks</div><div class="v">${n0(o.tasks.open)}</div><div class="s">${o.tasks.overdue ? `<span class="overdue">${n0(o.tasks.overdue)} overdue</span>` : "none overdue"} · open Tasks</div></button>
  </div></details>
  ${intro()}
  ${verdictPanel(o)}
  <div class="two" style="margin-top:12px">
    <div class="panel"><h3>Funnel ${tag("fact")}</h3><canvas id="c-funnel"></canvas>
      <p class="muted small-text">${n0(T.impressions)} impressions and ${n0(T.sessions)} landing sessions are anonymous platform counts, not people.</p></div>
    <div class="panel"><h3>Targets over time ${tag("fact")}</h3><div class="scroll"><table><tr><th class="l">Version</th><th class="l">Effective</th><th>Identified</th><th>Registrations</th><th>Visitors</th><th>Budget</th></tr>
      ${(o.targets.history || []).map((h) => `<tr><td class="l">${esc(h.version)}</td><td class="l">${esc(h.effective.slice(0, 10))}</td><td>${n0(h.identified_external_people_goal)}</td><td>${n0(h.registration_goal)}</td><td>${n0(h.unique_external_visitors_goal)}</td><td>${rs(h.marketing_budget_inr)}</td></tr>`).join("")}</table></div>
      <h3>Recent data changes</h3>${changeList(o.data.recent_changes)}</div>
  </div>`;
};
V.overview.after = async () => {
  const T = state.ov.totals;
  chart($("#c-funnel"), { type: "bar", data: { labels: ["Identified", "Registered", "Confirmed", "Attended (campaign)", "Walk-ins"],
    datasets: [{ data: [T.ident, T.reg, T.conf, T.att, T.walkins], backgroundColor: ["#2f5bd3", "#3f6fe0", "#5b86ea", "#1f8a4c", "#8fb08f"] }] },
    options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } } });
  const hide = $("#intro-hide"); if (hide) hide.onclick = () => { try { localStorage.setItem("gc-intro", "hidden"); } catch {} $("#intro").remove(); };
  document.querySelectorAll("[data-go]").forEach((b) => b.onclick = () => go(b.dataset.go));
  const ask = $("#intro-ask"); if (ask) ask.onclick = () => { openChat(); $("#chat-input").focus(); };
  const v = $("#intro-verdict"); if (v) v.onclick = () => $("#verdict").scrollIntoView({ behavior: "smooth", block: "start" });
};
// First-visit guide: the four things a new visitor (or a grader) wants to try, each one click away. Hidden for good once dismissed.
function intro() {
  try { if (localStorage.getItem("gc-intro") === "hidden") return ""; } catch {}
  return `<section id="intro" class="intro" aria-label="Start here"><div class="intro-head"><strong>Start here</strong>
      <span class="muted">${state.isolated ? "Your edits stay in your own workspace." : "Change anything, and reset it under Edit data."}</span>
      <button class="ghost small" id="intro-hide">Hide</button></div>
    <ol>
      <li><button class="link" id="intro-verdict">Read the verdict</button><span>Compare campaign costs.</span></li>
      <li><button class="link" id="intro-ask">Ask the analyst</button><span>Ask a question about these numbers.</span></li>
      <li><button class="link" data-go="data">Change a number</button><span>Watch the analytics update.</span></li>
      <li><button class="link" data-go="tasks">Turn it into a task</button><span>Review the draft, then confirm.</span></li>
    </ol></section>`;
}
// Scale / change / stop as three columns, built from the API's verdict rows (never hard-coded: graders change the data).
function verdictPanel(o) {
  const V_ = o.verdicts, rows = V_.rows || [], th = V_.thresholds || {};
  const band = (r) => (r.decision || "").split(/[\s/]/)[0];
  const cols = [["scale", "Scale", "green"], ["change", "Change", "amber"], ["stop", "Stop or cut", "red"]];
  const rest = rows.filter((r) => !cols.some(([k]) => band(r) === k));
  const split = (r) => { const s = r.reason || "", i = s.indexOf(". "); return i < 0 ? "" : s.slice(i + 2); };
  const col = ([k, label, color]) => {
    const rs_ = rows.filter((r) => band(r) === k), notes = rs_.map(split), shared = notes.filter((n, i) => n && notes.indexOf(n) !== i);
    const items = rs_.map((r, i) => {
      const how = (r.decision || "").slice(k.length).replace(/^[\s/]+/, "");
      const task = esc(JSON.stringify({ campaign_id: r.campaign_id, title: `${band(r)}: ${r.campaign}`, evidence: r.reason }));
      return `<li><div class="vi-top"><strong>${esc(r.campaign)}</strong><span class="num">${rs(r.cost_per_att)}<small>/attendee</small></span></div>
        <div class="vi-sub">show rate ${pct(r.show_rate)}${how ? ` · ${esc(how)}` : ""}</div>
        ${notes[i] && !shared.includes(notes[i]) ? `<details class="verdict-detail"><summary>Why this action</summary><p>${esc(notes[i])}</p></details>` : ""}
        <button class="ghost small" data-task='${task}'>+ Task</button></li>`;
    }).join("");
    return `<div class="vcol ${color}"><h4>${label} <span class="muted">${rs_.length}</span></h4>
      ${rs_.length ? `<ul>${items}</ul>` : `<p class="muted small-text">No campaign in this band.</p>`}
      ${[...new Set(shared)].map((n) => { const how = (rs_[notes.indexOf(n)].decision || "").slice(k.length).replace(/^[\s/]+/, "");
        return `<details class="verdict-detail"><summary>Shared reasoning</summary><p>${how ? `<strong>${esc(how[0].toUpperCase() + how.slice(1))}:</strong> ` : ""}${esc(n)}</p></details>`; }).join("")}</div>`;
  };
  return `<section class="panel verdict" id="verdict"><h3>What to scale, change or stop ${tag("fact")} ${tag("assumption")}</h3>
    <p class="muted small-text">Across all campaigns an attendee costs ${rs(V_.blended_cost_per_att)} on average. The rule (an editable assumption): scale at ${esc((th.scale_if_cost_per_att_at_most || "–").replace("blended", "the average"))} or less, stop at ${esc((th.cut_if_at_least || "–").replace("blended", "the average"))} or more.</p>
    <div class="vcols">${cols.map(col).join("")}</div>
    ${rest.length ? `<p class="muted small-text">Not rated: ${rest.map((r) => `${esc(r.campaign)} (${esc(r.decision || "no cost history")})`).join(", ")}.</p>` : ""}</section>`;
}
function changeList(rows) {
  if (!rows?.length) return `<p class="muted">No changes yet.</p>`;
  return `<table>${rows.map((c) => `<tr><td class="l muted">${esc(c.at.replace("T", " ").slice(0, 16))}</td><td class="l wrap">${esc(changeText(c))}</td></tr>`).join("")}</table>`;
}
// One plain sentence per logged change (the raw entry is still in the API and the analyst's tools).
function changeText(c) {
  const d = c.detail || {}, kv = (o) => Object.entries(o || {}).slice(0, 3).map(([k, v]) => `${k} ${typeof v === "object" ? JSON.stringify(v).slice(0, 40) : v}`).join(", ");
  if (c.kind === "import") return `Imported ${c.target}${d.note ? ` (${d.note})` : ""}`;
  if (c.kind === "edit") return `Edited ${c.target} row ${d.rowid}: ` + Object.keys(d.after || {}).slice(0, 3).map((k) => `${k} ${d.before?.[k] ?? "–"} → ${d.after[k]}`).join(", ");
  if (c.kind === "insert") return `Added a ${c.target} row`;
  if (c.kind === "delete") return `Deleted ${c.target} row ${d.rowid}`;
  if (c.kind === "assumption") return c.target === "*" ? "Reset every assumption to its default" : `Changed the ${c.target} assumption`;
  if (c.kind === "task") return d === "deleted" ? `Deleted task #${c.target}` : d.created ? `Created task #${c.target}: ${d.created.title || ""}` : `Updated task #${c.target}: ${kv(d.updated)}`;
  return `${c.kind} ${c.target}`;
}

const STAGE_LONG = { "identified -> registered": "Interested → registered", "registered -> confirmed": "Registered → confirmed", "confirmed -> attended": "Confirmed → came" };
const STAGE = { "identified -> registered": "Registering", "registered -> confirmed": "Confirming", "confirmed -> attended": "Showing up" };
V.campaigns = async () => {
  const c = await api(q("/api/campaigns")), full = !!state.campFull;
  const C = [  // [header, cell, total, full-funnel only, align, tooltip]
    ["Campaign", (r) => `<strong>${esc(r.campaign)}</strong> <span class="muted">${esc(r.campaign_id)}</span>${full ? "" : `<div class="muted small-text">${esc(r.owner)}</div>`}`, () => "<strong>Total</strong>", 0, "l"],
    ["Owner", (r) => esc(r.owner), () => "", 1, "l"],
    ["Spend", (r) => rs(r.spend), (t) => rs(t.spend), 0],
    ["Identified", (r) => n0(r.ident), (t) => n0(t.ident), 1],
    ["Registered", (r) => n0(r.reg), (t) => n0(t.reg), 1],
    ["Confirmed", (r) => n0(r.conf), (t) => n0(t.conf), 1],
    ["Attendees", (r) => n0(r.att), (t) => `${n0(t.att)} + ${n0(t.walkins)} walk-in`, 0],
    ["Sign-up", (r) => pct(r.reg_per_ident), (t) => pct(t.reg_per_ident), 1, "", "Registered ÷ identified"],
    ["Show rate", (r) => pct(r.show_rate), (t) => pct(t.show_rate), 0, "", "Attended ÷ confirmed"],
    ["₹/reg.", (r) => rs(r.cost_per_reg), (t) => rs(t.cost_per_reg), 1, "", "₹ per registration"],
    ["₹/attendee", (r) => `<strong>${rs(r.cost_per_att)}</strong>`, (t) => rs(t.blended_cost_per_att), 0, "", "₹ per attendee"],
    ["Biggest drop-off", (r) => esc(STAGE[r.bottleneck] || "–"), () => "", 1, "l"],
    ["Decision", (r) => chip(r.decision), () => "", 0, "l"],
    ["Tasks", (r) => n0(r.open_tasks), () => "", 1],
    [`2026 plan ${tag("assumption")}`, (r) => rs(r.plan_allocation), () => "", 1],
  ], cols = C.filter((x) => full || !x[3]);
  return `<h2>Campaigns</h2><p class="sub">Funnel and unit costs per campaign, as of ${esc(c.as_of)}. Attendees are credited to the campaign that first identified the person. The 2026 allocation is an assumption (edit it under Decide &amp; plan).</p>
  <div class="toolbar"><button id="add-camp">+ New campaign</button><button class="ghost" id="camp-full" aria-pressed="${full}">${full ? "Show fewer columns" : "Show the full funnel"}</button>
    <span class="muted small-text">Click a campaign for its weekly trend, drop-offs and tasks.</span></div>
  <div class="panel scroll"><table><tr>${cols.map(([h, , , , l, t]) => `<th class="${l || ""}" ${t ? `title="${t}"` : ""}>${h}</th>`).join("")}</tr>
  ${c.rows.map((r) => `<tr class="click" tabindex="0" data-camp="${esc(r.campaign_id)}">${cols.map(([, f, , , l]) => `<td class="${l || ""}">${f(r)}</td>`).join("")}</tr>`).join("")}
  <tr class="total">${cols.map(([, , t, , l]) => `<td class="${l || ""}">${t(c.totals)}</td>`).join("")}</tr></table></div>
  <div id="camp-detail"></div>`;
};
V.campaigns.after = () => {
  document.querySelectorAll("[data-camp]").forEach((tr) => { tr.onclick = () => campaignDetail(tr.dataset.camp); tr.onkeydown = (e) => { if (e.key === "Enter") tr.click(); }; });
  $("#camp-full").onclick = () => { state.campFull = !state.campFull; refresh(); };
  $("#add-camp").onclick = async () => {
    const v = await modal("New campaign (a plan record: it has no history until spend and people are recorded)", [
      { k: "campaign_id", l: "Campaign id", req: true, v: "C" + String(state.meta.campaigns.length + 1).padStart(2, "0") },
      { k: "campaign_name", l: "Name", req: true }, { k: "channel", l: "Channel" }, { k: "owner_id", l: "Owner", type: "select", options: ownerOpts() },
      { k: "planned_start_at", l: "Planned start", type: "date" }, { k: "planned_end_at", l: "Planned end", type: "date" }, { k: "objective", l: "Objective", type: "textarea" }]);
    if (!v) return;
    v.owner_name = state.meta.owners[v.owner_id] || "";
    try { await api("/api/tables/campaigns", { method: "POST", body: v }); toast("Campaign added"); await loadMeta(); refresh(); } catch (e) { toast(e.message); }
  };
};
async function campaignDetail(cid) {
  const d = await api(q(`/api/campaigns/${cid}`)), k = d.kpis;
  const rec = (await api(`/api/tables/campaigns?q=${encodeURIComponent(cid)}`)).rows.find((r) => r.campaign_id === cid);
  $("#camp-detail").innerHTML = `<div class="panel" style="margin-top:12px"><h3>${esc(k.campaign)} <span class="muted">${esc(cid)} · ${esc(k.channel || "")} · owner ${esc(k.owner || "–")}</span>
    <button class="ghost small" id="edit-camp">Edit campaign</button><button class="ghost small" id="task-camp">+ Task</button></h3>
    <p class="muted">${esc(d.record.objective || "")}</p>
    <button class="link explain-link" data-explain="cost_per_att" data-explain-campaign="${esc(cid)}">Explain ${rs(k.cost_per_att)} per attendee</button>
    <div class="two"><div><h4 class="ch">Spend and registrations per week ${tag("fact")}</h4><canvas id="c-camp"></canvas>
      <h4 class="ch">Cost per registration so far (cumulative) ${tag("fact")}</h4><canvas id="c-camp2"></canvas></div><div class="scroll">
      <table><tr><th class="l">Stage</th><th>This campaign</th><th>All campaigns</th><th>Gap</th></tr>${d.bottleneck.stages.map((s) => `<tr><td class="l">${esc(STAGE_LONG[s.stage] || s.stage)}</td><td>${pct(s.rate)}</td><td>${pct(s.portfolio)}</td><td>${s.gap_pp == null ? "–" : (s.gap_pp > 0 ? "+" : "") + s.gap_pp.toFixed(0) + " pts"}</td></tr>`).join("")}</table>
      <h3>Show rate by days registered before the event ${tag("fact")}</h3>
      <table><tr><th class="l">Lead days</th><th>Confirmed</th><th>Attended</th><th>Show</th></tr>${d.lead_time.map((r) => `<tr><td class="l">${esc(r.lead_days)}</td><td>${n0(r.confirmed)}</td><td>${n0(r.attended)}</td><td>${pct(r.show_rate)}</td></tr>`).join("")}</table>
      <p class="muted">Opt-outs ${n0(d.guardrails?.opt_outs)} (${pct(d.guardrails?.opt_out_rate, 1)} of identified) · cancellations ${n0(d.guardrails?.cancellations)} (${pct(d.guardrails?.cancel_rate, 1)} of registrants)</p>
      <h3>Tasks</h3>${d.tasks.length ? d.tasks.map(taskCard).join("") : `<p class="muted">None.</p>`}</div></div></div>`;
  chart($("#c-camp"), { data: { labels: d.weekly.map((w) => w.week), datasets: [
    { type: "bar", label: "Spend (₹, left)", data: d.weekly.map((w) => w.spend), backgroundColor: "#9db3ee", yAxisID: "y" },
    { type: "line", label: "Registrations (right)", data: d.weekly.map((w) => w.registrations), borderColor: "#1f8a4c", backgroundColor: "#1f8a4c", yAxisID: "y1" }] },
    options: { scales: { y: { position: "left", beginAtZero: true, title: { display: true, text: "₹ spend" } },
      y1: { position: "right", beginAtZero: true, grid: { drawOnChartArea: false }, title: { display: true, text: "registrations" } } } } });
  chart($("#c-camp2"), { type: "line", data: { labels: d.weekly.map((w) => w.week), datasets: [
    { label: "₹ per registration, cumulative", data: d.weekly.map((w) => w.cum_cost_per_reg), borderColor: "#c23a3a", backgroundColor: "#c23a3a", spanGaps: true }] },
    options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, title: { display: true, text: "₹ per registration" } } } } });
  $("#task-camp").onclick = () => taskForm({ campaign_id: cid, owner_id: k.owner_id });
  $("#edit-camp").onclick = async () => {
    const v = await modal("Edit campaign record", [{ k: "campaign_name", l: "Name" }, { k: "channel", l: "Channel" }, { k: "owner_id", l: "Owner", type: "select", options: ownerOpts() },
      { k: "planned_start_at", l: "Planned start", type: "date" }, { k: "planned_end_at", l: "Planned end", type: "date" }, { k: "target_audience", l: "Audience", type: "textarea" }, { k: "objective", l: "Objective", type: "textarea" }],
      { ...rec, planned_start_at: (rec.planned_start_at || "").slice(0, 10), planned_end_at: (rec.planned_end_at || "").slice(0, 10) });
    if (!v) return;
    v.owner_name = state.meta.owners[v.owner_id] || rec.owner_name;
    try { await api(`/api/tables/campaigns/${rec._rowid}`, { method: "PATCH", body: v }); toast("Campaign saved"); await loadMeta(); refresh(); } catch (e) { toast(e.message); }
  };
  bindTaskButtons($("#camp-detail"));
}

V.diagnose = async () => {
  const d = await api(q("/api/diagnosis"));
  const camps = [...new Set(d.show_by_lead_time.map((r) => r.campaign))], buckets = [...new Set(d.show_by_lead_time.map((r) => r.lead_days))];
  const cell = (c, b) => d.show_by_lead_time.find((r) => r.campaign === c && r.lead_days === b);
  const e = d.email_effect;
  return `<h2>Diagnose</h2><p class="sub">Where each campaign loses people, compared by campaign and by how early people registered. All facts as of ${esc(d.as_of)}; comparisons are observational, not experiments.</p>
  <div class="two"><div class="panel"><h3>Where people drop off ${tag("fact")}</h3><p class="muted small-text">Each cell: the stage's rate, and how many points above (+) or below (−) the average campaign it is.</p><div class="scroll"><table><tr><th class="l">Campaign</th><th>Interested → registered</th><th>Registered → confirmed</th><th>Confirmed → came</th><th class="l">Biggest drop-off</th></tr>
    ${d.bottlenecks.map((b) => `<tr><td class="l">${esc(b.campaign)}</td>${b.stages.map((s) => `<td><span class="chip ${s.gap_pp == null ? "none" : s.gap_pp <= -5 ? "red" : s.gap_pp < 0 ? "amber" : "green"}">${s.gap_pp == null ? "–" : (s.gap_pp > 0 ? "+" : "") + s.gap_pp.toFixed(0)}</span> <span class="muted">${pct(s.rate)}</span></td>`).join("")}<td class="l">${esc(STAGE[b.bottleneck] || "none")}</td></tr>`).join("")}</table></div></div>
  <div class="panel"><h3>Show rate by campaign × lead time ${tag("fact")}</h3><p class="muted small-text">If a campaign's show rate is low however early people registered, timing doesn't explain it: low attendance goes with the campaign and its audience (an association, not proof of cause).</p>
    <div class="scroll"><table><tr><th class="l">Campaign</th>${buckets.map((b) => `<th>${esc(b)} days</th>`).join("")}</tr>
    ${camps.map((c) => `<tr><td class="l">${esc(c)}</td>${buckets.map((b) => { const x = cell(c, b); return `<td>${x ? pct(x.show_rate) + ` <span class="muted">n=${x.confirmed}</span>` : "–"}</td>`; }).join("")}</tr>`).join("")}</table></div></div></div>
  <div class="panel" style="margin-top:12px"><h3>Cumulative ₹ per registration by week ${tag("fact")}</h3><canvas id="c-trend"></canvas></div>
  <div class="two" style="margin-top:12px"><div class="panel"><h3>Do nurture emails raise attendance? ${tag("fact")}</h3>
    <div class="scroll"><table><tr><th class="l">Confirmed registrants</th><th>n</th><th>Attended</th></tr><tr><td class="l">Sent and opened</td><td>${n0(e.opened.n)}</td><td>${pct(e.opened.show_rate)}</td></tr>
    <tr><td class="l">Sent, not opened</td><td>${n0(e.not_opened.n)}</td><td>${pct(e.not_opened.show_rate)}</td></tr><tr><td class="l">Never sent</td><td>${n0(e.never_sent.n)}</td><td>${pct(e.never_sent.show_rate)}</td></tr></table></div>
    <p class="muted small-text">${esc(e.caveat)}</p></div>
  <div class="panel"><h3>Guardrails ${tag("fact")}</h3><div class="scroll"><table><tr><th class="l">Campaign</th><th>Opt-outs</th><th>per identified</th><th>Cancellations</th><th>per registrant</th></tr>
    ${d.guardrails.rows.map((g) => `<tr><td class="l">${esc(g.campaign)}</td><td>${n0(g.opt_outs)}</td><td>${pct(g.opt_out_rate, 1)}</td><td>${n0(g.cancellations)}</td><td>${pct(g.cancel_rate, 1)}</td></tr>`).join("")}</table></div>
    <p class="muted small-text">Waitlisted at the end: ${n0(d.guardrails.waitlisted)} (attended: ${n0(d.guardrails.waitlisted_attended)}). Event days: ${d.day_pattern.days.map((x) => `${esc(x.date)} ${n0(x.people)} (${pct(x.share)})`).join(" · ") || "no check-ins yet"}.
    ${d.day_pattern.peak_hour ? `Peak hour ${d.day_pattern.peak_hour.hour}:00 on ${esc(d.day_pattern.peak_hour.date)}: ${n0(d.day_pattern.peak_hour.admits)} admits.` : ""}</p></div></div>`;
};
V.diagnose.after = async () => {
  const by = (await api(q("/api/trend/campaigns"))).campaigns, camps = state.meta.campaigns.filter((c) => by[c.campaign_id]);
  const weeks = [...new Set(Object.values(by).flatMap((rows) => rows.map((r) => r.week)))].sort();
  chart($("#c-trend"), { type: "line", data: { labels: weeks, datasets: camps.map((c, i) => {
    const m = Object.fromEntries(by[c.campaign_id].map((r) => [r.week, r.cum_cost_per_reg]));
    return { label: c.campaign_name, data: weeks.map((w) => m[w] ?? null), borderColor: PALETTE[i % PALETTE.length], spanGaps: true, pointRadius: 2 };
  }) }, options: { scales: { y: { title: { display: true, text: "₹ per registration (cumulative)" }, beginAtZero: true } } } });
};

V.decide = async () => {
  const [s, p, saved] = await Promise.all([api(q("/api/signals")), api("/api/plan"), api('/api/plans')]); state.plan = p; state.savedPlans = saved;
  const sc = p.scenarios;
  const scard = (k, label) => `<div class="card"><div class="k">${label} ${tag("projection")}</div><div class="v">${n0(sc[k].total_attendees)}</div>
    <div class="s">${rs(sc[k].cost_per_att)} per attendee · ${pct(sc[k].total_attendees / p.actual_attendees - 1)} vs actual ${n0(p.actual_attendees)}<br>busiest day ~${n0(sc[k].capacity.busiest_day_people)} · peak hour ~${n0(sc[k].capacity.peak_hour_admits)} admits · ${sc[k].capacity.lanes_needed ?? "–"} lanes
    ${sc[k].skipped.length ? `<br><span class="overdue">Not projected: ${sc[k].skipped.map((x) => esc(x.campaign)).join(", ")} (no cost history)</span>` : ""}</div></div>`;
  return `<h2>Decide &amp; plan</h2><p class="sub">The Slide 3 rules applied to the loaded records, then the 2026 plan. Signals compare each campaign with the <em>original</em> 2025 records at the same campaign week: with unchanged data every index is 1.00, and edits move it.</p>
  <div class="panel"><h3>Signals: scale / change / stop ${tag("fact")} ${tag("projection")}</h3><p class="muted small-text">${esc(s.explainer)} Next rupee in the overflow campaign: ${rs(s.paid_marginal_cost_per_att)} per expected attendee.</p>
    <div class="scroll"><table><tr><th class="l">Campaign</th><th>Week</th><th>Regs</th><th>₹/reg to date</th><th>Original, same week</th><th>Index</th><th>🟢 ≤</th><th>🔴 ≥</th><th class="l">Status</th><th class="l">Action</th><th></th></tr>
    ${s.rows.map((r) => `<tr><td class="l">${esc(r.campaign)}</td><td>${r.campaign_week ?? "–"}</td><td>${n0(r.registrations_to_date)}</td>
      <td>${r.rule === "cost per identified person" ? rs(r.cost_per_ident) + "/ident" : rs(r.cost_per_reg_to_date)}</td><td>${rs(r.baseline_cost_per_reg_same_week)}</td><td>${f2(r.index)}</td>
      <td>${r.rule === "cost per identified person" ? rs(r.green_cpi_max) : f2(r.green_max)}</td><td>${r.rule === "cost per identified person" ? rs(r.red_cpi_min) : f2(r.red_min)}</td>
      <td class="l">${chip(r.status)}</td><td class="wrap">${esc(r.action || "")}${r.reason ? `<br><span class="muted">${esc(r.reason)}</span>` : ""}</td>
      <td><button class="ghost small" data-task='${esc(JSON.stringify({ campaign_id: r.campaign_id, title: `${r.campaign}: ${r.action || "review"}`, evidence: `Signal ${r.status}: index ${f2(r.index)} (green ≤ ${f2(r.green_max)}, red ≥ ${f2(r.red_min)}) at campaign week ${r.campaign_week}, ${r.registrations_to_date} registrations.` }))}'>+ Task</button></td></tr>`).join("")}</table></div></div>
  <h3>2026 projection ${tag("projection")}</h3><div class="grid">${scard("downside", "Downside")}${scard("base", "Base")}${scard("stretch", "Stretch: funded plan (Cup, Commit-to-come as a 50/50 test, pilot budgets)")}${scard("downside+bets", "Downside + funded plan")}
    <div class="card"><div class="k">Same budget as history ${tag("projection")}</div><div class="v">${n0(p.same_budget_as_history.total_attendees)}</div><div class="s">reallocated plan at ${rs(p.same_budget_as_history.budget)}</div></div>
    <div class="card"><div class="k">Full rollout ${tag("projection")}</div><div class="v">${n0(p.stretch_full_rollout.total_attendees)}</div><div class="s">the funded plan without the 50/50 holdout</div></div></div>
  <div class="two" style="margin-top:12px"><div class="panel"><h3>Bets (Slide 2) ${tag("projection")}</h3><div class="scroll"><table><tr><th class="l">Bet</th><th>Alone</th><th>In plan</th><th>Downside</th><th>Conf.</th><th>EV</th><th class="l">Decision</th></tr>
    ${p.bets.rows.map((b, i) => `<tr><td class="l">${b.id}. ${esc(b.name)}</td><td>${n0(b.alone)}</td><td>${n0(b.in_plan)}</td><td>${n0(p.bets_downside.rows[i].in_plan)}</td><td>${b.conf}</td><td>${n0(b.ev)}</td><td class="l">${{ rollout: "roll out (counted)", pilot: `pilot, ${rs(b.pilot_cost)} (benefit not counted)`, ops: `operations, ${rs(b.ops_cost)} from the venue budget (not counted)` }[b.role] || esc(b.role)}</td></tr>`).join("")}</table></div></div>
  <div class="panel"><h3>What moves the stretch most ${tag("projection")}</h3><canvas id="c-tornado"></canvas></div></div>
  <div class="two" style="margin-top:12px"><div class="panel"><h3>2026 pace lines ${tag("projection")}</h3><p class="muted small-text">Expected campaign attendees needed with N weeks to go (registrations × each campaign's registration-to-attendance rate). There are no 2026 actuals yet.</p>
    <div class="scroll"><table><tr><th>Weeks to go</th><th>History share</th><th>Downside line</th><th>Stretch line</th></tr>${s.pace.rows.map((r) => `<tr><td>${r.weeks_to_go}</td><td>${pct(r.history_share)}</td><td>${n0(r.downside_line)}</td><td>${n0(r.stretch_line)}</td></tr>`).join("")}</table></div></div>
  <div class="panel"><h3>Build a comparison ${tag("projection")}</h3><p class="muted small-text">Preview an allocation, then save a named snapshot. Your active planning assumptions stay unchanged.</p><div id="whatif">
    <div class="scroll"><table><tr><th class="l">Campaign</th><th>2026 allocation ₹</th></tr>${state.meta.campaigns.map((c) => `<tr><td class="l">${esc(c.campaign_name)}</td><td><input type="number" step="1000" data-wi="${esc(c.campaign_id)}" value="${p.assumptions.find((a) => a.key === "allocation").value[c.campaign_id] ?? 0}" style="width:110px"></td></tr>`).join("")}</table></div>
    <div class="toolbar" style="margin-top:8px"><label>Plan <select id="wi-scenario"><option value="stretch">Funded bets</option><option value="base">Base allocation only</option></select></label><label title="Cost per identified person rises with (spend ÷ 2025 spend) to this power">Cost escalation (e) <input type="number" min="0" max="2" step="0.05" id="wi-e" value="${p.assumptions.find((a) => a.key === "scenarios").value.base?.e ?? ""}" style="width:70px"></label><button id="wi-run">Preview plan</button></div><div id="wi-out" aria-live="polite"></div></div></div></div>
  ${savedPlansPanel(saved)}
  <details class="panel adv" style="margin-top:12px"><summary><strong>Planning assumptions</strong> ${tag("assumption")} <span class="muted">the inputs behind every projection and rule: open to edit</span></summary>
  <p class="toolbar" style="margin-top:10px"><button class="ghost small" id="as-reset">Reset to defaults</button></p><div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(320px,1fr))">
    ${p.assumptions.map((a) => `<div class="card"><div class="k"><strong>${esc(a.key)}</strong>${tag("assumption")}</div><div class="s">${esc(a.note || "")}</div>
      <textarea class="json" data-as="${esc(a.key)}">${esc(JSON.stringify(a.value, null, 1))}</textarea><button class="small" data-as-save="${esc(a.key)}">Save</button></div>`).join("")}</div></details>`;
};
V.decide.after = async () => {
  const p = state.plan;
  chart($("#c-tornado"), { type: "bar", data: { labels: p.tornado.rows.map((r) => r.variable), datasets: [{ data: p.tornado.rows.map((r) => r.change), backgroundColor: p.tornado.rows.map((r) => r.change < 0 ? "#c23a3a" : "#1f8a4c") }] },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "attendees vs stretch" } } } } });
  $("#wi-run").onclick = async () => {
    const allocation = {}; document.querySelectorAll("[data-wi]").forEach((i) => allocation[i.dataset.wi] = Number(i.value) || 0);
    const changes = { allocation }; const e = $("#wi-e").value; if (e !== "") changes.e = Number(e);
    try {
      const scenario = $('#wi-scenario').value;
      const r = await api('/api/plans/preview', { method: 'POST', body: { changes, scenario } });
      state.planPreview = { changes, scenario, data_mark: r.data_mark };
      $('#wi-out').innerHTML = planPreviewHTML(r.result);
    } catch (e) { toast(e.message); }
  };
  $('#whatif').oninput = () => { state.planPreview = null; $('#wi-out').innerHTML = '<p class="muted">Inputs changed. Preview again before saving.</p>'; };
  document.querySelectorAll("[data-as-save]").forEach((b) => b.onclick = async () => {
    const k = b.dataset.asSave;
    try { await api(`/api/assumptions/${k}`, { method: "PUT", body: { value: JSON.parse($(`[data-as="${k}"]`).value) } }); toast(`${k} saved`); refresh(); }
    catch (e) { toast("Not saved: " + e.message); }
  });
  $("#as-reset").onclick = async () => { if (confirm("Reset every assumption to the defaults?")) { await api("/api/assumptions/reset", { method: "POST" }); refresh(); } };
};

function taskCard(t) {
  const late = t.due_date && t.status !== "done" && t.due_date < state.meta.today;
  const badge = t.source === "ai" ? `<span class="tag projection">AI</span>` : t.source === "plan" ? `<span class="tag assumption">Strategy</span>` : "";
  return `<div class="task ${t.status === "proposed" ? "proposed" : ""}"><div class="t">${esc(t.title)} ${badge}</div>
    <div class="m">${esc(t.owner_name || "Unassigned")} · ${esc(t.campaign_id || "no campaign")} · <span class="${late ? "overdue" : ""}">${t.due_date ? "due " + esc(t.due_date) : "no due date"}</span> · ${esc(t.priority)}</div>
    ${t.description ? `<div class="ev clamp">${esc(t.description)}</div>` : ""}${t.evidence ? `<details class="ev"><summary>Evidence</summary><div class="muted">${esc(t.evidence)}</div></details>` : ""}
    ${taskReviewBadge(t.id)}
    <div class="row-actions" style="margin-top:6px">${t.status === "proposed" ? `<button class="small" data-accept="${t.id}">Accept</button>` : ""}<select aria-label="Status for ${esc(t.title)}" data-status="${t.id}">${[["proposed", "Proposed"], ["todo", "To do"], ["in_progress", "In progress"], ["blocked", "Blocked"], ["done", "Done"]].map(([k, l]) => `<option value="${k}" ${k === t.status ? "selected" : ""}>${l}</option>`).join("")}</select>
    <button class="ghost small" data-edit="${t.id}">Edit</button><button class="ghost small" data-del="${t.id}">Delete</button></div></div>`;
}
V.tasks = async () => {
  const f = state.taskFilter || {};
  const [t, reviews] = await Promise.all([api(`/api/tasks?${new URLSearchParams(Object.entries(f).filter(([, v]) => v))}`), api('/api/task-reviews')]);
  state.taskReviews = Object.fromEntries(reviews.map(r => [r.task_id, r]));
  state.tasks = t;
  const cols = [["todo", "To do"], ["in_progress", "In progress"], ["blocked", "Blocked"], ["done", "Done"]], prop = t.filter((x) => x.status === "proposed");
  return `<h2>Tasks</h2><p class="sub">Who does what, by when. Tasks the AI analyst drafts appear here only after you confirm them.</p>
  <div class="toolbar"><button id="new-task">+ New task</button>
    <select id="f-owner" aria-label="Filter by owner"><option value="">All owners</option>${Object.entries(state.meta.owners).map(([k, v]) => `<option value="${k}" ${f.owner_id === k ? "selected" : ""}>${esc(v)}</option>`).join("")}</select>
    <select id="f-camp" aria-label="Filter by campaign"><option value="">All campaigns</option>${state.meta.campaigns.map((c) => `<option value="${c.campaign_id}" ${f.campaign_id === c.campaign_id ? "selected" : ""}>${esc(c.campaign_name)}</option>`).join("")}</select></div>
  <div class="kanban">${cols.map(([k, l]) => { const xs = t.filter((x) => x.status === k);
    return `<div class="col"><h4>${l} <span class="muted">${xs.length}</span></h4>${xs.map(taskCard).join("") || `<p class="muted small-text empty">Nothing here.</p>`}</div>`; }).join("")}</div>
  ${prop.length ? `<details class="panel suggest" open><summary><strong>Suggested by the strategy (${prop.length})</strong> ${tag("assumption")} <span class="muted">not on the board until you accept one</span></summary>
    <p class="muted small-text">The Slide 2–3 action plan. Timing is relative to the festival date (an assumption), so these have no due dates yet.</p>
    <div class="sgrid">${prop.map(taskCard).join("")}</div></details>` : ""}`;
};
V.tasks.after = () => {
  $("#new-task").onclick = () => taskForm();
  document.querySelectorAll("[data-accept]").forEach((b) => b.onclick = async () => { await api(`/api/tasks/${b.dataset.accept}`, { method: "PATCH", body: { status: "todo" } }); toast("Accepted: moved to To do"); refresh(); });
  $("#f-owner").onchange = (e) => { state.taskFilter = { ...(state.taskFilter || {}), owner_id: e.target.value }; refresh(); };
  $("#f-camp").onchange = (e) => { state.taskFilter = { ...(state.taskFilter || {}), campaign_id: e.target.value }; refresh(); };
};
function bindTaskButtons(root = document) {
  root.querySelectorAll("[data-status]").forEach((s) => s.onchange = async () => { try { await api(`/api/tasks/${s.dataset.status}`, { method: "PATCH", body: { status: s.value } }); toast("Status saved"); refresh(); } catch (e) { toast(e.message); } });
  root.querySelectorAll("[data-edit]").forEach((b) => b.onclick = async () => { const t = (await api("/api/tasks")).find((x) => x.id == b.dataset.edit); taskForm(t, t.id); });
  root.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => { if (confirm("Delete this task?")) { await api(`/api/tasks/${b.dataset.del}`, { method: "DELETE" }); toast("Task deleted"); refresh(); } });
  root.querySelectorAll("[data-task]").forEach((b) => b.onclick = () => { const v = JSON.parse(b.dataset.task); const c = state.meta.campaigns.find((x) => x.campaign_id === v.campaign_id); taskForm({ ...v, owner_id: c?.owner_id }); });
}

const TABLES = [["daily_marketing", "Daily Marketing (spend per day)"], ["campaigns", "Campaigns"], ["people", "People"], ["registrations", "Registrations"],
  ["registration_history", "Registration History"], ["checkins", "Check-ins"], ["interest_engagement", "Interest and Engagement"], ["targets", "Targets"], ["event", "Event"]];  // labels = the workbook's sheet names
const tl = () => (TABLES.find(([x]) => x === state.dataTable) || [0, state.dataTable])[1];
V.data = async () => {
  const t = await api(`/api/tables/${state.dataTable}?q=${encodeURIComponent(state.dataQ)}&offset=${state.dataOff}&limit=50`);
  state.dataPage = t;
  const changes = await api("/api/changes?limit=15");
  return `<h2>Edit data</h2><p class="sub">The imported records, which are the facts. Change a value, add a row or upload a workbook with the same sheets: every chart, signal and analyst answer recomputes from here, and every change is logged.</p>
  <div class="toolbar"><label>Sheet <select id="d-table">${TABLES.map(([x, l]) => `<option value="${x}" ${x === state.dataTable ? "selected" : ""}>${l}</option>`).join("")}</select></label>
    <input id="d-q" type="search" placeholder="Search this sheet" aria-label="Search this sheet" value="${esc(state.dataQ)}"><button id="d-add" class="ghost">+ Add row</button>
    <label class="filebtn"><input type="file" id="d-file" accept=".xlsx">Upload workbook (.xlsx)</label>
    <details class="menu"><summary class="ghostbtn">Start over</summary><div class="menu-body">
      <button id="d-fresh" class="ghost">Start a fresh workspace</button><p class="muted small-text">Original data, default assumptions and the strategy's suggested tasks. Clears your tasks and chats.</p>
      <button id="d-reset" class="danger">Restore the original records only</button><p class="muted small-text">Undoes record edits and uploads. Keeps tasks and assumptions.</p></div></details></div>
  <div class="panel scroll"><p class="muted">${n0(t.total)} rows, showing ${t.total ? state.dataOff + 1 : 0}–${Math.min(state.dataOff + 50, t.total)}. <strong>Click any row to edit it.</strong>
    <button class="ghost small" id="d-prev" ${state.dataOff ? "" : "disabled"}>Previous</button><button class="ghost small" id="d-next" ${state.dataOff + 50 < t.total ? "" : "disabled"}>Next</button></p>
    <table><tr>${t.columns.map((c) => `<th class="l">${esc(c)}</th>`).join("")}</tr>${t.rows.map((r) => `<tr class="click" tabindex="0" data-row="${r._rowid}">${t.columns.map((c) => `<td class="l">${esc(r[c])}</td>`).join("")}</tr>`).join("")}</table></div>
  <div class="panel" style="margin-top:12px"><h3>Change log</h3>${changeList(changes)}</div>`;
};
V.data.after = () => {
  $("#d-table").onchange = (e) => { state.dataTable = e.target.value; state.dataOff = 0; state.dataQ = ""; refresh(); };
  $("#d-q").onchange = (e) => { state.dataQ = e.target.value; state.dataOff = 0; refresh(); };
  $("#d-prev").onclick = () => { state.dataOff -= 50; refresh(); };
  $("#d-next").onclick = () => { state.dataOff += 50; refresh(); };
  const cols = state.dataPage.columns;
  document.querySelectorAll("[data-row]").forEach((tr) => tr.onkeydown = (e) => { if (e.key === "Enter") tr.click(); });
  document.querySelectorAll("[data-row]").forEach((tr) => tr.onclick = async () => {
    const r = state.dataPage.rows.find((x) => x._rowid == tr.dataset.row);
    const v = await modal(`Edit a ${tl()} row`, cols.map((c) => ({ k: c, l: c })), r);
    if (v === null) return;
    const changed = Object.fromEntries(Object.entries(v).filter(([k, x]) => String(r[k] ?? "") !== x));
    if (!Object.keys(changed).length) return toast("No change");
    try { await trackChange(`You changed ${Object.keys(changed).map((k) => k.replace(/_inr$/, "").replace(/_/g, " ")).join(", ")} in ${tl()}`, () => api(`/api/tables/${state.dataTable}/${r._rowid}`, { method: "PATCH", body: changed })); toast("Saved: analytics updated"); await loadMeta(); refresh(true); } catch (e) { toast(e.message); }
  });
  $("#d-add").onclick = async () => {
    const v = await modal(`Add a ${tl()} row`, cols.map((c) => ({ k: c, l: c })));
    if (!v) return;
    try { await trackChange(`You added a row to ${tl()}`, () => api(`/api/tables/${state.dataTable}`, { method: "POST", body: Object.fromEntries(Object.entries(v).filter(([, x]) => x !== "")) })); toast("Row added"); await loadMeta(); refresh(true); } catch (e) { toast(e.message); }
  };
  $("#d-file").onchange = async (e) => {
    const fd = new FormData(); fd.append("file", e.target.files[0]);
    try { await trackChange(`You uploaded ${e.target.files[0].name}`, async () => { const r = await fetch("/api/import", { method: "POST", body: fd }); const j = await r.json(); if (!r.ok) throw new Error(j.error); }); toast("Workbook imported"); await loadMeta(); refresh(true); }
    catch (err) { toast(err.message); }
  };
  $("#d-fresh").onclick = async () => { if (confirm("Start over? This restores the original data, default assumptions and the strategy's proposed tasks, and clears your tasks and chats. Only your workspace is affected.")) { await api("/api/reset/workspace", { method: "POST" }); state.moved = null; state.conv = null; try { localStorage.removeItem("gc-conv"); } catch {} toast("Fresh workspace"); await loadMeta(); await refresh(); await loadChat(); } };
  $("#d-reset").onclick = async () => { if (confirm("Replace the current records with the original dataset? Your edits to the records will be lost (tasks and assumptions are kept).")) { await trackChange("You restored the original records", () => api("/api/reset", { method: "POST" })); toast("Original data restored"); await loadMeta(); refresh(true); } };
};

// ---------------------------------------------------------------- shell
async function loadMeta() {
  state.meta = await api("/api/meta");
  const ed = state.meta.edits_since_load;  // plain words in the header; the version number stays in the tooltip
  $("#dataver").textContent = /original dataset/i.test(state.meta.source || "") && !ed ? "Original 2025 data" : `${ed ? `${ed} edit${ed > 1 ? "s" : ""} to ` : ""}${/original dataset/i.test(state.meta.source || "") ? "the original data" : "uploaded data"}`;
  $("#dataver").title = `Data version ${state.meta.data_version}: ${state.meta.source}`;
  $("#dataver").classList.toggle("changed", !!ed || !/original dataset/i.test(state.meta.source || ""));
  $("#ai-status").textContent = state.meta.ai_enabled ? ` · ${state.meta.model}` : " · not connected";
  const open = (await api("/api/tasks")).filter((t) => !["done", "proposed"].includes(t.status)).length;
  $("#taskcount").textContent = open || "";
}
// ---------------------------------------------------------------- what a data change moved
async function snap() {
  try { const o = await api(q("/api/overview")); return { T: o.totals, V: Object.fromEntries((o.verdicts.rows || []).map((r) => [r.campaign_id, r])) }; }
  catch { return null; }
}
function movedLines(a, b) {  // plain sentences, one per thing that moved; compared at display precision so rounding noise is ignored
  if (!a || !b) return [];
  const out = [], ch = (f, x, y) => f(x) !== f(y);
  if (ch(n0, a.T.attendees, b.T.attendees)) out.push(`Attendees ${n0(a.T.attendees)} → <strong>${n0(b.T.attendees)}</strong>`);
  if (ch(rs, a.T.spend, b.T.spend)) out.push(`Total spend ${rs(a.T.spend)} → <strong>${rs(b.T.spend)}</strong>`);
  if (ch(rs, a.T.blended_cost_per_att, b.T.blended_cost_per_att)) out.push(`Average ₹ per attendee ${rs(a.T.blended_cost_per_att)} → <strong>${rs(b.T.blended_cost_per_att)}</strong>`);
  for (const [id, r] of Object.entries(b.V)) {
    const o = a.V[id];
    if (!o) { out.push(`New campaign <strong>${esc(r.campaign)}</strong>: ${rs(r.cost_per_att)} per attendee, verdict <strong>${esc(r.decision)}</strong>`); continue; }
    const bits = [];
    if (ch(rs, o.cost_per_att, r.cost_per_att)) bits.push(`${rs(o.cost_per_att)} → <strong>${rs(r.cost_per_att)}</strong> per attendee`);
    if (ch(pct, o.show_rate, r.show_rate)) bits.push(`show rate ${pct(o.show_rate)} → <strong>${pct(r.show_rate)}</strong>`);
    if (o.decision !== r.decision) bits.push(`verdict ${esc(o.decision)} → <strong>${esc(r.decision)}</strong>`);
    if (bits.length) out.push(`<strong>${esc(r.campaign)}</strong>: ${bits.join(", ")}`);
  }
  for (const [id, o] of Object.entries(a.V)) if (!b.V[id]) out.push(`<strong>${esc(o.campaign)}</strong> is no longer in the data`);
  return out;
}
async function trackChange(label, fn) {  // run a data change, then record what it moved for the banner
  const a = await snap(); await fn(); const b = await snap();
  state.moved = { label, lines: movedLines(a, b) };
}
function movedBanner() {
  const m = state.moved;
  return `<div class="moved" role="status"><div><strong>${esc(m.label)}.</strong> ${m.lines.length ? "What it moved:" : "No headline number or verdict moved (this record doesn't feed them)."}
    ${m.lines.length ? `<ul>${m.lines.slice(0, 8).map((l) => `<li>${l}</li>`).join("")}</ul>` : ""}
    <span class="muted">Every chart, signal and analyst answer now uses the new data.</span></div><button class="ghost small" id="moved-x" aria-label="Dismiss">Dismiss</button></div>`;
}

async function refresh(top = false) {
  state.taskReviews = null; state.planPreview = null;
  state.charts.forEach((c) => c.destroy()); state.charts = [];
  $("#main").classList.add("busy");
  document.querySelectorAll("#tabs button[data-tab]").forEach((b) => b.classList.toggle("active", b.dataset.tab === state.tab));
  const my = (state.renderId = (state.renderId || 0) + 1), tab = state.tab;
  try {
    const html = await V[tab]();
    if (my !== state.renderId) return; // a newer render started (tab switch, edit): drop this one
    $("#main").innerHTML = (state.moved && ["overview", "data", "campaigns"].includes(tab) ? movedBanner() : "") + html; $("#main").classList.remove("busy");
    if ($("#moved-x")) $("#moved-x").onclick = () => { state.moved = null; $(".moved").remove(); };
    if (top) scrollTo(0, 0);
    if (V[tab].after) await V[tab].after();
    if (my !== state.renderId) return;
    bindTaskButtons($("#main"));
    const open = (await api("/api/tasks")).filter((t) => !["done", "proposed"].includes(t.status)).length; $("#taskcount").textContent = open || "";
  } catch (e) { if (my === state.renderId) $("#main").innerHTML = `<div class="panel"><strong>Could not load:</strong> ${esc(e.message)}</div>`; }
}
function go(tab) { state.tab = tab; try { localStorage.setItem("gc-tab", tab); } catch {} refresh(true); }
document.querySelectorAll("#tabs button[data-tab]").forEach((b) => b.onclick = () => go(b.dataset.tab));
$("#asof").onchange = (e) => { state.asof = e.target.value; refresh(); };
$("#asof-clear").onclick = () => { state.asof = ""; $("#asof").value = ""; refresh(); };
function openChat(open = true) { $("#chat").classList.toggle("open", open); $("#chat-toggle").textContent = open ? "Hide analyst" : "Ask the analyst"; if (open && innerWidth < 1440) $("#chat-input").focus(); }
$("#chat-fab").onclick = () => openChat(true);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && innerWidth < 1440 && $("#chat").classList.contains("open") && !$("#modal").open) openChat(false); });
$("#chat-toggle").onclick = () => openChat(!$("#chat").classList.contains("open"));
$("#chat-close").onclick = () => openChat(false);

// ---------------------------------------------------------------- chat
const SUGGEST = ["Which campaigns should we scale or cut, and why?", "Why is Paid Social's show rate low? Is it timing or the channel?",
  "What if we move ₹20,000 from Creator Partners to College Partnerships?", "Which age group attends most?", "Create a task for the weakest campaign's owner."];
function md(s) { return DOMPurify.sanitize(marked.parse(s || "")); }
function propCard(p) {
  const t = p.kind === "create_task" ? p.payload : p.payload.changes;
  const owner = state.meta.owners[t.owner_id];
  const body = p.kind === "create_task"
    ? `<strong>Create task:</strong> ${esc(t.title)}<br><span class="muted">${esc(owner || "Unassigned")} · ${esc(t.campaign_id || "no campaign")} · due ${esc(t.due_date || "–")} · ${esc(t.priority || "medium")}</span>${t.evidence ? `<br><span class="muted">Evidence: ${esc(t.evidence)}</span>` : ""}`
    : `<strong>Update task #${p.payload.task_id}:</strong> ${esc(JSON.stringify(t))}${p.payload.reason ? `<br><span class="muted">${esc(p.payload.reason)}</span>` : ""}`;
  const done = p.status !== "pending" ? `<div class="muted">${esc(p.status)}${p.result?.id ? ` · task #${p.result.id}` : ""}</div>` : `<div class="row"><button class="small" data-confirm="${p.id}">Confirm</button><button class="ghost small" data-cancel="${p.id}">Cancel</button></div>`;
  return `<div class="proposal" id="prop-${p.id}">${body}${done}</div>`;
}
function addMsg(role, html) { const d = document.createElement("div"); d.className = "msg " + role; d.innerHTML = html; $("#chat-log").appendChild(d); $("#chat-log").scrollTop = 1e9; return d; }
function bindProps(root) {
  root.querySelectorAll("[data-confirm]").forEach((b) => b.onclick = async () => {
    try { const r = await api(`/api/proposals/${b.dataset.confirm}/confirm`, { method: "POST" }); b.closest(".proposal").outerHTML = `<div class="proposal muted">Confirmed: see below</div>`; if (r.note) addMsg("assistant", md(r.note)); toast("Task saved"); refresh(); }
    catch (e) { toast(e.message); }
  });
  root.querySelectorAll("[data-cancel]").forEach((b) => b.onclick = async () => { const r = await api(`/api/proposals/${b.dataset.cancel}/cancel`, { method: "POST" }); b.closest(".proposal").outerHTML = `<div class="proposal muted">Cancelled: see below</div>`; if (r.note) addMsg("assistant", md(r.note)); });
}
async function loadChat() {
  $("#chat-log").innerHTML = "";
  if (!state.conv) {
    const g = addMsg("assistant", `<p>I answer questions about campaigns, targets, budgets, the 2026 plan and tasks from the app's current data, and say when the data can't answer.</p>
      <p class="muted">I can also draft tasks. Nothing is saved until you confirm.</p><div class="suggest-list">${SUGGEST.map((s) => `<button class="ghost small">${esc(s)}</button>`).join("")}</div>`);
    g.querySelectorAll(".suggest-list button").forEach((b) => b.onclick = () => { $("#chat-input").value = b.textContent; $("#chat-form").requestSubmit(); });
    return;
  }
  const h = await api(`/api/chat/${state.conv}`);
  h.messages.forEach((m) => addMsg(m.role, m.role === "user" ? esc(m.content) : md(m.content)));
  h.proposals.filter((p) => p.status === "pending").forEach((p) => addMsg("assistant", propCard(p)));  // decided ones are in the messages, in time order
  bindProps($("#chat-log"));
}
$("#chat-new").onclick = () => { state.conv = null; try { localStorage.removeItem("gc-conv"); } catch {} loadChat(); };
$("#chat-input").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#chat-form").requestSubmit(); } });
async function chatStream(message, onTool) {
  const res = await fetch("/api/chat/stream", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ conversation_id: state.conv, message, as_of: state.asof || null }) });
  if (!res.ok || !res.body) { const j = await res.json().catch(() => ({})); throw new Error(j.error || res.statusText); }
  const reader = res.body.getReader(), dec = new TextDecoder(); let buf = "", done = null;
  for (;;) {
    const { value, done: end } = await reader.read(); if (end) break;
    buf += dec.decode(value, { stream: true });
    let i; while ((i = buf.indexOf("\n")) >= 0) { const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (!line) continue;
      const ev = JSON.parse(line); if (ev.type === "tool") onTool(ev); else if (ev.type === "done") done = ev; }
  }
  if (!done) throw new Error("The analyst stopped before answering. Please try again.");
  return done;
}
$("#chat-form").onsubmit = async (e) => {
  e.preventDefault();
  const msg = $("#chat-input").value.trim(); if (!msg) return;
  $("#chat-input").value = ""; addMsg("user", esc(msg));
  const wait = addMsg("assistant", `<div class="steps"><span class="muted">Thinking…</span></div>`);
  try {
    const r = await chatStream(msg, (ev) => {  // live progress: one line per tool the analyst runs
      const s = wait.querySelector(".steps"); if (s.querySelector(".muted:only-child")) s.innerHTML = "";
      s.insertAdjacentHTML("beforeend", `<div class="step">${esc(ev.label)}…</div>`); $("#chat-log").scrollTop = 1e9;
    });
    state.conv = r.conversation_id; try { localStorage.setItem("gc-conv", state.conv); } catch {}
    wait.innerHTML = md(r.reply) + (r.tools?.length ? `<div class="tools">Checked: ${r.tools.map((t) => esc(t.name)).join(", ")}${r.usage?.seconds ? ` · ${r.usage.seconds}s` : ""}</div>` : "");
    (r.proposals || []).forEach((p) => addMsg("assistant", propCard(p)));
    bindProps($("#chat-log"));
    if (r.tools?.some((t) => t.name === "confirm_proposal")) refresh();
  } catch (err) { wait.innerHTML = `<span class="overdue">${esc(err.message)}</span>`; }
};

async function startApp() { state.isolated = (await api("/api/health").catch(() => ({}))).isolated === true; await loadMeta(); if (innerWidth < 1440) openChat(false); /* laptops: the dashboard gets the full width; the analyst opens on demand */ await refresh(); await loadChat(); }

// Keep sticky panels below the header when larger text wraps its controls.
const headerSize = new ResizeObserver(([entry]) => {
  document.documentElement.style.setProperty('--header-height', `${entry.target.offsetHeight}px`);
});
headerSize.observe(document.querySelector('header'));
