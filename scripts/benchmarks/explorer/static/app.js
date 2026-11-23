const state = {
  cases: [],
  filteredCases: [],
  selectedCase: null,
  selectedCaseId: null,
  launchMode: "seeded",
  session: { state: "idle" },
  coverage: null,
  matrixMode: "implemented",
  cellCaseIds: null,
};

const elements = {
  casesView: document.querySelector("#cases-view"),
  coverageView: document.querySelector("#coverage-view"),
  showCases: document.querySelector("#show-cases"),
  showCoverage: document.querySelector("#show-coverage"),
  search: document.querySelector("#case-search"),
  filters: {
    violation_type: document.querySelector("#filter-type"),
    app: document.querySelector("#filter-app"),
    tier: document.querySelector("#filter-tier"),
    evidence_state: document.querySelector("#filter-evidence"),
    status: document.querySelector("#filter-status"),
  },
  policyFilter: document.querySelector("#filter-policy"),
  caseCount: document.querySelector("#case-count"),
  caseList: document.querySelector("#case-list"),
  detailTitle: document.querySelector("#case-detail-title"),
  caseSummary: document.querySelector("#case-summary"),
  detailFields: document.querySelector("#detail-fields"),
  caseMessage: document.querySelector("#case-message"),
  sessionStatus: document.querySelector("#session-status"),
  launchModes: document.querySelectorAll('input[name="launch-mode"]'),
  openVariant: document.querySelector("#open-variant"),
  stopVariant: document.querySelector("#stop-variant"),
  refreshCoverage: document.querySelector("#refresh-coverage"),
  coverageStatus: document.querySelector("#coverage-status"),
  coverageMetrics: document.querySelector("#coverage-metrics"),
  applicationBars: document.querySelector("#application-bars"),
  applicationTableBody: document.querySelector("#application-table-body"),
  taxonomySort: document.querySelector("#taxonomy-sort"),
  taxonomyTableBody: document.querySelector("#taxonomy-table-body"),
  matrixModes: document.querySelectorAll('input[name="matrix-mode"]'),
  coverageMatrix: document.querySelector("#coverage-matrix"),
  interactionMetrics: document.querySelector("#interaction-metrics"),
  coverageSources: document.querySelector("#coverage-sources"),
};

document.addEventListener("DOMContentLoaded", init);

async function init() {
  bindEvents();
  await loadCases();
  await refreshSession();
  const params = new URLSearchParams(window.location.search);
  const caseFromUrl = params.get("case");
  if (caseFromUrl && state.cases.some((item) => item.case_id === caseFromUrl)) {
    await selectCase(caseFromUrl, { updateUrl: false });
  } else if (state.cases.length > 0) {
    await selectCase(state.cases[0].case_id, { updateUrl: false });
  }
  if (params.get("view") === "coverage") {
    await showView("coverage", { updateUrl: false });
  }
}

function bindEvents() {
  elements.showCases.addEventListener("click", () => showView("cases"));
  elements.showCoverage.addEventListener("click", () => showView("coverage"));
  elements.search.addEventListener("input", () => {
    state.cellCaseIds = null;
    applyFilters();
  });
  Object.values(elements.filters).forEach((filter) => {
    filter.addEventListener("change", () => {
      state.cellCaseIds = null;
      applyFilters();
    });
  });
  elements.policyFilter.addEventListener("change", () => {
    state.cellCaseIds = null;
    applyFilters();
  });
  elements.openVariant.addEventListener("click", openVariant);
  elements.stopVariant.addEventListener("click", stopVariant);
  elements.refreshCoverage.addEventListener("click", () => loadCoverage(true));
  elements.taxonomySort.addEventListener("change", renderTaxonomyTable);
  elements.matrixModes.forEach((control) => {
    control.addEventListener("change", () => {
      if (control.checked) {
        state.matrixMode = control.value;
        renderCoverageMatrix();
      }
    });
  });
  elements.launchModes.forEach((control) => {
    control.addEventListener("change", () => {
      if (control.checked) {
        state.launchMode = control.value;
        updateActionState();
      }
    });
  });
}

async function showView(view, options = {}) {
  const coverageSelected = view === "coverage";
  elements.casesView.hidden = coverageSelected;
  elements.coverageView.hidden = !coverageSelected;
  elements.showCases.setAttribute("aria-pressed", String(!coverageSelected));
  elements.showCoverage.setAttribute("aria-pressed", String(coverageSelected));
  if (coverageSelected && !state.coverage) {
    await loadCoverage();
  }
  if (options.updateUrl !== false) {
    const url = new URL(window.location.href);
    if (coverageSelected) {
      url.searchParams.set("view", "coverage");
    } else {
      url.searchParams.delete("view");
    }
    window.history.replaceState({}, "", url);
  }
}

async function loadCases() {
  try {
    const data = await requestJson("/api/cases");
    state.cases = data.cases;
    populateFilters();
    applyFilters();
  } catch (error) {
    setMessage(error.message);
    elements.caseCount.textContent = "Could not load cases.";
  }
}

function populateFilters() {
  Object.entries(elements.filters).forEach(([field, select]) => {
    const values = uniqueValues(state.cases.map((item) => item[field]));
    replaceOptions(select, values);
  });
}

function uniqueValues(values) {
  return [...new Set(values.filter(Boolean))].sort((a, b) =>
    String(a).localeCompare(String(b)),
  );
}

function replaceOptions(select, values) {
  select.replaceChildren();
  const all = document.createElement("option");
  all.value = "";
  all.textContent = "All";
  select.append(all);
  values.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = value;
    select.append(option);
  });
}

function applyFilters() {
  const query = elements.search.value.trim().toLowerCase();
  const policy = elements.policyFilter.value;
  state.filteredCases = state.cases.filter((item) => {
    const matchesQuery =
      !query ||
      [
        item.case_id,
        item.short_description,
        item.violation_type,
        item.pattern,
      ]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(query));
    const matchesFilters = Object.entries(elements.filters).every(
      ([field, select]) => !select.value || item[field] === select.value,
    );
    const matchesPolicy =
      !policy ||
      (policy === "accepted" && item.accepted_current_policy) ||
      (policy === "outside" && !item.accepted_current_policy);
    const matchesCell =
      !state.cellCaseIds || state.cellCaseIds.has(item.case_id);
    return matchesQuery && matchesFilters && matchesPolicy && matchesCell;
  });
  renderCaseList();
}

function renderCaseList() {
  elements.caseList.replaceChildren();
  const cellSuffix = state.cellCaseIds ? " from selected matrix cell" : "";
  elements.caseCount.textContent = `${state.filteredCases.length} case${
    state.filteredCases.length === 1 ? "" : "s"
  } shown${cellSuffix}`;

  state.filteredCases.forEach((item) => {
    const listItem = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "case-row";
    button.setAttribute(
      "aria-current",
      item.case_id === state.selectedCaseId ? "true" : "false",
    );
    button.addEventListener("click", () => selectCase(item.case_id));

    const caseId = document.createElement("span");
    caseId.className = "case-id";
    caseId.textContent = item.case_id;

    const description = document.createElement("span");
    description.textContent = item.short_description;

    const meta = document.createElement("span");
    meta.className = "case-meta";
    const policyLabel = item.accepted_current_policy ? " / accepted policy" : "";
    meta.textContent = `${item.violation_type} / ${item.tier} / ${item.evidence_state} / ${item.status}${policyLabel}`;

    button.append(caseId, description, meta);
    listItem.append(button);
    elements.caseList.append(listItem);
  });
}

async function selectCase(caseId, options = {}) {
  try {
    const data = await requestJson(`/api/cases/${encodeURIComponent(caseId)}`);
    state.selectedCase = data.case;
    state.selectedCaseId = caseId;
    renderDetail();
    renderCaseList();
    if (options.updateUrl !== false) {
      const url = new URL(window.location.href);
      url.searchParams.set("case", caseId);
      window.history.replaceState({}, "", url);
    }
  } catch (error) {
    setMessage(error.message);
  }
}

function renderDetail() {
  const item = state.selectedCase;
  if (!item) {
    return;
  }
  elements.detailTitle.textContent = item.case_id;
  elements.caseSummary.textContent = item.short_description;
  elements.detailFields.replaceChildren();

  const fields = [
    ["Violation type", item.violation_type],
    ["App", item.app],
    ["Status", item.status],
    ["Accepted current policy", item.accepted_current_policy ? "Yes" : "No"],
    ["Tier", item.tier],
    ["Evidence state", item.evidence_state],
    ["Pattern", item.pattern],
    ["Seeded profile", item.seeded_profile || "(none)"],
    [
      "Clean profile",
      item.clean_profile_configured && item.clean_profile == null
        ? "(null / no seeds)"
        : item.clean_profile || "(none)",
    ],
    ["Initial route", item.initial_route || "(not registered)"],
    ["Canonical state", item.canonical_state_id || "(route-defined)"],
    ["Baseline", item.baseline],
    ["Mutation", item.mutation],
    ["Why unambiguous", item.why_unambiguous],
    ["Interaction path", item.interaction_path],
  ];
  if (["blocked", "rejected"].includes(item.status)) {
    fields.splice(10, 0, ["Recorded reason", item.notes || "No recorded reason."]);
  }
  fields.forEach(([label, value]) => addDetailField(label, value || ""));
  setMessage(item.launch_error || "");
  updateActionState();
}

function addDetailField(label, value) {
  const term = document.createElement("dt");
  term.textContent = label;
  const description = document.createElement("dd");
  description.textContent = value;
  elements.detailFields.append(term, description);
}

async function loadCoverage(force = false) {
  if (state.coverage && !force) {
    return;
  }
  elements.refreshCoverage.disabled = true;
  elements.coverageStatus.textContent = "Loading coverage from repository sources...";
  try {
    const data = await requestJson("/api/coverage");
    state.coverage = data.coverage;
    renderCoverage();
    elements.coverageStatus.textContent =
      "Coverage reconciled from the current trackers, taxonomy, registries, and active policy manifests.";
  } catch (error) {
    clearCoverage();
    elements.coverageStatus.textContent = `Coverage unavailable: ${error.message}`;
  } finally {
    elements.refreshCoverage.disabled = false;
  }
}

function clearCoverage() {
  state.coverage = null;
  state.cellCaseIds = null;
  [
    elements.coverageMetrics,
    elements.applicationBars,
    elements.applicationTableBody,
    elements.taxonomyTableBody,
    elements.coverageMatrix,
    elements.interactionMetrics,
    elements.coverageSources,
  ].forEach((container) => container.replaceChildren());
  applyFilters();
}

function renderCoverage() {
  renderOverviewMetrics();
  renderApplications();
  renderTaxonomyTable();
  renderCoverageMatrix();
  renderInteractionMetrics();
  renderCoverageSources();
}

function renderOverviewMetrics() {
  const summary = state.coverage.summary;
  const metrics = [
    ["Designs", summary.designs],
    ["Implemented", summary.implemented],
    ["Planned", summary.planned],
    ["Blocked", summary.blocked],
    ["Rejected", summary.rejected],
    ["Taxonomy families", summary.taxonomy_families],
    ["Applications", summary.applications],
    ["Accepted policy", summary.accepted_current_policy],
  ];
  renderMetrics(elements.coverageMetrics, metrics);
}

function renderMetrics(container, metrics) {
  container.replaceChildren();
  metrics.forEach(([label, value, note]) => {
    const item = document.createElement("article");
    item.className = "metric";
    const number = document.createElement("strong");
    number.textContent = String(value);
    const name = document.createElement("span");
    name.textContent = label;
    item.append(number, name);
    if (note) {
      const detail = document.createElement("small");
      detail.textContent = note;
      item.append(detail);
    }
    container.append(item);
  });
}

function renderApplications() {
  elements.applicationBars.replaceChildren();
  elements.applicationTableBody.replaceChildren();
  state.coverage.applications.forEach((item) => {
    const row = document.createElement("div");
    row.className = "application-bar-row";
    const label = document.createElement("span");
    label.className = "application-bar-label";
    label.textContent = item.label;
    const track = document.createElement("div");
    track.className = "bar-track";
    const bar = document.createElement("div");
    bar.className = "bar-fill";
    const rate = implementationRate(item.implemented, item.designs);
    bar.style.width = `${rate}%`;
    track.setAttribute("role", "progressbar");
    track.setAttribute("aria-valuemin", "0");
    track.setAttribute("aria-valuemax", "100");
    track.setAttribute("aria-valuenow", String(rate));
    track.setAttribute(
      "aria-label",
      item.designs > 0
        ? `${item.label}: ${formatPercentage(rate)} implemented, ${item.implemented} of ${item.designs} designs`
        : `${item.label}: no designs`,
    );
    const value = document.createElement("span");
    value.className = "bar-value";
    value.textContent = item.designs > 0
      ? `${item.implemented} / ${item.designs} (${formatPercentage(rate)})`
      : "No designs";
    track.append(bar);
    row.append(label, track, value);
    elements.applicationBars.append(row);

    elements.applicationTableBody.append(
      tableRow([
        item.label,
        item.designs,
        item.implemented,
        item.planned,
        item.blocked,
        item.rejected,
        item.accepted_current_policy,
      ]),
    );
  });
}

function implementationRate(implemented, designs) {
  if (!Number.isFinite(implemented) || !Number.isFinite(designs) || designs <= 0) {
    return 0;
  }
  return Math.min(100, Math.max(0, (implemented / designs) * 100));
}

function formatPercentage(value) {
  return `${value.toFixed(2).replace(/\.00$/, "")}%`;
}

function renderTaxonomyTable() {
  if (!state.coverage) {
    return;
  }
  elements.taxonomyTableBody.replaceChildren();
  const rows = [...state.coverage.taxonomy];
  if (elements.taxonomySort.value === "implemented-desc") {
    rows.sort((a, b) => b.implemented - a.implemented || a.violation_type.localeCompare(b.violation_type));
  } else if (elements.taxonomySort.value === "implemented-asc") {
    rows.sort((a, b) => a.implemented - b.implemented || a.violation_type.localeCompare(b.violation_type));
  }
  rows.forEach((item) => {
    elements.taxonomyTableBody.append(
      tableRow([
        item.violation_type,
        item.guidelines,
        item.impact,
        item.designs,
        item.implemented,
        item.planned,
        item.blocked,
        item.rejected,
        item.accepted_current_policy,
      ]),
    );
  });
}

function renderCoverageMatrix() {
  if (!state.coverage) {
    return;
  }
  const matrix = state.coverage.matrix[state.matrixMode];
  const maxCount = Math.max(
    1,
    ...matrix.rows.flatMap((row) => row.cells.map((cell) => cell.count)),
  );
  const table = document.createElement("table");
  table.className = "coverage-heatmap";
  const caption = document.createElement("caption");
  caption.className = "sr-only";
  caption.textContent = `${state.matrixMode} cases by taxonomy family and application`;
  const head = document.createElement("thead");
  const headRow = document.createElement("tr");
  const familyHeading = document.createElement("th");
  familyHeading.scope = "col";
  familyHeading.textContent = "Taxonomy family";
  headRow.append(familyHeading);
  matrix.apps.forEach((app) => {
    const heading = document.createElement("th");
    heading.scope = "col";
    heading.textContent = app.label;
    headRow.append(heading);
  });
  head.append(headRow);
  const body = document.createElement("tbody");
  matrix.rows.forEach((row) => {
    const tableRowElement = document.createElement("tr");
    const heading = document.createElement("th");
    heading.scope = "row";
    heading.textContent = row.violation_type;
    tableRowElement.append(heading);
    row.cells.forEach((cell) => {
      const tableCell = document.createElement("td");
      const button = document.createElement("button");
      button.type = "button";
      button.className = `heat-cell heat-${heatLevel(cell.count, maxCount)}`;
      button.textContent = String(cell.count);
      button.disabled = cell.count === 0;
      button.setAttribute(
        "aria-label",
        `${cell.count} ${state.matrixMode} ${row.violation_type} cases in ${appLabel(matrix.apps, cell.app)}`,
      );
      if (cell.count > 0) {
        button.addEventListener("click", () =>
          filterCasesFromMatrix(row.violation_type, cell.app, cell.case_ids),
        );
      }
      tableCell.append(button);
      tableRowElement.append(tableCell);
    });
    body.append(tableRowElement);
  });
  table.append(caption, head, body);
  elements.coverageMatrix.replaceChildren(table);
}

function heatLevel(count, maxCount) {
  if (count === 0) {
    return 0;
  }
  return Math.max(1, Math.ceil((count / maxCount) * 4));
}

function appLabel(apps, appName) {
  const match = apps.find((item) => item.app === appName);
  return match ? match.label : appName;
}

async function filterCasesFromMatrix(violationType, app, caseIds) {
  elements.search.value = "";
  elements.filters.violation_type.value = violationType;
  elements.filters.app.value = app;
  elements.filters.tier.value = "";
  elements.filters.evidence_state.value = "";
  elements.filters.status.value = "";
  elements.policyFilter.value = state.matrixMode === "accepted" ? "accepted" : "";
  state.cellCaseIds = new Set(caseIds);
  applyFilters();
  await showView("cases");
  elements.search.focus();
}

function renderInteractionMetrics() {
  const interaction = state.coverage.interaction;
  const graph = state.coverage.graph_context;
  const metrics = [
    [
      "Initial-state cases",
      interaction.available ? interaction.initial : "Unavailable",
      interaction.available ? "" : "Tracker evidence state is incomplete",
    ],
    [
      "Post-interaction cases",
      interaction.available ? interaction.post_interaction : "Unavailable",
      interaction.available ? "" : "Tracker evidence state is incomplete",
    ],
    [
      "Graph context required",
      graph.available ? graph.required : "Unavailable",
      graph.available ? "" : "Registry graph metadata is incomplete",
    ],
  ];
  renderMetrics(elements.interactionMetrics, metrics);
}

function renderCoverageSources() {
  elements.coverageSources.replaceChildren();
  const sources = state.coverage.sources;
  const values = [
    ...sources.trackers,
    sources.taxonomy,
    sources.accepted_policy,
    ...sources.registries,
  ];
  values.forEach((value) => {
    const item = document.createElement("li");
    const code = document.createElement("code");
    code.textContent = value;
    item.append(code);
    elements.coverageSources.append(item);
  });
}

function tableRow(values) {
  const row = document.createElement("tr");
  values.forEach((value, index) => {
    const cell = document.createElement(index === 0 ? "th" : "td");
    if (index === 0) {
      cell.scope = "row";
    }
    cell.textContent = String(value);
    row.append(cell);
  });
  return row;
}

async function openVariant() {
  if (!state.selectedCase || !state.selectedCase.launchable) {
    return;
  }
  setMessage("Starting variant...");
  state.session = {
    state: "starting",
    case_id: state.selectedCase.case_id,
    profile:
      state.launchMode === "clean"
        ? state.selectedCase.clean_profile
        : state.selectedCase.seeded_profile,
    mode: state.launchMode,
  };
  updateSessionStatus();
  updateActionState();
  try {
    const data = await requestJson("/api/session/open", {
      method: "POST",
      body: JSON.stringify({
        case_id: state.selectedCase.case_id,
        mode: state.launchMode,
      }),
    });
    state.session = data.session;
    setMessage(
      `${capitalize(state.launchMode)} variant running. Use the visible interaction path for manual review.`,
    );
  } catch (error) {
    await refreshSession();
    setMessage(error.message);
  }
  updateSessionStatus();
  updateActionState();
}

async function stopVariant() {
  setMessage("Stopping variant...");
  updateActionState();
  try {
    const data = await requestJson("/api/session/stop", { method: "POST" });
    state.session = data.session;
    setMessage("Variant stopped.");
  } catch (error) {
    await refreshSession();
    setMessage(error.message);
  }
  updateSessionStatus();
  updateActionState();
}

async function refreshSession() {
  try {
    const data = await requestJson("/api/session/status");
    state.session = data.session;
    updateSessionStatus();
    updateActionState();
  } catch (error) {
    setMessage(error.message);
  }
}

function updateSessionStatus() {
  const session = state.session || { state: "idle" };
  if (session.state === "running") {
    const profile =
      session.mode === "clean" && session.profile == null
        ? "null / no seeds"
        : session.profile;
    elements.sessionStatus.textContent =
      `Session: running ${session.case_id} (${session.mode}, ${profile})`;
  } else if (session.state === "starting") {
    elements.sessionStatus.textContent = `Session: starting ${session.case_id}`;
  } else if (session.state === "cleanup_pending") {
    elements.sessionStatus.textContent = `Session: cleanup in progress for ${session.case_id}`;
    setMessage(session.message || "Waiting for variant resources to stop.");
  } else if (session.state === "error") {
    elements.sessionStatus.textContent = "Session: error";
    setMessage(session.message || "The variant session failed.");
  } else {
    elements.sessionStatus.textContent = "Session: idle";
  }
}

function updateActionState() {
  const item = state.selectedCase;
  const sessionState = state.session ? state.session.state : "idle";
  const busy = ["starting", "cleanup_pending"].includes(sessionState);
  elements.openVariant.disabled = !item || !item.launchable || busy;
  elements.launchModes.forEach((control) => {
    control.disabled = !item || !item.launchable || busy;
  });
  elements.stopVariant.disabled = ![
    "starting",
    "running",
    "cleanup_pending",
    "error",
  ].includes(sessionState);
}

function capitalize(value) {
  return value ? value[0].toUpperCase() + value.slice(1) : value;
}

function setMessage(message) {
  elements.caseMessage.textContent = message || "";
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    const message =
      data && data.error && data.error.message
        ? data.error.message
        : `Request failed with ${response.status}`;
    throw new Error(message);
  }
  return data;
}
