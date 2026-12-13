const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const state = {
  page: "assistant",
  sources: [],
  files: [],
  result: null,
  analysis: null,
  activeFile: null,
  question: "",
  selectedSources: new Set(),
  selectedFiles: new Set(),
  running: false,
};
// [sur-titre, titre (HTML, partie en italique dans <em>), sous-titre]
const pages = {
  assistant: [
    "Moteur analytique",
    "Posez une question à <em>vos données</em>",
    "Choisissez vos sources, écrivez en français. Le tableau et les graphiques s’affichent juste en dessous.",
  ],
  sources: [
    "Connexions",
    "Connectez vos <em>sources</em>",
    "Ajoutez vos bases SQLite, MongoDB ou Neo4j et vérifiez leur schéma.",
  ],
  files: [
    "Importation",
    "Importez vos <em>fichiers</em>",
    "CSV, Excel, JSON ou PDF : ils deviennent interrogeables par l’assistant.",
  ],
  visualization: [
    "Exploration",
    "Explorez vos <em>indicateurs</em>",
    "Statistiques descriptives et distributions d’un fichier tabulaire.",
  ],
  system: [
    "État de la plateforme",
    "Santé du <em>système</em>",
    "Vérifiez les services qui alimentent EduData.",
  ],
};
const SUGGESTIONS = [
  ["Moyenne des notes par département", "Compare la moyenne des notes par département."],
  ["Taux de présence par mois", "Montre le taux de présence moyen par mois."],
  ["Top 10 des étudiants", "Quels sont les 10 étudiants qui ont les meilleures notes ?"],
];
const PLAY_ICON =
  '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4.5 2.8v10.4L13 8 4.5 2.8Z" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';
const RUN_LABEL = `${PLAY_ICON}<span>Exécuter l’analyse</span>`;
function esc(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}
function pretty(value) {
  return typeof value === "number"
    ? new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value)
    : String(value ?? "—");
}
function toast(message) {
  const el = $("#toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.classList.remove("show"), 3200);
}
const API_BASE_URL = (
  import.meta.env?.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");
const API_OFFLINE_MESSAGE =
  "Le serveur est injoignable. Vérifiez que le backend est lancé.";
async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch {
    throw new Error(API_OFFLINE_MESSAGE);
  }
  const type = response.headers.get("content-type") || "";
  let body = type.includes("json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    const detail = body?.detail || body?.message || body;
    throw new Error(
      typeof detail === "string" ? detail : `Erreur HTTP ${response.status}`,
    );
  }
  return body;
}
function jsonPost(data) {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
}
function setBusy(button, busy, label) {
  if (!button) return;
  button.disabled = busy;
  if (busy) {
    button.dataset.label ??= button.innerHTML;
    button.innerHTML = '<span class="spinner"></span>' + label;
  } else {
    button.innerHTML = button.dataset.label || label;
    delete button.dataset.label;
  }
}
function setApiStatus(online) {
  const badge = $(".api-status");
  badge.classList.toggle("online", online);
  badge.classList.toggle("offline", !online);
  badge.innerHTML = `<i></i><span>API ${online ? "En ligne" : "Hors ligne"}</span>`;
  $("#api-offline-message").hidden = online;
}
async function checkApiHealth() {
  try {
    await api("/health");
    setApiStatus(true);
  } catch {
    setApiStatus(false);
  }
}
// silent = rafraîchissement périodique : ne reconstruit pas les formulaires en cours de saisie.
async function refreshCollections({ silent = false } = {}) {
  try {
    [state.sources, state.files] = await Promise.all([
      api("/api/sources"),
      api("/api/files"),
    ]);
    setApiStatus(true);
  } catch {
    state.sources = [];
    state.files = [];
    setApiStatus(false);
  }
  pruneSelection();
  if (state.page === "assistant") updateComposer();
  if (silent) return;
  if (state.page === "sources") renderSources();
  if (state.page === "files") renderFiles();
  if (state.page === "visualization") renderVisualization();
}
function navTo(page) {
  if (!pages[page]) return;
  state.page = page;
  $$(".nav-link").forEach((link) =>
    link.classList.toggle("active", link.dataset.page === page),
  );
  const [eyebrow, title, subtitle] = pages[page];
  $("#eyebrow").textContent = eyebrow;
  $("#page-title").innerHTML = title;
  $("#page-subtitle").textContent = subtitle;
  $("#shell").classList.toggle("compact", page !== "assistant");
  $(".orbit").hidden = page !== "assistant";
  $(".nav").classList.remove("open");
  ({
    assistant: renderAssistant,
    sources: renderSources,
    files: renderFiles,
    visualization: renderVisualization,
    system: renderSystem,
  })[page]();
}

/* ---------- Assistant ---------- */

const tabularFiles = () =>
  state.files.filter((f) => !f.filename.toLowerCase().endsWith(".pdf"));

function pruneSelection() {
  const sourceIds = new Set(state.sources.map((s) => s.id));
  const fileIds = new Set(tabularFiles().map((f) => f.id));
  state.selectedSources.forEach((id) => sourceIds.has(id) || state.selectedSources.delete(id));
  state.selectedFiles.forEach((id) => fileIds.has(id) || state.selectedFiles.delete(id));
}

function pickerMarkup(kind) {
  const isSource = kind === "sources";
  const items = isSource ? state.sources : tabularFiles();
  const selected = isSource ? state.selectedSources : state.selectedFiles;
  const list = items.length
    ? items
        .map(
          (item) =>
            `<label class="picker-item"><input type="checkbox" data-kind="${kind}" value="${esc(item.id)}" ${selected.has(item.id) ? "checked" : ""}><span>${esc(isSource ? item.name : item.filename)}<small>${isSource ? esc(item.kind) : `${pretty(item.size_bytes)} octets`}</small></span></label>`,
        )
        .join("")
    : `<p class="picker-empty">${isSource ? "Aucune base enregistrée pour le moment." : "Aucun fichier tabulaire importé."}</p>`;
  return `<div class="picker-title">${isSource ? "Bases de données" : "Fichiers CSV / XLSX"}</div><div class="picker-list">${list}</div><button class="picker-foot" type="button" data-page="${isSource ? "sources" : "files"}">${isSource ? "＋ Ajouter une base" : "＋ Importer un fichier"} →</button>`;
}

function pillMarkup(kind) {
  const isSource = kind === "sources";
  const count = (isSource ? state.selectedSources : state.selectedFiles).size;
  const label = isSource ? "Base de données" : "Fichier CSV / XLSX";
  return `<span class="plus">+</span><span>${label}</span>${count ? `<span class="count">${count}</span>` : ""}`;
}

function statusMarkup() {
  const nSources = state.sources.length,
    nFiles = tabularFiles().length;
  if (!nSources && !nFiles) return "Aucune source connectée pour le moment";
  const selected = state.selectedSources.size + state.selectedFiles.size;
  const available = [
    nSources ? `${nSources} base${nSources > 1 ? "s" : ""}` : "",
    nFiles ? `${nFiles} fichier${nFiles > 1 ? "s" : ""}` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  return selected
    ? `<strong>${selected} source${selected > 1 ? "s" : ""} sélectionnée${selected > 1 ? "s" : ""}</strong> · ${available} disponible${nSources + nFiles > 1 ? "s" : ""}`
    : `${available} disponible${nSources + nFiles > 1 ? "s" : ""} — ajoutez-en une à votre question`;
}

function renderAssistant() {
  const root = $("#page-content");
  root.innerHTML = `<div class="assistant">
    <form class="composer" id="query-form" novalidate>
      <textarea id="question" name="question" maxlength="2000" rows="3" aria-label="Votre question" placeholder="Ex. : Compare la moyenne des notes par département.">${esc(state.question)}</textarea>
      <div class="composer-bar">
        <div class="composer-tools">
          <button class="pill" type="button" data-picker="sources" aria-expanded="false" aria-haspopup="true"></button>
          <button class="pill" type="button" data-picker="files" aria-expanded="false" aria-haspopup="true"></button>
          <div class="picker" id="picker" hidden></div>
        </div>
        <button class="btn-run" type="submit">${RUN_LABEL}</button>
      </div>
    </form>
    <div class="query-error" id="query-error" role="alert"></div>
    <div class="suggestions"><span>Essayez :</span>${SUGGESTIONS.map(([label, q]) => `<button class="suggestion" type="button" data-question="${esc(q)}">${esc(label)}</button>`).join("")}</div>
    <section class="results" id="query-result" aria-live="polite">${state.result ? resultMarkup(state.result) : ""}</section>
    <p class="composer-status" id="composer-status"></p>
  </div>`;
  updateComposer();
  const form = $("#query-form"),
    question = $("#question");
  form.addEventListener("submit", runQuery);
  question.addEventListener("input", () => (state.question = question.value));
  question.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) form.requestSubmit();
  });
  $$("[data-picker]", form).forEach((pill) =>
    pill.addEventListener("click", () => togglePicker(pill.dataset.picker)),
  );
  $("#picker").addEventListener("change", (e) => {
    const box = e.target.closest("input[data-kind]");
    if (!box) return;
    const set = box.dataset.kind === "sources" ? state.selectedSources : state.selectedFiles;
    box.checked ? set.add(box.value) : set.delete(box.value);
    $("#query-error").textContent = "";
    updateComposer({ keepPicker: true });
  });
  $$(".suggestion", root).forEach((chip) =>
    chip.addEventListener("click", () => {
      question.value = state.question = chip.dataset.question;
      question.focus();
    }),
  );
}

// Met à jour pastilles, menu et ligne d'état sans toucher à la question saisie.
function updateComposer({ keepPicker = false } = {}) {
  const form = $("#query-form");
  if (!form) return;
  $$("[data-picker]", form).forEach((pill) => {
    const kind = pill.dataset.picker;
    pill.innerHTML = pillMarkup(kind);
    pill.classList.toggle(
      "has-selection",
      (kind === "sources" ? state.selectedSources : state.selectedFiles).size > 0,
    );
  });
  const picker = $("#picker");
  if (!picker.hidden && !keepPicker) picker.innerHTML = pickerMarkup(picker.dataset.kind);
  $("#composer-status").innerHTML = statusMarkup();
}

function togglePicker(kind) {
  const picker = $("#picker");
  const open = picker.hidden || picker.dataset.kind !== kind;
  closePicker();
  if (!open) return;
  const pill = $(`[data-picker="${kind}"]`);
  picker.dataset.kind = kind;
  picker.innerHTML = pickerMarkup(kind);
  picker.style.left = `${pill.offsetLeft}px`;
  picker.hidden = false;
  pill.setAttribute("aria-expanded", "true");
}

function closePicker() {
  const picker = $("#picker");
  if (!picker) return;
  picker.hidden = true;
  $$("[data-picker]").forEach((p) => p.setAttribute("aria-expanded", "false"));
}

document.addEventListener("click", (e) => {
  if (!e.target.closest(".composer-tools")) closePicker();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closePicker();
});

function makeChart(rows) {
  if (!rows?.length) return "";
  const keys = Object.keys(rows[0] || {}),
    numeric = keys.filter((k) => rows.some((r) => typeof r[k] === "number"));
  if (!numeric.length) return "";
  let dimension = keys.find((k) => !numeric.includes(k));
  if (!dimension && keys.length > 1) dimension = keys[0];
  const measure = numeric.find((k) => k !== dimension) || numeric[0];
  const points = rows
    .slice(0, 12)
    .map((r) => ({
      label: dimension ? String(r[dimension] ?? "—") : String(r[measure] ?? ""),
      value: Number(r[measure]) || 0,
    }));
  const max = Math.max(...points.map((p) => Math.abs(p.value)), 1);
  return `<div class="chart-card"><p class="chart-title">${esc(measure)}${dimension ? " par " + esc(dimension) : ""}</p><div class="bars">${points.map((p) => `<div class="bar-row"><span title="${esc(p.label)}">${esc(p.label.length > 18 ? p.label.slice(0, 18) + "…" : p.label)}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.max(2, (Math.abs(p.value) / max) * 100)}%"></div></div><strong>${esc(pretty(p.value))}</strong></div>`).join("")}</div></div>`;
}
function resultMarkup(result) {
  if (!result.data_executed)
    return `<div class="panel results-panel"><div class="empty-state"><div class="empty-icon">!</div><h2>Analyse non exécutée</h2><p>${esc(result.notice || result.answer || "Aucun résultat exploitable.")}</p>${result.plan ? `<details class="details"><summary>Plan proposé</summary><pre>${esc(JSON.stringify(result.plan, null, 2))}</pre></details>` : ""}</div></div>`;
  const rows = result.rows || [],
    columns = rows.length ? Object.keys(rows[0]) : result.columns || [];
  const table = rows.length
    ? `<div class="table-wrap"><table><thead><tr>${columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows
        .slice(0, 300)
        .map(
          (row) =>
            `<tr>${columns.map((c) => `<td>${esc(pretty(row[c]))}</td>`).join("")}</tr>`,
        )
        .join("")}</tbody></table></div>`
    : '<p class="muted">La requête a réussi, mais aucune ligne ne correspond au résultat.</p>';
  return `<div class="panel results-panel"><div class="result-header"><div><h2>Résultat de l’analyse</h2><p>${pretty(result.row_count ?? rows.length)} ligne(s) calculée(s)</p></div><span class="badge online">✓ Calculé</span></div><div class="success-box">${esc(result.answer || "Données calculées.")}${result.plan_explanation ? `<br><span class="muted">${esc(result.plan_explanation)}</span>` : ""}</div>${table}${makeChart(rows)}${(result.warnings || []).map((w) => `<div class="warning-box">${esc(w)}</div>`).join("")}<details class="details"><summary>Plan d’exécution validé</summary><pre>${esc(JSON.stringify(result.plan || {}, null, 2))}</pre></details><details class="details"><summary>Provenance et jointures</summary><pre>${esc(JSON.stringify(result.provenance || [], null, 2))}</pre></details></div>`;
}
async function runQuery(event) {
  event.preventDefault();
  if (state.running) return;
  const button = $(".btn-run"),
    error = $("#query-error"),
    output = $("#query-result");
  error.textContent = "";
  closePicker();
  const question = $("#question").value.trim(),
    source_ids = [...state.selectedSources],
    file_ids = [...state.selectedFiles];
  if (question.length < 3) {
    error.textContent = "Écrivez votre question (au moins 3 caractères).";
    $("#question").focus();
    return;
  }
  if (!source_ids.length && !file_ids.length) {
    error.textContent = state.sources.length || tabularFiles().length
      ? "Ajoutez au moins une base de données ou un fichier à votre question."
      : "Aucune source disponible : ajoutez une base dans Sources ou importez un fichier.";
    return;
  }
  state.running = true;
  setBusy(button, true, "<span>Analyse en cours…</span>");
  output.innerHTML =
    '<div class="panel results-panel"><div class="empty-state"><div class="loading"><span class="spinner"></span> Découverte des schémas et analyse des données…</div><p class="muted" style="margin-top:14px">Une question complexe peut prendre quelques minutes.</p></div></div>';
  output.scrollIntoView({ behavior: "smooth", block: "nearest" });
  try {
    state.result = await api("/api/query", jsonPost({ question, source_ids, file_ids }));
    output.innerHTML = resultMarkup(state.result);
  } catch (e) {
    output.innerHTML = `<div class="error-box">L’analyse a échoué : ${esc(e.message)}</div>`;
  } finally {
    state.running = false;
    setBusy(button, false, RUN_LABEL);
  }
}
function renderSources() {
  const root = $("#page-content");
  root.innerHTML = `<div class="section-grid"><form class="panel form-panel" id="source-form"><div class="section-heading"><div><h2>Ajouter une source</h2><p>Configurez une connexion à vos données.</p></div></div><label class="field-label" for="source-name">Nom de la source</label><input id="source-name" name="name" required maxlength="100" placeholder="SQLite démonstration"><label class="field-label" for="source-kind">Type de base</label><select id="source-kind" name="kind"><option value="sqlite">SQLite</option><option value="mongodb">MongoDB</option><option value="neo4j">Neo4j</option></select><div id="connection-fields"></div><div class="form-error" id="source-error"></div><button class="btn" style="margin-top:18px" type="submit">＋ Ajouter la source</button></form><section class="panel list-panel"><div class="section-heading"><div><h2>Sources enregistrées</h2><p>Testez la connexion ou consultez le schéma.</p></div><button class="btn btn-secondary" id="refresh-sources">↻ Actualiser</button></div><div id="sources-list">${sourcesMarkup()}</div></section></div>`;
  updateConnectionFields();
  $("#source-kind").addEventListener("change", updateConnectionFields);
  $("#source-form").addEventListener("submit", addSource);
  $("#refresh-sources").addEventListener("click", refreshCollections);
  $("#sources-list").addEventListener("click", sourceAction);
}
function updateConnectionFields() {
  const kind = $("#source-kind")?.value,
    el = $("#connection-fields");
  if (!el) return;
  if (kind === "sqlite")
    el.innerHTML =
      '<label class="field-label" for="sqlite-file">Fichier SQLite (.sqlite, .sqlite3, .db)</label><input id="sqlite-file" name="file" type="file" accept=".sqlite,.sqlite3,.db" required><p class="muted">La base est copiée localement puis interrogée en lecture seule.</p>';
  else {
    const hint =
      kind === "mongodb"
        ? "mongodb://127.0.0.1:27017/edudata_demo"
        : "bolt://utilisateur:mot_de_passe@127.0.0.1:7687";
    el.innerHTML = `<label class="field-label" for="connection">URI de connexion</label><input id="connection" name="connection" type="password" required placeholder="${hint}"><p class="muted">L’URI est stockée localement. Les messages d’erreur masquent les identifiants.</p>`;
  }
}
function sourcesMarkup() {
  if (!state.sources.length)
    return '<div class="empty-state" style="padding:46px 15px"><div class="empty-icon">⌁</div><h2>Aucune source enregistrée</h2><p>Ajoutez une base SQLite, MongoDB ou Neo4j pour commencer.</p></div>';
  return state.sources
    .map(
      (s) =>
        `<article class="source-card" data-source="${esc(s.id)}"><div class="source-card-head"><div><div class="source-name">${esc(s.name)}</div><div class="source-meta">Source de type ${esc(s.kind)}</div></div><span class="badge">${esc(s.kind)}</span></div><div class="card-actions"><button class="btn btn-secondary" data-action="test">Tester la connexion</button><button class="btn btn-secondary" data-action="schema">Découvrir le schéma</button><button class="btn btn-danger" data-action="delete">Supprimer</button></div><div class="source-feedback"></div></article>`,
    )
    .join("");
}
async function addSource(event) {
  event.preventDefault();
  const form = event.currentTarget,
    button = $("button[type=submit]", form),
    error = $("#source-error"),
    kind = $("#source-kind").value;
  error.textContent = "";
  setBusy(button, true, "Enregistrement…");
  try {
    if (kind === "sqlite") {
      const file = $("#sqlite-file").files[0];
      if (!file) throw Error("Choisissez un fichier SQLite.");
      const body = new FormData();
      body.append("name", $("#source-name").value.trim());
      body.append("file", file);
      await api("/api/sources/sqlite-upload", { method: "POST", body });
    } else
      await api(
        "/api/sources",
        jsonPost({
          name: $("#source-name").value.trim(),
          kind,
          connection: $("#connection").value.trim(),
        }),
      );
    toast("Source enregistrée.");
    await refreshCollections();
  } catch (e) {
    error.textContent = e.message;
  } finally {
    setBusy(button, false, "＋ Ajouter la source");
  }
}
async function sourceAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const card = button.closest("[data-source]"),
    id = card.dataset.source,
    action = button.dataset.action,
    feedback = $(".source-feedback", card);
  feedback.innerHTML = "";
  setBusy(button, true, "En cours…");
  try {
    if (action === "test") {
      const r = await api(`/api/sources/${encodeURIComponent(id)}/test`, {
        method: "POST",
      });
      feedback.innerHTML = `<div class="${r.ok ? "success-box" : "error-box"}" style="margin:12px 0 0">${esc(r.message)}</div>`;
    } else if (action === "schema") {
      const r = await api(`/api/sources/${encodeURIComponent(id)}/schema`);
      feedback.innerHTML = `<pre class="schema-box">${esc(JSON.stringify(r, null, 2))}</pre>`;
    } else if (action === "delete") {
      if (!confirm("Supprimer cette source enregistrée ?")) return;
      await api(`/api/sources/${encodeURIComponent(id)}`, { method: "DELETE" });
      toast("Source supprimée.");
      await refreshCollections();
    }
  } catch (e) {
    feedback.innerHTML = `<div class="error-box" style="margin-top:12px">${esc(e.message)}</div>`;
  } finally {
    setBusy(button, false, "En cours…");
  }
}
function renderFiles() {
  const root = $("#page-content");
  root.innerHTML = `<div class="section-grid"><section class="panel form-panel"><div class="section-heading"><div><h2>Importer un fichier</h2><p>Ajoutez un tableau ou un document à vos sources.</p></div></div><form id="upload-form"><div class="drop-zone"><p>Choisissez un fichier à importer</p><small>CSV · Excel (.xlsx, .xls) · JSON · PDF — taille maximale configurée sur le serveur</small><input id="upload-file" type="file" accept=".csv,.xlsx,.xls,.json,.pdf" required></div><div class="form-error" id="upload-error"></div><button class="btn" style="margin-top:14px" type="submit">↑ Importer le fichier</button></form></section><section class="panel list-panel"><div class="section-heading"><div><h2>Fichiers importés</h2><p>${state.files.length} fichier(s) disponible(s)</p></div><button class="btn btn-secondary" id="refresh-files">↻ Actualiser</button></div><div class="file-list">${filesMarkup()}</div></section></div>`;
  $("#upload-form").addEventListener("submit", uploadFile);
  $("#refresh-files").addEventListener("click", refreshCollections);
  root.onclick = fileAction;
}
function filesMarkup() {
  if (!state.files.length)
    return '<div class="empty-state" style="padding:40px 15px"><div class="empty-icon">↥</div><h2>Aucun fichier importé</h2><p>Les fichiers CSV, Excel, JSON et PDF apparaîtront ici.</p></div>';
  return state.files
    .map(
      (f) =>
        `<article class="file-card" data-file="${esc(f.id)}"><div class="file-card-head"><div><div class="source-name">${esc(f.filename)}</div><div class="source-meta">${pretty(f.size_bytes)} octets · ${esc(f.id.slice(0, 12))}…</div></div><span class="file-type">${esc(f.filename.split(".").pop())}</span></div>${!f.filename.toLowerCase().endsWith(".pdf") ? '<div class="card-actions"><button class="btn btn-secondary" data-action="analyze">Calculer les statistiques</button><button class="btn btn-secondary" data-action="schema">Voir le schéma</button></div>' : ""}<div class="file-feedback"></div></article>`,
    )
    .join("");
}
async function uploadFile(event) {
  event.preventDefault();
  const button = $("button[type=submit]", event.currentTarget),
    error = $("#upload-error"),
    file = $("#upload-file").files[0];
  error.textContent = "";
  if (!file) return;
  const body = new FormData();
  body.append("file", file);
  setBusy(button, true, "Importation…");
  try {
    const r = await api("/api/files/upload", { method: "POST", body });
    toast(`Fichier importé : ${r.filename}`);
    await refreshCollections();
  } catch (e) {
    error.textContent = e.message;
  } finally {
    setBusy(button, false, "↑ Importer le fichier");
  }
}
async function fileAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const card = button.closest("[data-file]"),
    id = card.dataset.file,
    feedback = $(".file-feedback", card);
  feedback.innerHTML = "";
  setBusy(button, true, "Lecture…");
  try {
    if (button.dataset.action === "analyze") {
      const r = await api(`/api/files/${encodeURIComponent(id)}/analyze`, {
        method: "POST",
      });
      state.analysis = r.analysis;
      state.activeFile = id;
      feedback.innerHTML = `<div class="success-box" style="margin-top:12px">${pretty(r.analysis.rows)} lignes · ${pretty(r.analysis.columns_count)} colonnes analysées. Ouvrez l’onglet Visualisation pour explorer les résultats.</div>`;
    } else {
      const r = await api(`/api/files/${encodeURIComponent(id)}/schema`);
      feedback.innerHTML = `<pre class="schema-box">${esc(JSON.stringify(r, null, 2))}</pre>`;
    }
  } catch (e) {
    feedback.innerHTML = `<div class="error-box" style="margin-top:12px">${esc(e.message)}</div>`;
  } finally {
    setBusy(button, false, "Lecture…");
  }
}
function renderVisualization() {
  const root = $("#page-content"),
    files = state.files.filter(
      (f) => !f.filename.toLowerCase().endsWith(".pdf"),
    );
  root.innerHTML = `<section class="panel form-panel"><div class="section-heading"><div><h2>Analyse descriptive</h2><p>Calculez les statistiques et distributions d’un fichier tabulaire.</p></div></div><div class="form-grid"><div class="wide"><label class="field-label" for="viz-file">Fichier à analyser</label><select id="viz-file">${files.length ? files.map((f) => `<option value="${esc(f.id)}" ${state.activeFile === f.id ? "selected" : ""}>${esc(f.filename)}</option>`).join("") : '<option value="">Aucun fichier tabulaire importé</option>'}</select></div></div><button class="btn" id="analyze-selected" ${files.length ? "" : "disabled"} style="margin-top:15px">▥ Calculer les statistiques</button></section><div id="analysis-output">${state.analysis ? analysisMarkup(state.analysis) : '<section class="panel results-panel" style="min-height:300px;margin-top:18px"><div class="empty-state"><div class="empty-icon">▥</div><h2>Aucune analyse affichée</h2><p>Sélectionnez un fichier et calculez ses statistiques descriptives.</p></div></section>'}</div>`;
  $("#analyze-selected").addEventListener("click", analyzeSelected);
}
function analysisMarkup(a) {
  const stats = Object.entries(a.numeric_statistics || {});
  const categories = Object.entries(a.categorical_distributions || {});
  const metrics = Object.entries(a.educational_metrics || {});
  return `<div class="stats-grid"><div class="stat-card"><small>Lignes</small><strong>${pretty(a.rows)}</strong></div><div class="stat-card"><small>Colonnes</small><strong>${pretty(a.columns_count)}</strong></div><div class="stat-card"><small>Doublons</small><strong>${pretty(a.duplicate_rows)}</strong></div><div class="stat-card"><small>Mesures numériques</small><strong>${pretty(stats.length)}</strong></div></div>${metrics.length ? `<section class="panel form-panel"><h2 class="panel-title">Indicateurs éducatifs</h2><div class="metric-grid">${metrics.map(([name, m]) => `<div class="metric-card"><small>${esc(m.label || name)}</small><strong>${m.mean == null ? "—" : esc(pretty(m.mean))}</strong><small>${pretty(m.valid_count)} valeurs valides · ${pretty(m.invalid_count)} hors plage</small></div>`).join("")}</div></section>` : ""}${stats
    .map(
      ([name, s]) =>
        `<section class="panel form-panel" style="margin-top:14px"><div class="section-heading"><div><h2>${esc(name)}</h2><p>Moyenne, médiane et étendue</p></div></div><div class="stats-grid">${[
          ["Moyenne", s.mean],
          ["Médiane", s.median],
          ["Minimum", s.min],
          ["Maximum", s.max],
        ]
          .map(
            ([label, val]) =>
              `<div class="stat-card"><small>${label}</small><strong>${esc(pretty(val))}</strong></div>`,
          )
          .join("")}</div></section>`,
    )
    .join("")}${
    categories.length
      ? `<section class="panel form-panel" style="margin-top:14px"><h2 class="panel-title">Distributions catégorielles</h2>${categories
          .map(([name, values]) => {
            const entries = Object.entries(values),
              max = Math.max(...entries.map(([, v]) => v), 1);
            return `<div class="chart-card"><p class="chart-title">${esc(name)}</p><div class="bars">${entries
              .slice(0, 12)
              .map(
                ([label, value]) =>
                  `<div class="bar-row"><span>${esc(label)}</span><div class="bar-track"><div class="bar-fill" style="width:${(value / max) * 100}%"></div></div><strong>${pretty(value)}</strong></div>`,
              )
              .join("")}</div></div>`;
          })
          .join("")}</section>`
      : ""
  }${(a.warnings || []).length ? `<section class="panel form-panel" style="margin-top:14px"><h2 class="panel-title">À vérifier</h2>${a.warnings.map((w) => `<div class="warning-box">${esc(w)}</div>`).join("")}</section>` : ""}`;
}
async function analyzeSelected() {
  const id = $("#viz-file").value;
  if (!id) return;
  const button = $("#analyze-selected");
  setBusy(button, true, "Calcul en cours…");
  try {
    const r = await api(`/api/files/${encodeURIComponent(id)}/analyze`, {
      method: "POST",
    });
    state.analysis = r.analysis;
    state.activeFile = id;
    $("#analysis-output").innerHTML = analysisMarkup(state.analysis);
  } catch (e) {
    $("#analysis-output").innerHTML =
      `<div class="error-box" style="margin-top:16px">${esc(e.message)}</div>`;
  } finally {
    setBusy(button, false, "▥ Calculer les statistiques");
  }
}
async function renderSystem() {
  const root = $("#page-content");
  root.innerHTML =
    '<div class="loading"><span class="spinner"></span> Vérification des services…</div>';
  try {
    const [health, model] = await Promise.all([
      api("/health"),
      api("/api/models/status"),
    ]);
    root.innerHTML = `<div class="system-grid"><section class="system-card"><h2>API EduData</h2><div class="system-value" style="color:var(--ok)">En ligne</div><div class="system-copy">${esc(health.app || "EduData Intelligence")}<br>Version ${esc(health.version || "0.1.0")} · API REST opérationnelle</div></section><section class="system-card"><h2>Moteur de planification IA</h2><div class="system-value" style="color:${model.available ? "var(--ok)" : "var(--warn)"}">${model.available ? "Disponible" : "Indisponible"}</div><div class="system-copy">${esc(model.message || model.error || `Modèle ${model.model || "Ollama"}`)}<br>${model.base_url ? `Endpoint : ${esc(model.base_url)}` : ""}</div></section><section class="system-card"><h2>Sources enregistrées</h2><div class="system-value">${pretty(state.sources.length)}</div><div class="system-copy">Bases de données connectées ou prêtes à être testées.</div></section><section class="system-card"><h2>Fichiers importés</h2><div class="system-value">${pretty(state.files.length)}</div><div class="system-copy">Fichiers tabulaires et documents disponibles dans l’application.</div></section></div><div style="margin-top:16px"><button class="btn btn-secondary" id="system-refresh">↻ Actualiser l’état</button></div>`;
    $("#system-refresh").addEventListener("click", () => {
      refreshCollections();
      renderSystem();
    });
  } catch (e) {
    root.innerHTML = `<div class="error-box">Impossible de lire l’état du système : ${esc(e.message)}</div>`;
  }
}
document.addEventListener("click", (event) => {
  const link = event.target.closest("[data-page]");
  if (link) navTo(link.dataset.page);
});
$(".mobile-menu").addEventListener("click", () =>
  $(".nav").classList.toggle("open"),
);
history.scrollRestoration = "manual";
window.scrollTo({ top: 0, left: 0, behavior: "instant" });
navTo("assistant");
checkApiHealth();
refreshCollections();
setInterval(checkApiHealth, 5000);
setInterval(() => refreshCollections({ silent: true }), 45000);
