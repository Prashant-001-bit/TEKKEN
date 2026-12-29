const state = { programmes: [], reconResults: [], findings: [], evidence: [], assessments: [], researchSessions: [], captures: [], analysisRuns: [], tools: [], toolRuns: [], activeScanJob: null };
let chatConversationId = null;

const $ = (id) => document.getElementById(id);

function showFeedback(message = "") {
  $("feedback").textContent = message;
}

function formatApiError(detail, fallback = "Request failed") {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      if (typeof item === "string") return item;
      const location = Array.isArray(item?.loc) ? item.loc.filter((part) => part !== "body").join(".") : "";
      return location ? `${location}: ${item?.msg || "Invalid value"}` : (item?.msg || JSON.stringify(item));
    }).join("; ");
  }
  if (detail && typeof detail === "object") return detail.message || detail.msg || JSON.stringify(detail);
  return fallback;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
  })[character]);
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(`${value.replace(" ", "T")}Z`);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function renderSidebarProgrammes(programmes) {
  const list = $("sidebar-programme-list");
  if (!list) return;
  if (!programmes.length) {
    list.innerHTML = '<span class="sidebar-empty">No programmes yet</span>';
    return;
  }
  list.innerHTML = programmes.slice(0, 7).map((programme) => `
    <button class="sidebar-programme" type="button" data-programme-id="${programme.id}" title="Open ${escapeHtml(programme.name)}">
      <span class="status-dot"></span><span>${escapeHtml(programme.name)}</span>
    </button>`).join("");
  list.querySelectorAll(".sidebar-programme").forEach((button) => button.addEventListener("click", () => {
    const programmeId = String(button.dataset.programmeId);
    const chatProgramme = $("chat-programme");
    if (chatProgramme) {
      chatProgramme.value = programmeId;
      chatProgramme.dispatchEvent(new Event("change"));
    }
    $("assistant-chat")?.scrollIntoView({ behavior: "smooth", block: "start" });
    $("chat-input")?.focus();
  }));
}

function renderToolProgrammes(programmes) {
  const select = $("tool-programme");
  if (!select) return;
  const current = select.value;
  select.innerHTML = '<option value="">Choose programme</option>' + programmes.map((programme) => `<option value="${programme.id}">${escapeHtml(programme.name)}</option>`).join("");
  select.value = programmes.some((programme) => String(programme.id) === current) ? current : "";
}

function toolStatusLabel(status) {
  return ({ ready: "Ready", built_in: "Built in", import_only: "Import only", not_installed: "Not installed", manual_only: "Manual only" })[status] || status;
}

function renderTools(tools) {
  state.tools = tools;
  const selector = $("tool-selector");
  const current = selector?.value || "";
  if (selector) {
    selector.innerHTML = '<option value="">Choose tool</option>' + tools.map((tool) => `<option value="${escapeHtml(tool.id)}">${escapeHtml(tool.name)} · ${escapeHtml(toolStatusLabel(tool.status))}</option>`).join("");
    selector.value = tools.some((tool) => tool.id === current) ? current : "";
  }
  const grid = $("tool-grid");
  if (!grid) return;
  grid.innerHTML = tools.map((tool) => `
    <article class="tool-card ${escapeHtml(tool.status)}">
      <div class="tool-card-heading"><div><span class="tool-category">${escapeHtml(tool.category)}</span><h3>${escapeHtml(tool.name)}</h3></div><span class="tool-status ${escapeHtml(tool.status)}">${escapeHtml(toolStatusLabel(tool.status))}</span></div>
      <p>${escapeHtml(tool.description)}</p>
      <div class="tool-card-footer"><span class="tool-risk risk-${escapeHtml(tool.risk)}">${escapeHtml(tool.risk)} risk</span><button class="button secondary tool-select-button" data-tool-id="${escapeHtml(tool.id)}">Use tool</button></div>
    </article>`).join("");
  grid.querySelectorAll(".tool-select-button").forEach((button) => button.addEventListener("click", () => selectTool(button.dataset.toolId)));
  if (selector?.value) selectTool(selector.value);
}

function selectTool(toolId) {
  const selector = $("tool-selector");
  if (selector) selector.value = toolId;
  const tool = state.tools.find((item) => item.id === toolId);
  const button = $("run-tool-button");
  if (button) button.textContent = tool?.id === "baseline_http" ? "Create baseline plan" : "Run selected tool";
  const preview = $("tool-command-preview");
  if (preview && tool) preview.textContent = `${tool.command_hint}\n\n${tool.safety_note}`;
}

function renderToolRuns(runs) {
  state.toolRuns = runs;
  const rows = $("tool-run-rows");
  if (!rows) return;
  if (!runs.length) {
    rows.innerHTML = '<tr><td colspan="5" class="empty-state">No tool runs recorded yet.</td></tr>';
    return;
  }
  rows.innerHTML = runs.slice(0, 25).map((run) => `
    <tr><td>${escapeHtml(run.tool_id)}</td><td>${escapeHtml(run.asset)}</td><td><span class="badge ${run.status === "completed" ? "active" : "archived"}">${escapeHtml(run.status)}</span></td><td><div class="policy" title="${escapeHtml(run.command)}">${escapeHtml(run.command)}</div></td><td>${formatDate(run.created_at)}</td></tr>`).join("");
}

async function loadTools() {
  const response = await fetch("/toolbox/tools");
  if (!response.ok) throw new Error("Unable to load toolbox status");
  renderTools(await response.json());
}

async function loadToolRuns() {
  const response = await fetch("/toolbox/runs");
  if (!response.ok) throw new Error("Unable to load toolbox history");
  renderToolRuns(await response.json());
}

function toolboxInputs() {
  const toolId = $("tool-selector").value;
  const programmeId = Number($("tool-programme").value);
  const asset = $("tool-asset").value.trim();
  if (!toolId || !programmeId || !asset) throw new Error("Choose a tool, programme, and approved asset first.");
  return { toolId, programmeId, asset };
}

async function previewToolCommand() {
  const { toolId, programmeId, asset } = toolboxInputs();
  const response = await fetch("/toolbox/commands", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tool_id: toolId, programme_id: programmeId, asset }) });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to preview tool command"));
  }
  const command = await response.json();
  $("tool-command-preview").textContent = `${command.command}\n\n${command.safety_note}`;
  $("toolbox-feedback").textContent = "Command preview generated. Review the scope and approval checkbox before running.";
}

async function runBaselineTool(programmeId, asset) {
  if (!$("tool-approval").checked) throw new Error("Tick the approval checkbox before creating or running a baseline job.");
  const current = state.activeScanJob;
  if (!current || current.programme_id !== programmeId || current.asset !== asset || ["completed", "failed", "cancelled"].includes(current.status)) {
    const response = await fetch("/scan-jobs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ programme_id: programmeId, asset, notes: "Created from the scope-gated research toolbox." }) });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(formatApiError(error.detail, "Unable to create baseline plan"));
    }
    state.activeScanJob = await response.json();
    $("run-tool-button").textContent = "Approve baseline plan";
    $("toolbox-feedback").textContent = `Baseline plan #${state.activeScanJob.id} created. Click again to approve it.`;
    return;
  }
  if (current.status === "planned") {
    const response = await fetch(`/scan-jobs/${current.id}/approve`, { method: "POST" });
    if (!response.ok) throw new Error("Unable to approve baseline plan");
    state.activeScanJob = await response.json();
    $("run-tool-button").textContent = "Run approved baseline";
    $("toolbox-feedback").textContent = `Baseline plan #${current.id} approved. Click again to execute the one-request check.`;
    return;
  }
  if (current.status === "approved") {
    const response = await fetch(`/scan-jobs/${current.id}/run`, { method: "POST" });
    if (!response.ok) throw new Error("Unable to run approved baseline");
    state.activeScanJob = await response.json();
    $("tool-command-preview").textContent = state.activeScanJob.result || "Baseline completed without a response summary.";
    $("run-tool-button").textContent = "Create baseline plan";
    $("toolbox-feedback").textContent = `Baseline plan #${current.id} finished with status: ${state.activeScanJob.status}.`;
  }
}

async function runSelectedTool() {
  const { toolId, programmeId, asset } = toolboxInputs();
  if (toolId === "baseline_http") {
    await runBaselineTool(programmeId, asset);
    return;
  }
  if (!$("tool-approval").checked) throw new Error("Tick the approval checkbox before running a tool.");
  const response = await fetch("/toolbox/runs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tool_id: toolId, programme_id: programmeId, asset, human_approved: true }) });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to run selected tool"));
  }
  const result = await response.json();
  await loadToolRuns();
  $("tool-command-preview").textContent = `${result.command}\n\n${result.output}`;
  $("toolbox-feedback").textContent = `Tool run finished with status: ${result.status}. Review the output before creating any finding.`;
}

function render(programmes) {
  state.programmes = programmes;
  renderSidebarProgrammes(programmes);
  renderToolProgrammes(programmes);
  $("total-programmes").textContent = programmes.length;
  $("active-programmes").textContent = programmes.filter((programme) => programme.status === "active").length;
  $("scoped-assets").textContent = programmes.reduce((total, programme) => total + programme.allowed_assets.length, 0);
  const chatProgramme = $("chat-programme");
  if (chatProgramme) {
    const current = chatProgramme.value;
    chatProgramme.innerHTML = '<option value="">All programmes</option>' + programmes.map((programme) => `<option value="${programme.id}">${escapeHtml(programme.name)}</option>`).join("");
    chatProgramme.value = programmes.some((programme) => String(programme.id) === current) ? current : "";
  }
  const analysisProgramme = $("research-analysis-programme");
  if (analysisProgramme) {
    const current = analysisProgramme.value;
    analysisProgramme.innerHTML = '<option value="">Choose programme</option>' + programmes.map((programme) => '<option value="' + programme.id + '">' + escapeHtml(programme.name) + '</option>').join("");
    analysisProgramme.value = programmes.some((programme) => String(programme.id) === current) ? current : "";
  }

  const rows = $("programme-rows");
  if (!programmes.length) {
    rows.innerHTML = '<tr><td colspan="7" class="empty-state">No programmes match this view.</td></tr>';
    return;
  }

  rows.innerHTML = programmes.map((programme) => `
    <tr>
      <td>${escapeHtml(programme.name)}<span class="programme-meta">${escapeHtml(programme.id ? `Programme #${programme.id}` : "")}</span></td>
      <td>${escapeHtml(programme.platform)}</td>
      <td><span class="asset-count">${programme.allowed_assets.length}</span> allowed · ${programme.excluded_assets.length} excluded</td>
      <td><div class="policy" title="${escapeHtml(programme.automation_rules)}">${escapeHtml(programme.automation_rules || "No custom policy")}</div></td>
      <td><span class="badge ${escapeHtml(programme.status)}">${escapeHtml(programme.status)}</span></td>
      <td>${formatDate(programme.updated_at)}</td>
      <td><div class="row-actions"><a class="icon-button" href="/reports/programmes/${programme.id}" target="_blank" title="Open programme report">▤</a><button class="icon-button edit-button" data-id="${programme.id}" title="Edit programme">✎</button><button class="icon-button delete-button" data-id="${programme.id}" title="Delete programme">×</button></div></td>
    </tr>`).join("");

  document.querySelectorAll(".edit-button").forEach((button) => button.addEventListener("click", () => openEditor(Number(button.dataset.id))));
  document.querySelectorAll(".delete-button").forEach((button) => button.addEventListener("click", () => removeProgramme(Number(button.dataset.id))));
}

function renderRecon(results) {
  state.reconResults = results;
  const rows = $("recon-rows");
  if (!results.length) {
    rows.innerHTML = '<tr><td colspan="7" class="empty-state">No reconnaissance results recorded yet.</td></tr>';
    return;
  }
  rows.innerHTML = results.map((result) => `
    <tr>
      <td>${escapeHtml(result.asset)}</td>
      <td>${escapeHtml(result.result_type)}</td>
      <td><div class="policy" title="${escapeHtml(result.value)}">${escapeHtml(result.value)}</div></td>
      <td>${escapeHtml(result.source)}</td>
      <td><span class="badge ${escapeHtml(result.confidence)}">${escapeHtml(result.confidence)}</span></td>
      <td><span class="badge ${result.review_status === "reviewed" ? "active" : result.review_status === "rejected" ? "archived" : "paused"}">${escapeHtml(result.review_status)}</span></td>
      <td><div class="row-actions">${result.review_status === "new" ? `<button class="icon-button review-recon-button" data-id="${result.id}" title="Mark reviewed">✓</button>` : ""}<button class="icon-button delete-recon-button" data-id="${result.id}" title="Delete result">×</button></div></td>
    </tr>`).join("");
  document.querySelectorAll(".review-recon-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => reviewRecon(Number(button.dataset.id)))));
  document.querySelectorAll(".delete-recon-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => removeRecon(Number(button.dataset.id)))));
}

function renderCaptures(captures) {
  state.captures = captures;
  const rows = $("capture-rows");
  if (!captures.length) {
    rows.innerHTML = '<tr><td colspan="6" class="empty-state">No Burp captures imported yet.</td></tr>';
    return;
  }
  rows.innerHTML = captures.map((capture) => '<tr><td>' + escapeHtml(capture.asset) + '</td><td><strong>' + escapeHtml(capture.method) + '</strong><span class="programme-meta">' + escapeHtml(capture.url) + '</span></td><td>' + capture.status_code + '</td><td><span class="badge ' + (capture.review_status === "reviewed" ? "active" : capture.review_status === "rejected" ? "archived" : "paused") + '">' + escapeHtml(capture.review_status) + '</span></td><td>' + formatDate(capture.created_at) + '</td><td><button class="button secondary analyze-capture-button" data-id="' + capture.id + '">Analyze</button></td></tr>').join("");
  document.querySelectorAll(".analyze-capture-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => analyzeCapture(Number(button.dataset.id)))));
}

function renderFindings(findings) {
  state.findings = findings;
  const rows = $("finding-rows");
  if (!findings.length) {
    rows.innerHTML = '<tr><td colspan="6" class="empty-state">No findings recorded yet.</td></tr>';
    return;
  }
  rows.innerHTML = findings.map((finding) => `
    <tr><td>${escapeHtml(finding.title)}<span class="programme-meta">${escapeHtml(finding.vulnerability_type)}</span></td><td>${escapeHtml(finding.asset)}</td><td><span class="badge ${escapeHtml(finding.severity)}">${escapeHtml(finding.severity)}</span></td><td><span class="badge ${escapeHtml(finding.confidence)}">${escapeHtml(finding.confidence)}</span></td><td><span class="badge ${escapeHtml(finding.status)}">${escapeHtml(finding.status)}</span></td><td><div class="row-actions">${finding.evidence.startsWith("Imported Burp capture #") ? `<button class="icon-button promote-evidence-button" data-id="${finding.id}" title="Attach candidate evidence">⇩</button>` : ""}<button class="icon-button triage-finding-button" data-id="${finding.id}" title="Move to triage">✓</button><a class="icon-button" href="/reports/findings/${finding.id}/markdown" target="_blank" title="Download report">▤</a></div></td></tr>`).join("");
  document.querySelectorAll(".triage-finding-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => triageFinding(Number(button.dataset.id)))));
  document.querySelectorAll(".promote-evidence-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => promoteCandidateEvidence(Number(button.dataset.id)))));
}

async function promoteCandidateEvidence(id) {
  const response = await fetch("/findings/" + id + "/promote-candidate-evidence", { method: "POST" });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to attach candidate evidence"));
  }
  await loadEvidence();
  showFindingFeedback("Candidate evidence attached as unreviewed evidence. Validate it manually.");
}

function renderEvidence(evidence) {
  state.evidence = evidence;
  const rows = $("evidence-rows");
  if (!evidence.length) { rows.innerHTML = '<tr><td colspan="5" class="empty-state">No evidence recorded yet.</td></tr>'; return; }
  rows.innerHTML = evidence.map((item) => `<tr><td>${escapeHtml(item.title)}</td><td>#${item.finding_id}</td><td>${escapeHtml(item.kind)}</td><td><span class="badge ${escapeHtml(item.status)}">${escapeHtml(item.status)}</span></td><td><div class="row-actions">${item.status === "unreviewed" ? `<button class="icon-button validate-evidence-button" data-id="${item.id}" title="Validate evidence">✓</button>` : ""}</div></td></tr>`).join("");
  document.querySelectorAll(".validate-evidence-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => validateEvidence(Number(button.dataset.id)))));
}

function renderAssessments(assessments) {
  state.assessments = assessments;
  const rows = $("severity-rows");
  if (!assessments.length) { rows.innerHTML = '<tr><td colspan="5" class="empty-state">No severity assessments recorded yet.</td></tr>'; return; }
  rows.innerHTML = assessments.map((item) => `<tr><td>#${item.finding_id}</td><td><span class="badge ${escapeHtml(item.suggested_severity)}">${escapeHtml(item.suggested_severity)}</span></td><td><div class="policy" title="${escapeHtml(item.rationale)}">${escapeHtml(item.rationale)}</div></td><td><span class="badge ${escapeHtml(item.decision)}">${escapeHtml(item.decision)}</span></td><td>${item.decision === "pending" ? `<button class="icon-button accept-assessment-button" data-id="${item.id}" title="Accept suggestion">✓</button>` : ""}</td></tr>`).join("");
  document.querySelectorAll(".accept-assessment-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => acceptAssessment(Number(button.dataset.id)))));
}

function renderResearch(sessions) {
  state.researchSessions = sessions;
  const rows = $("research-rows");
  if (!sessions.length) {
    rows.innerHTML = '<tr><td colspan="6" class="empty-state">No research sessions created yet.</td></tr>';
    return;
  }
  rows.innerHTML = sessions.map((session) => {
    const programme = state.programmes.find((item) => item.id === session.programme_id);
    const taskCount = session.task_count || 0;
    const completed = session.completed_tasks || 0;
    return '<tr><td>' + escapeHtml(session.name) + '<span class="programme-meta">' + escapeHtml(session.asset || "Programme-wide") + '</span></td><td>' + escapeHtml(programme?.name || ("Programme #" + session.programme_id)) + '</td><td><div class="policy" title="' + escapeHtml(session.objective) + '">' + escapeHtml(session.objective) + '</div></td><td><span class="badge ' + escapeHtml(session.status) + '">' + escapeHtml(session.status) + '</span></td><td>' + completed + '/' + taskCount + '</td><td><div class="row-actions"><button class="icon-button research-tasks-button" data-id="' + session.id + '" title="View tasks">☷</button>' + (session.status === "planned" ? '<button class="icon-button research-status-button" data-id="' + session.id + '" data-status="active" title="Start session">▶</button>' : session.status === "active" ? '<button class="icon-button research-status-button" data-id="' + session.id + '" data-status="completed" title="Complete session">✓</button>' : "") + '</div></td></tr>';
  }).join("");
  document.querySelectorAll(".research-tasks-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => openResearchTasks(Number(button.dataset.id)))));
  document.querySelectorAll(".research-status-button").forEach((button) => button.addEventListener("click", () => safeLoad(() => updateResearchStatus(Number(button.dataset.id), button.dataset.status))));
}

async function loadProgrammes() {
  const query = new URLSearchParams();
  const search = $("search-input").value.trim();
  const status = $("status-filter").value;
  if (search) query.set("search", search);
  if (status) query.set("status", status);
  const response = await fetch(`/programmes?${query}`);
  if (!response.ok) throw new Error("Unable to load programmes");
  render(await response.json());
  await loadReconResults();
  await loadCaptures();
  await loadFindings();
  await loadEvidence();
  await loadAssessments();
  await loadResearch();
  await loadAnalysisRuns();
  await loadTools();
  await loadToolRuns();
  await loadChatHistory();
}

async function loadReconResults() {
  const response = await fetch("/recon-results");
  if (!response.ok) throw new Error("Unable to load reconnaissance results");
  renderRecon(await response.json());
}

async function loadCaptures() {
  const response = await fetch("/integrations/burp/captures");
  if (!response.ok) throw new Error("Unable to load Burp captures");
  renderCaptures(await response.json());
}

async function loadFindings() {
  const response = await fetch("/findings");
  if (!response.ok) throw new Error("Unable to load findings");
  renderFindings(await response.json());
}

async function loadEvidence() {
  const response = await fetch("/evidence");
  if (!response.ok) throw new Error("Unable to load evidence");
  renderEvidence(await response.json());
}

async function loadAssessments() {
  const response = await fetch("/severity-assessments");
  if (!response.ok) throw new Error("Unable to load severity assessments");
  renderAssessments(await response.json());
}

async function loadResearch() {
  const response = await fetch("/research-sessions");
  if (!response.ok) throw new Error("Unable to load research sessions");
  const sessions = await response.json();
  const enriched = await Promise.all(sessions.map(async (session) => {
    const taskResponse = await fetch("/research-sessions/" + session.id + "/tasks");
    const tasks = taskResponse.ok ? await taskResponse.json() : [];
    return { ...session, task_count: tasks.length, completed_tasks: tasks.filter((task) => task.status === "done").length };
  }));
  renderResearch(enriched);
}

function renderAnalysisRuns(runs) {
  state.analysisRuns = runs;
  const rows = $("analysis-run-rows");
  if (!runs.length) {
    rows.innerHTML = '<tr><td colspan="6" class="empty-state">No analysis runs recorded yet.</td></tr>';
    return;
  }
  rows.innerHTML = runs.map((run) => {
    const programme = state.programmes.find((item) => item.id === run.programme_id);
    return '<tr><td>' + escapeHtml(programme?.name || ("Programme #" + run.programme_id)) + '</td><td>' + (run.capture_id ? 'Single capture' : 'Programme batch') + '</td><td>' + (run.capture_id ? '#' + run.capture_id : '—') + '</td><td>' + run.candidates_created + '</td><td><span class="badge ' + escapeHtml(run.status) + '">' + escapeHtml(run.status) + '</span></td><td>' + formatDate(run.created_at) + '</td></tr>';
  }).join("");
}

async function loadAnalysisRuns() {
  const response = await fetch("/analysis/runs");
  if (!response.ok) throw new Error("Unable to load analysis history");
  renderAnalysisRuns(await response.json());
}

function resetChatMessages(message = "Give me a question, programme, or scope/link context. I’ll use stored project data and clearly separate supplied context from verified evidence.") {
  $("chat-messages").innerHTML = '<div class="chat-message assistant"><strong>BugBounty AI</strong><p>' + escapeHtml(message) + '</p></div>';
}

async function loadChatHistory() {
  const programmeId = $("chat-programme").value;
  const query = programmeId ? "?programme_id=" + programmeId : "";
  const response = await fetch("/assistant/conversations" + query);
  if (!response.ok) throw new Error("Unable to load conversation history");
  const conversations = await response.json();
  const history = $("chat-history");
  const current = String(chatConversationId || "");
  history.innerHTML = '<option value="">New conversation</option>' + conversations.map((conversation) => '<option value="' + conversation.id + '">' + escapeHtml(conversation.title) + ' · ' + escapeHtml(formatDate(conversation.updated_at)) + '</option>').join("");
  history.value = conversations.some((conversation) => String(conversation.id) === current) ? current : "";
}

async function openChatConversation(id) {
  if (!id) {
    chatConversationId = null;
    resetChatMessages("New conversation started. I will use stored evidence and keep supplied context clearly separated.");
    return;
  }
  const response = await fetch("/assistant/conversations/" + id + "/messages");
  if (!response.ok) throw new Error("Unable to load conversation");
  const messages = await response.json();
  chatConversationId = Number(id);
  resetChatMessages("Conversation restored from local history.");
  messages.forEach((message) => appendChatMessage(message.role, message.content));
  $("chat-history").value = String(id);
}

function openEditor(id = null) {
  const programme = id ? state.programmes.find((item) => item.id === id) : null;
  $("dialog-title").textContent = programme ? "Edit programme" : "New programme";
  $("programme-id").value = programme?.id ?? "";
  $("programme-name").value = programme?.name ?? "";
  $("programme-platform").value = programme?.platform ?? "";
  $("programme-allowed").value = programme?.allowed_assets.join("\n") ?? "";
  $("programme-excluded").value = programme?.excluded_assets.join("\n") ?? "";
  $("programme-status").value = programme?.status ?? "active";
  $("programme-rules").value = programme?.automation_rules ?? "";
  $("programme-notes").value = programme?.notes ?? "";
  $("programme-dialog").showModal();
}

function openScopeImporter() {
  $("scope-import-form").reset();
  $("scope-import-platform").value = "HackerOne";
  $("scope-import-dialog").showModal();
}

async function saveScopeImport(event) {
  event.preventDefault();
  showFeedback();
  const response = await fetch("/scope-import/text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name: $("scope-import-name").value,
      platform: $("scope-import-platform").value,
      raw_scope: $("scope-import-raw").value,
      automation_rules: $("scope-import-rules").value,
      notes: $("scope-import-notes").value
    })
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to import scope text"));
  }
  $("scope-import-dialog").close();
  await loadProgrammes();
  showFeedback("Scope imported. Review the allowed and excluded assets before research.");
}

async function saveProgramme(event) {
  event.preventDefault();
  showFeedback();
  const id = $("programme-id").value;
  const payload = {
    name: $("programme-name").value,
    platform: $("programme-platform").value,
    allowed_assets: $("programme-allowed").value.split("\n").map((item) => item.trim()).filter(Boolean),
    excluded_assets: $("programme-excluded").value.split("\n").map((item) => item.trim()).filter(Boolean),
    status: $("programme-status").value,
    automation_rules: $("programme-rules").value,
    notes: $("programme-notes").value
  };
  const response = await fetch(id ? `/programmes/${id}` : "/programmes", {
    method: id ? "PATCH" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to save programme"));
  }
  $("programme-dialog").close();
  await loadProgrammes();
  showFeedback("Programme saved successfully.");
}

async function removeProgramme(id) {
  const programme = state.programmes.find((item) => item.id === id);
  if (!programme || !window.confirm(`Delete ${programme.name}? This cannot be undone.`)) return;
  const response = await fetch(`/programmes/${id}`, { method: "DELETE" });
  if (!response.ok) throw new Error("Unable to delete programme");
  await loadProgrammes();
}

function openReconEditor() {
  const select = $("recon-programme");
  select.innerHTML = state.programmes.map((programme) => `<option value="${programme.id}">${escapeHtml(programme.name)}</option>`).join("");
  if (!state.programmes.length) {
    showReconFeedback("Create a programme before adding reconnaissance results.");
    return;
  }
  $("recon-form").reset();
  $("recon-dialog").showModal();
}

function showReconFeedback(message = "") {
  $("recon-feedback").textContent = message;
}

function showFindingFeedback(message = "") { $("finding-feedback").textContent = message; }

function openFindingEditor() {
  if (!state.programmes.length) { showFindingFeedback("Create a programme before adding a finding."); return; }
  $("finding-programme").innerHTML = state.programmes.map((programme) => `<option value="${programme.id}">${escapeHtml(programme.name)}</option>`).join("");
  $("finding-form").reset();
  populateFindingRecon();
  $("finding-dialog").showModal();
}

function populateFindingRecon() {
  const programmeId = Number($("finding-programme").value);
  const results = state.reconResults.filter((result) => result.programme_id === programmeId);
  $("finding-recon").innerHTML = '<option value="">No linked recon result</option>' + results.map((result) => `<option value="${result.id}">${escapeHtml(result.asset)} · ${escapeHtml(result.value)}</option>`).join("");
}

async function saveFinding(event) {
  event.preventDefault();
  showFindingFeedback();
  const reconId = $("finding-recon").value;
  const payload = { programme_id: Number($("finding-programme").value), recon_result_id: reconId ? Number(reconId) : null, title: $("finding-title").value, asset: $("finding-asset").value, vulnerability_type: $("finding-type").value, description: $("finding-description").value, impact: $("finding-impact").value, remediation: $("finding-remediation").value, severity: $("finding-severity").value, confidence: $("finding-confidence").value, evidence: $("finding-evidence").value };
  const response = await fetch("/findings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(formatApiError(error.detail, "Unable to save finding")); }
  $("finding-dialog").close();
  await loadFindings();
  showFindingFeedback("Finding saved as draft for human review.");
}

async function triageFinding(id) {
  const response = await fetch(`/findings/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "triage" }) });
  if (!response.ok) throw new Error("Unable to update finding status");
  await loadFindings();
}

function showEvidenceFeedback(message = "") { $("evidence-feedback").textContent = message; }

function openEvidenceEditor() {
  if (!state.findings.length) { showEvidenceFeedback("Create a finding before attaching evidence."); return; }
  $("evidence-finding").innerHTML = state.findings.map((finding) => `<option value="${finding.id}">${escapeHtml(finding.title)}</option>`).join("");
  $("evidence-form").reset();
  $("evidence-dialog").showModal();
}

async function saveEvidence(event) {
  event.preventDefault();
  showEvidenceFeedback();
  const response = await fetch("/evidence", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ finding_id: Number($("evidence-finding").value), kind: $("evidence-kind").value, title: $("evidence-title").value, content: $("evidence-content").value, source: $("evidence-source").value }) });
  if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(formatApiError(error.detail, "Unable to save evidence")); }
  $("evidence-dialog").close();
  await loadEvidence();
  showEvidenceFeedback("Evidence saved for human validation.");
}

async function validateEvidence(id) {
  const response = await fetch(`/evidence/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "validated", validator_notes: "Validated during human review." }) });
  if (!response.ok) throw new Error("Unable to validate evidence");
  await loadEvidence();
}

function showSeverityFeedback(message = "") { $("severity-feedback").textContent = message; }

function openSeverityEditor() {
  if (!state.findings.length) { showSeverityFeedback("Create a finding before assessing severity."); return; }
  $("severity-finding").innerHTML = state.findings.map((finding) => `<option value="${finding.id}">${escapeHtml(finding.title)}</option>`).join("");
  $("severity-form").reset();
  $("severity-dialog").showModal();
}

async function saveAssessment(event) {
  event.preventDefault();
  showSeverityFeedback();
  const response = await fetch("/severity-assessments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ finding_id: Number($("severity-finding").value), impact: $("severity-impact").value, exploitability: $("severity-exploitability").value, scope_breadth: $("severity-scope").value, user_interaction: $("severity-interaction").value, notes: $("severity-notes").value }) });
  if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(formatApiError(error.detail, "Unable to create severity assessment")); }
  $("severity-dialog").close();
  await loadAssessments();
  showSeverityFeedback("Suggestion generated. Human approval is still required.");
}

async function acceptAssessment(id) {
  const response = await fetch(`/severity-assessments/${id}/decision`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ decision: "accepted", reviewer_notes: "Accepted during human review." }) });
  if (!response.ok) throw new Error("Unable to accept severity assessment");
  await loadAssessments();
  await loadFindings();
}

async function saveRecon(event) {
  event.preventDefault();
  showReconFeedback();
  const payload = {
    programme_id: Number($("recon-programme").value),
    asset: $("recon-asset").value,
    result_type: $("recon-type").value,
    value: $("recon-value").value,
    source: $("recon-source").value,
    confidence: $("recon-confidence").value,
    notes: $("recon-notes").value
  };
  const response = await fetch("/recon-results", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to save reconnaissance result"));
  }
  $("recon-dialog").close();
  await loadReconResults();
  showReconFeedback("Reconnaissance result saved successfully.");
}

async function reviewRecon(id) {
  const response = await fetch(`/recon-results/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ review_status: "reviewed" }) });
  if (!response.ok) throw new Error("Unable to update review status");
  await loadReconResults();
}

async function removeRecon(id) {
  if (!window.confirm("Delete this reconnaissance result?")) return;
  const response = await fetch(`/recon-results/${id}`, { method: "DELETE" });
  if (!response.ok) throw new Error("Unable to delete reconnaissance result");
  await loadReconResults();
}

function showCaptureFeedback(message = "") { $("capture-feedback").textContent = message; }

function openCaptureEditor() {
  if (!state.programmes.length) { showCaptureFeedback("Create a programme before importing a capture."); return; }
  $("capture-form").reset();
  $("capture-programme").innerHTML = state.programmes.map((programme) => '<option value="' + programme.id + '">' + escapeHtml(programme.name) + '</option>').join("");
  populateCaptureSessions();
  $("capture-method").value = "GET";
  $("capture-status").value = "200";
  $("capture-dialog").showModal();
}

function populateCaptureSessions() {
  const programmeId = Number($("capture-programme").value);
  const sessions = state.researchSessions.filter((session) => session.programme_id === programmeId);
  $("capture-session").innerHTML = '<option value="">No linked session</option>' + sessions.map((session) => '<option value="' + session.id + '">' + escapeHtml(session.name) + '</option>').join("");
}

async function saveCapture(event) {
  event.preventDefault();
  showCaptureFeedback();
  const response = await fetch("/integrations/burp/captures", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      programme_id: Number($("capture-programme").value),
      session_id: $("capture-session").value ? Number($("capture-session").value) : null,
      asset: $("capture-asset").value,
      method: $("capture-method").value,
      url: $("capture-url").value,
      status_code: Number($("capture-status").value),
      request: $("capture-request").value,
      response: $("capture-response").value,
      notes: $("capture-notes").value
    })
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to import Burp capture"));
  }
  $("capture-dialog").close();
  await loadCaptures();
  showCaptureFeedback("Capture imported with sensitive headers redacted.");
}

async function analyzeCapture(id) {
  showCaptureFeedback("Analyzing stored capture locally…");
  const response = await fetch("/analysis/burp-captures/" + id, { method: "POST" });
  if (!response.ok) throw new Error("Unable to analyze capture");
  const result = await response.json();
  await loadFindings();
  await loadAnalysisRuns();
  showCaptureFeedback(result.candidates.length + " draft candidate(s) created. Verify every candidate manually.");
}

function showResearchFeedback(message = "") { $("research-feedback").textContent = message; }

function openResearchEditor() {
  if (!state.programmes.length) { showResearchFeedback("Create a programme before starting a research session."); return; }
  $("research-programme").innerHTML = state.programmes.map((programme) => '<option value="' + programme.id + '">' + escapeHtml(programme.name) + '</option>').join("");
  $("research-form").reset();
  $("research-dialog").showModal();
}

async function saveResearch(event) {
  event.preventDefault();
  showResearchFeedback();
  const response = await fetch("/research-sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      programme_id: Number($("research-programme").value),
      name: $("research-name").value,
      objective: $("research-objective").value,
      asset: $("research-asset").value,
      notes: $("research-notes").value
    })
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to create research session"));
  }
  $("research-dialog").close();
  await loadResearch();
  showResearchFeedback("Research session created with a safe task checklist.");
}

async function updateResearchStatus(id, status) {
  const response = await fetch("/research-sessions/" + id, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status })
  });
  if (!response.ok) throw new Error("Unable to update research session");
  await loadResearch();
}

async function analyzeStoredEvidence() {
  const programmeId = $("research-analysis-programme").value;
  if (!programmeId) { showResearchFeedback("Choose a programme before analyzing stored evidence."); return; }
  showResearchFeedback("Analyzing stored Burp evidence locally…");
  const response = await fetch("/analysis/programmes/" + programmeId, { method: "POST" });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Unable to analyze stored evidence"));
  }
  const result = await response.json();
  await loadFindings();
  await loadAnalysisRuns();
  showResearchFeedback(result.captures_analyzed + " captures analyzed; " + result.candidates_created + " new draft candidates created.");
}

async function openResearchTasks(id) {
  const session = state.researchSessions.find((item) => item.id === id);
  const response = await fetch("/research-sessions/" + id + "/tasks");
  if (!response.ok) throw new Error("Unable to load research tasks");
  const tasks = await response.json();
  $("research-tasks-title").textContent = session ? session.name + " · tasks" : "Session tasks";
  $("research-task-list").innerHTML = tasks.map((task) => '<div class="research-task"><div><strong>' + escapeHtml(task.title) + '</strong><small>' + escapeHtml(task.kind.replaceAll("_", " ")) + ' · ' + escapeHtml(task.priority) + '</small></div><button class="button ' + (task.status === "done" ? "secondary" : "primary") + ' research-task-toggle" data-id="' + task.id + '" data-status="' + (task.status === "done" ? "todo" : "done") + '">' + (task.status === "done" ? "Reopen" : "Mark done") + '</button></div>').join("");
  document.querySelectorAll(".research-task-toggle").forEach((button) => button.addEventListener("click", () => safeLoad(() => toggleResearchTask(Number(button.dataset.id), button.dataset.status, id))));
  $("research-tasks-dialog").showModal();
}

async function toggleResearchTask(id, status, sessionId) {
  const response = await fetch("/research-sessions/tasks/" + id, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status })
  });
  if (!response.ok) throw new Error("Unable to update research task");
  await openResearchTasks(sessionId);
  await loadResearch();
}

async function safeLoad(action) {
  try { await action(); } catch (error) { showFeedback(error.message); }
}

function appendChatMessage(role, text) {
  const messages = $("chat-messages");
  const message = document.createElement("div");
  message.className = `chat-message ${role}`;
  message.innerHTML = `<strong>${role === "user" ? "You" : "BugBounty AI"}</strong><p>${escapeHtml(text).replace(/\n/g, "<br>")}</p>`;
  messages.appendChild(message);
  messages.scrollTop = messages.scrollHeight;
}

async function sendChat(event) {
  event.preventDefault();
  const input = $("chat-input");
  const question = input.value.trim();
  if (!question) return;
  appendChatMessage("user", question);
  input.value = "";
  $("chat-feedback").textContent = "Thinking from stored evidence…";
  const programmeId = $("chat-programme").value;
  if (!chatConversationId) {
    const conversationResponse = await fetch("/assistant/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ programme_id: programmeId ? Number(programmeId) : null, title: "Research chat" })
    });
    if (!conversationResponse.ok) throw new Error("Unable to start assistant conversation");
    chatConversationId = (await conversationResponse.json()).id;
  }
  const response = await fetch("/assistant/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, context: $("chat-context-input").value.trim(), programme_id: programmeId ? Number(programmeId) : null, conversation_id: chatConversationId })
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(formatApiError(error.detail, "Assistant request failed"));
  }
  const answer = await response.json();
  chatConversationId = answer.conversation_id || chatConversationId;
  appendChatMessage("assistant", answer.answer);
  $("chat-feedback").textContent = answer.sources.length ? `Sources: ${answer.sources.join(", ")}` : "No stored sources matched.";
}

document.addEventListener("DOMContentLoaded", () => {
  $("new-programme-button").addEventListener("click", () => openEditor());
  $("sidebar-new-programme")?.addEventListener("click", () => openEditor());
  $("sidebar-new-research")?.addEventListener("click", openResearchEditor);
  $("close-dialog").addEventListener("click", () => $("programme-dialog").close());
  $("cancel-dialog").addEventListener("click", () => $("programme-dialog").close());
  $("programme-form").addEventListener("submit", (event) => safeLoad(() => saveProgramme(event)));
  $("scope-import-button").addEventListener("click", openScopeImporter);
  $("close-scope-import-dialog").addEventListener("click", () => $("scope-import-dialog").close());
  $("cancel-scope-import-dialog").addEventListener("click", () => $("scope-import-dialog").close());
  $("scope-import-form").addEventListener("submit", (event) => safeLoad(() => saveScopeImport(event)));
  $("new-recon-button").addEventListener("click", openReconEditor);
  $("close-recon-dialog").addEventListener("click", () => $("recon-dialog").close());
  $("cancel-recon-dialog").addEventListener("click", () => $("recon-dialog").close());
  $("recon-form").addEventListener("submit", (event) => safeLoad(() => saveRecon(event)));
  $("new-capture-button").addEventListener("click", openCaptureEditor);
  $("close-capture-dialog").addEventListener("click", () => $("capture-dialog").close());
  $("cancel-capture-dialog").addEventListener("click", () => $("capture-dialog").close());
  $("capture-form").addEventListener("submit", (event) => safeLoad(() => saveCapture(event)));
  $("new-finding-button").addEventListener("click", openFindingEditor);
  $("close-finding-dialog").addEventListener("click", () => $("finding-dialog").close());
  $("cancel-finding-dialog").addEventListener("click", () => $("finding-dialog").close());
  $("finding-form").addEventListener("submit", (event) => safeLoad(() => saveFinding(event)));
  $("new-evidence-button").addEventListener("click", openEvidenceEditor);
  $("close-evidence-dialog").addEventListener("click", () => $("evidence-dialog").close());
  $("cancel-evidence-dialog").addEventListener("click", () => $("evidence-dialog").close());
  $("evidence-form").addEventListener("submit", (event) => safeLoad(() => saveEvidence(event)));
  $("new-assessment-button").addEventListener("click", openSeverityEditor);
  $("close-severity-dialog").addEventListener("click", () => $("severity-dialog").close());
  $("cancel-severity-dialog").addEventListener("click", () => $("severity-dialog").close());
  $("severity-form").addEventListener("submit", (event) => safeLoad(() => saveAssessment(event)));
  $("new-research-button").addEventListener("click", openResearchEditor);
  $("close-research-dialog").addEventListener("click", () => $("research-dialog").close());
  $("cancel-research-dialog").addEventListener("click", () => $("research-dialog").close());
  $("research-form").addEventListener("submit", (event) => safeLoad(() => saveResearch(event)));
  $("close-research-tasks-dialog").addEventListener("click", () => $("research-tasks-dialog").close());
  $("analyze-evidence-button").addEventListener("click", () => safeLoad(analyzeStoredEvidence));
  $("refresh-tools-button").addEventListener("click", () => safeLoad(async () => {
    await loadTools();
    $("toolbox-feedback").textContent = "Tool status refreshed from this machine.";
  }));
  $("tool-selector").addEventListener("change", () => selectTool($("tool-selector").value));
  $("preview-tool-button").addEventListener("click", () => safeLoad(previewToolCommand));
  $("run-tool-button").addEventListener("click", () => safeLoad(async () => {
    try {
      await runSelectedTool();
    } catch (error) {
      $("toolbox-feedback").textContent = error.message;
    }
  }));
  $("finding-programme").addEventListener("change", populateFindingRecon);
  $("search-input").addEventListener("input", () => safeLoad(loadProgrammes));
  $("status-filter").addEventListener("change", () => safeLoad(loadProgrammes));
  $("chat-form").addEventListener("submit", async (event) => {
    try { await sendChat(event); } catch (error) { $("chat-feedback").textContent = error.message; }
  });
  document.querySelectorAll(".prompt-chip").forEach((button) => button.addEventListener("click", () => {
    $("chat-input").value = button.dataset.prompt || "";
    $("chat-input").focus();
  }));
  $("new-chat-button").addEventListener("click", () => {
    chatConversationId = null;
    $("chat-history").value = "";
    resetChatMessages("New conversation started. I will use stored evidence and keep supplied context clearly separated.");
    $("chat-feedback").textContent = "";
  });
  $("chat-history").addEventListener("change", () => safeLoad(() => openChatConversation($("chat-history").value)));
  $("chat-programme").addEventListener("change", () => safeLoad(async () => {
    chatConversationId = null;
    resetChatMessages();
    await loadChatHistory();
  }));
  $("capture-programme").addEventListener("change", populateCaptureSessions);
  safeLoad(loadProgrammes);
});
