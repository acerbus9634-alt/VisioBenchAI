/* VisioBench AI frontend - plain JS, fetch only. No frameworks. */

const $ = (id) => document.getElementById(id);
const CATEGORIES = ["bar", "pie", "line", "geometry", "counting", "spatial", "table"];

let health = null;
let taskCache = [];
let selectedTaskId = null;

/* ---------------------------------------------------------------- api */

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let body = null;
  try { body = await res.json(); } catch (_) { /* empty body */ }
  if (!res.ok) {
    const detail = body && (body.detail || body.message);
    let message = typeof detail === "string"
      ? detail
      : Array.isArray(detail)
        ? detail.map((d) => `${d.loc ? d.loc.join(".") : ""} ${d.msg || ""}`).join("; ")
        : `HTTP ${res.status}`;
    const err = new Error(message || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return body;
}

function toast(message, isError = false) {
  const el = $("toast");
  el.textContent = message;
  el.classList.toggle("err", isError);
  el.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.add("hidden"), isError ? 6000 : 3200);
}

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => "&#" + c.charCodeAt(0) + ";");

const pct = (v) => (v === null || v === undefined ? "–" : `${(v * 100).toFixed(1)}%`);

/* ---------------------------------------------------------- navigation */

function showSection(name) {
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === name));
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.section === name));
  if (name === "dashboard") refreshAll();
  if (name === "tasks") loadTasks();
  if (name === "evaluate") loadEvalTaskOptions();
  if (name === "analytics") loadAnalytics();
  if (name === "history") loadHistory();
}

document.addEventListener("click", (e) => {
  const item = e.target.closest(".nav-item");
  if (item) showSection(item.dataset.section);
});

/* ------------------------------------------------------------ helpers */

function statCard(label, value, sub, cls = "") {
  return `<div class="stat ${cls}"><div class="k">${esc(label)}</div>
    <div class="v">${esc(value)}</div><div class="s">${esc(sub ?? "")}</div></div>`;
}

function barRows(rows, formatter = pct) {
  if (!rows || !rows.length) return `<div class="empty">No evaluated tasks yet.</div>`;
  return rows.map((r) => {
    const v = r.accuracy;
    const width = v === null || v === undefined ? 0 : Math.max(2, v * 100);
    return `<div class="bar-row">
      <span>${esc(r.key)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${width}%"></div></div>
      <span class="bar-val">${formatter(v)}</span>
    </div>`;
  }).join("");
}

function verdictOf(isCorrect, error) {
  if (error) return `<span class="verdict err">call failed</span>`;
  return isCorrect
    ? `<span class="verdict good">CORRECT</span>`
    : `<span class="verdict bad">INCORRECT</span>`;
}

function optionsHtml(options) {
  if (!options || !options.length) return "";
  const letters = "abcdefghijklmnopqrstuvwxyz";
  return `<ol class="opts">${options.map((o, i) =>
    `<li>${letters[i]}) ${esc(o)}</li>`).join("")}</ol>`;
}

/* ------------------------------------------------------------ health */

async function loadHealth() {
  try {
    health = await api("/api/health");
    $("conn-dot").classList.add("on");
    $("conn-text").textContent = `API ok · ${health.tasks} tasks · ${health.evaluations} evals`;
    $("info-health").textContent =
      `status ${health.status} · model ${health.gemini_model} · ` +
      `Gemini key ${health.gemini_key_set ? "set" : "NOT set (use Manual Evaluation)"} · ` +
      `tasks ${health.tasks} · evaluations ${health.evaluations}`;
    $("info-categories").textContent = (health.categories || CATEGORIES).join(", ");
  } catch (err) {
    $("conn-dot").classList.remove("on");
    $("conn-text").textContent = "API unreachable";
    $("info-health").textContent = `API unreachable: ${err.message}`;
  }
}

/* ---------------------------------------------------------- dashboard */

async function refreshAll() {
  await loadHealth();
  let an = null;
  try { an = await api("/api/analytics"); }
  catch (err) { toast(err.message, true); return; }

  const ev = an.evaluations;
  $("dash-cards").innerHTML =
    statCard("Tasks", an.tasks.total, "generated so far", "blue") +
    statCard("Evaluations", ev.total, `${ev.correct} correct · ${ev.incorrect} wrong`, "purple") +
    statCard("Accuracy", pct(ev.accuracy), ev.total ? "from raw rows" : "no evaluations yet", "ok") +
    statCard("Errors", ev.errors, "model calls that failed");

  $("dash-categories").innerHTML = Object.entries(an.tasks.by_category)
    .map(([k, v]) => `<div class="bar-row"><span>${esc(k)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, v * 8)}%"></div></div>
      <span class="bar-val">${v}</span></div>`).join("");

  $("dash-recent").innerHTML = an.recent.length
    ? an.recent.map((r) => `<div class="row" style="cursor:default">
        <span class="badge ${r.is_correct === true ? "ok" : r.is_correct === false ? "bad" : "err"}">
          ${r.is_correct === true ? "correct" : r.is_correct === false ? "wrong" : "error"}</span>
        <div class="grow"><div class="title">task #${r.task_id} · ${esc(r.model_name)}</div>
        <div class="sub">${esc(r.category || "")} ${esc(r.difficulty || "")}</div></div>
      </div>`).join("")
    : `<div class="empty">Nothing evaluated yet - start at Generate Tasks.</div>`;
}

/* ----------------------------------------------------------- generate */

function buildCategoryChips() {
  $("gen-categories").innerHTML = CATEGORIES.map((c) =>
    `<span class="chip on" data-cat="${c}">${c}</span>`).join("");
  $("gen-categories").querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => chip.classList.toggle("on"));
  });
  $("flt-category").innerHTML = `<option value="">all</option>` +
    CATEGORIES.map((c) => `<option>${c}</option>`).join("");
}

function selectedCategories() {
  return [...document.querySelectorAll("#gen-categories .chip.on")].map((c) => c.dataset.cat);
}

function taskCard(t) {
  return `<div class="task-card">
    <div style="display:flex;gap:6px;margin-bottom:8px;flex-wrap:wrap">
      <span class="badge cat">#${t.id} ${esc(t.category)}</span>
      <span class="badge">${esc(t.difficulty)}</span>
      <span class="badge">${esc(t.question_format)}</span>
    </div>
    <img src="${t.image_url}" alt="${esc(t.category)} task ${t.id}" loading="lazy" />
    <div class="task-q">${esc(t.question)}</div>
    ${optionsHtml(t.options)}
    <div class="hidden-answer">Answer hidden until evaluated · seed ${t.seed}</div>
  </div>`;
}

async function generateTasks() {
  const count = Number($("gen-count").value);
  const categories = selectedCategories();
  if (!categories.length) { toast("Pick at least one category.", true); return; }

  const btn = $("gen-btn");
  btn.disabled = true;
  btn.textContent = "Generating…";
  try {
    const tasks = await api("/api/tasks/generate", {
      method: "POST",
      body: JSON.stringify({
        count,
        categories,
        difficulty: $("gen-difficulty").value,
      }),
    });
    $("gen-results").innerHTML = tasks.map(taskCard).join("");
    toast(`Generated ${tasks.length} task${tasks.length === 1 ? "" : "s"}.`);
    loadHealth();
  } catch (err) {
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Generate";
  }
}

/* -------------------------------------------------------------- tasks */

async function loadTasks() {
  const params = new URLSearchParams();
  if ($("flt-category").value) params.set("category", $("flt-category").value);
  if ($("flt-difficulty").value) params.set("difficulty", $("flt-difficulty").value);
  try {
    taskCache = await api(`/api/tasks?${params}`);
  } catch (err) { toast(err.message, true); return; }

  $("flt-count").textContent = `${taskCache.length} task${taskCache.length === 1 ? "" : "s"}`;
  $("task-list").innerHTML = taskCache.length
    ? taskCache.map((t) => `<button type="button" class="row" data-id="${t.id}">
        <span class="badge cat">${esc(t.category)}</span>
        <span class="grow"><span class="title">#${t.id} · ${esc(t.difficulty)} · ${esc(t.question_format)}</span>
        <span class="sub">${esc(t.question)}</span></span>
      </button>`).join("")
    : `<div class="empty">No tasks match. Generate some first.</div>`;

  $("task-list").querySelectorAll(".row").forEach((row) => {
    row.addEventListener("click", () => openTask(Number(row.dataset.id)));
  });
  loadEvalTaskOptions();
}

async function openTask(id) {
  let t;
  try { t = await api(`/api/tasks/${id}`); }
  catch (err) { toast(err.message, true); return; }
  selectedTaskId = id;

  $("task-detail").innerHTML = `
    <div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap">
      <span class="badge cat">task #${t.id}</span>
      <span class="badge">${esc(t.category)}</span>
      <span class="badge">${esc(t.difficulty)}</span>
      <span class="badge">${esc(t.question_format)}</span>
    </div>
    <img src="${t.image_url}" alt="task ${t.id}" />
    <div class="task-q">${esc(t.question)}</div>
    ${optionsHtml(t.options)}
    <div class="hidden-answer">Ground truth and spec are stored, never returned here.</div>
    <div class="form-actions" style="margin-top:14px">
      <button class="btn" id="replay-btn">Check reproducibility</button>
      <button class="btn" id="eval-this">Evaluate this</button>
      <span class="hint" id="replay-out">seed ${t.seed}</span>
    </div>`;

  $("replay-btn").addEventListener("click", async () => {
    try {
      const r = await api(`/api/tasks/${t.id}/replay`);
      $("replay-out").textContent =
        `spec ${r.spec_match ? "match" : "DIFFERS"} · image ${r.image_match ? "match" : "DIFFERS"} (seed ${r.seed})`;
      toast(r.spec_match && r.image_match
        ? "Reproducible: regenerated spec and image are identical."
        : "Replay mismatch - investigate.", !r.spec_match);
    } catch (err) { toast(err.message, true); }
  });

  $("eval-this").addEventListener("click", () => {
    $("ev-task").value = String(t.id);
    renderEvalPreview();
    showSection("evaluate");
  });
}

/* ----------------------------------------------------------- evaluate */

async function loadEvalTaskOptions() {
  let tasks = taskCache;
  if (!tasks.length) {
    try { tasks = await api("/api/tasks"); } catch (err) { return; }
    taskCache = tasks;
  }
  const current = $("ev-task").value;
  $("ev-task").innerHTML = tasks.length
    ? tasks.map((t) => `<option value="${t.id}">#${t.id} ${t.category} · ${t.difficulty} · ${esc(t.question)}</option>`).join("")
    : `<option value="">no tasks yet</option>`;
  if (current) $("ev-task").value = current;
  renderEvalPreview();
}

async function renderEvalPreview() {
  const id = $("ev-task").value;
  const box = $("ev-preview");
  if (!id) { box.innerHTML = `<p class="hint">No task selected.</p>`; return; }
  let t;
  try { t = await api(`/api/tasks/${id}`); }
  catch (err) { box.innerHTML = `<p class="hint">${esc(err.message)}</p>`; return; }

  box.innerHTML = `<img src="${t.image_url}" alt="task ${t.id}" />
    <div class="task-q">${esc(t.question)}</div>
    ${optionsHtml(t.options)}
    <div class="hidden-answer">Format: ${esc(t.question_format)} · the answer appears only in the result.</div>`;
}

async function runGeminiEvaluation() {
  const id = $("ev-task").value;
  if (!id) { toast("Select a task first.", true); return; }

  const btn = $("ev-gemini-btn");
  btn.disabled = true;
  btn.textContent = "Asking Gemini…";
  try {
    const ev = await api("/api/evaluations", {
      method: "POST",
      body: JSON.stringify({ task_id: Number(id), model_name: "gemini" })
    });
    $("ev-result").innerHTML = `
      <div class="result-box ${ev.is_correct ? "good" : "bad"}">
        ${verdictOf(ev.is_correct, ev.error_message)}
        <dl>
          <dt>Answered by</dt><dd>gemini (${esc(health?.gemini_model || "gemini-2.5-flash")})</dd>
          <dt>Model response</dt><dd>${ev.model_response ? esc(ev.model_response) : `<span class="hint">${esc(ev.error_message || "no response")}</span>`}</dd>
          <dt>Ground truth</dt><dd><strong>${esc(ev.ground_truth)}</strong></dd>
          <dt>Task</dt><dd>#${ev.task_id} · ${esc(ev.category)} · ${esc(ev.difficulty)} · ${esc(ev.question_format)}</dd>
        </dl>
      </div>`;
    toast(ev.is_correct ? "Gemini answered correctly!" : "Gemini answered incorrectly.");
    loadHealth();
  } catch (err) {
    toast(err.message, true);
    $("ev-result").innerHTML = `
      <div class="result-box bad">
        <span class="verdict err">Gemini Request Failed</span>
        <p style="margin-top:10px; color: var(--bad);">${esc(err.message)}</p>
        <p class="hint">Check that GEMINI_API_KEY is set correctly in your root .env file and that your network can reach the Google Gemini API.</p>
      </div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Ask Gemini & Evaluate";
  }
}

async function runEvaluation() {
  const id = $("ev-task").value;
  const model = $("ev-model").value;
  const payload = { task_id: Number(id), model_name: model };
  if (model === "manual") payload.model_response = $("ev-answer").value;

  const btn = $("ev-btn");
  btn.disabled = true;
  btn.textContent = "Evaluating…";
  try {
    const ev = await api("/api/evaluations", { method: "POST", body: JSON.stringify(payload) });
    $("ev-result").innerHTML = `
      <div class="result-box ${ev.is_correct ? "good" : "bad"}">
        ${verdictOf(ev.is_correct, ev.error_message)}
        <dl>
          <dt>Answered by</dt><dd>${esc(ev.model_name)}${ev.model_name === "mock" ? " (mocked)" : ""}</dd>
          <dt>Model response</dt><dd>${ev.model_response ? esc(ev.model_response) : `<span class="hint">${esc(ev.error_message || "no response")}</span>`}</dd>
          <dt>Ground truth</dt><dd><strong>${esc(ev.ground_truth)}</strong></dd>
          <dt>Task</dt><dd>#${ev.task_id} · ${esc(ev.category)} · ${esc(ev.difficulty)} · ${esc(ev.question_format)}</dd>
        </dl>
      </div>`;
    toast(ev.is_correct ? "Correct." : "Incorrect - see the result panel.");
    loadHealth();
  } catch (err) {
    toast(err.message, true);
    $("ev-result").innerHTML = "";
  } finally {
    btn.disabled = false;
    btn.textContent = "Run evaluation";
  }
}

/* ---------------------------------------------------------- benchmark */

async function runBenchmark() {
  const btn = $("bm-btn");
  const per = Number($("bm-per").value);
  const model = $("bm-model").value;
  btn.disabled = true;
  btn.textContent = "Running…";
  $("bm-result").innerHTML = `<p class="hint">Generating ${per * CATEGORIES} tasks and evaluating them…</p>`;
  try {
    const r = await api("/api/benchmark/run", {
      method: "POST",
      body: JSON.stringify({
        per_category: per,
        difficulty: $("bm-difficulty").value,
        model_name: model,
      }),
    });
    $("bm-result").innerHTML = `
      <div class="result-box ${r.accuracy && r.accuracy > 0.5 ? "good" : ""}">
        <div class="cards" style="margin-bottom:0">
          ${statCard("Generated", r.generated, `${r.requested} requested`, "blue")}
          ${statCard("Evaluated", r.evaluated, `${r.errors} errors`, "purple")}
          ${statCard("Accuracy", pct(r.accuracy), `${r.correct} of ${r.evaluated}`, "ok")}
        </div>
        <div class="list" style="margin-top:14px">
          ${r.results.slice(0, 30).map((row) => `<div class="row" style="cursor:default">
            <span class="badge ${row.is_correct === true ? "ok" : row.is_correct === false ? "bad" : "err"}">
              ${row.is_correct === true ? "correct" : row.is_correct === false ? "wrong" : "error"}</span>
            <div class="grow"><div class="title">#${row.task_id} ${esc(row.category)}</div>
            <div class="sub">${esc(row.question)}</div></div>
            <div class="sub" style="text-align:right">truth: <strong>${esc(row.ground_truth)}</strong><br/>
            got: ${esc(row.model_response ?? row.error_message ?? "–")}</div>
          </div>`).join("")}
        </div>
      </div>`;
    toast(`Benchmark done: ${(r.accuracy * 100).toFixed(1)}% over ${r.evaluated} tasks.`);
    loadHealth();
  } catch (err) {
    $("bm-result").innerHTML = "";
    toast(err.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Run benchmark";
  }
}

/* ---------------------------------------------------------- analytics */

async function loadAnalytics() {
  let an;
  try { an = await api("/api/analytics"); }
  catch (err) { toast(err.message, true); return; }
  const ev = an.evaluations;

  $("an-cards").innerHTML =
    statCard("Tasks", an.tasks.total, "total", "blue") +
    statCard("Evaluations", ev.total, "total rows", "purple") +
    statCard("Accuracy", pct(ev.accuracy), "correct / evaluated", "ok") +
    statCard("Errors", ev.errors, "failed calls");

  $("an-category").innerHTML = barRows(an.by_category);
  $("an-difficulty").innerHTML = barRows(an.by_difficulty);
  $("an-model").innerHTML = barRows(an.by_model);
  $("an-raw").innerHTML = [
    ["tasks.total", an.tasks.total],
    ["evaluations.total", ev.total],
    ["evaluations.correct", ev.correct],
    ["evaluations.incorrect", ev.incorrect],
    ["evaluations.errors", ev.errors],
    ["evaluations.accuracy", ev.accuracy ?? "n/a"],
    ...Object.entries(an.tasks.by_category).map(([k, v]) => [`tasks.by_category.${k}`, v]),
    ...Object.entries(an.tasks.by_difficulty).map(([k, v]) => [`tasks.by_difficulty.${k}`, v]),
  ].map(([k, v]) => `<div class="row" style="cursor:default">
      <div class="grow"><div class="sub">${esc(k)}</div></div><strong>${esc(v)}</strong></div>`).join("");
}

/* ------------------------------------------------------------ history */

async function loadHistory() {
  let rows;
  try { rows = await api("/api/evaluations"); }
  catch (err) { toast(err.message, true); return; }

  $("history-list").innerHTML = rows.length
    ? rows.map((row) => `<div class="row" style="cursor:default">
        <span class="badge ${row.is_correct === true ? "ok" : row.is_correct === false ? "bad" : "err"}">
          ${row.is_correct === true ? "correct" : row.is_correct === false ? "wrong" : "error"}</span>
        <span class="badge cat">${esc(row.model_name)}</span>
        <div class="grow"><div class="title">#${row.task_id} · ${esc(row.question)}</div>
        <div class="sub">truth: ${esc(row.ground_truth)} · got: ${esc(row.model_response ?? row.error_message ?? "–")}</div></div>
        <span class="sub">${row.created_at ? new Date(row.created_at).toLocaleString() : ""}</span>
      </div>`).join("")
    : `<div class="empty">No evaluations yet.</div>`;
}

/* --------------------------------------------------------------- boot */

function bindRange(inputId, labelId, suffix = "") {
  const input = $(inputId);
  const label = $(labelId);
  const sync = () => { label.textContent = `${input.value}${suffix}`; };
  input.addEventListener("input", sync);
  sync();
}

buildCategoryChips();
bindRange("gen-count", "gen-count-val");
bindRange("bm-per", "bm-per-val");

$("gen-btn").addEventListener("click", generateTasks);
$("flt-apply").addEventListener("click", loadTasks);
$("ev-btn").addEventListener("click", runEvaluation);
$("ev-gemini-btn").addEventListener("click", runGeminiEvaluation);
$("bm-btn").addEventListener("click", runBenchmark);
$("ev-task").addEventListener("change", renderEvalPreview);
$("ev-model").addEventListener("change", () => {
  const manual = $("ev-model").value === "manual";
  $("ev-answer-label").style.display = manual ? "flex" : "none";
});

$("ev-answer-label").style.display = "flex";
loadHealth();
loadEvalTaskOptions();
refreshAll();
