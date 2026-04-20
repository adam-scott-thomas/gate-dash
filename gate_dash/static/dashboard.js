/**
 * gate-dash — zero-dependency dashboard controller
 *
 * Talks to gate-dash's proxy server (which forwards to gate-server).
 * No frameworks, no build step, just vanilla JS.
 */

const API = "/api/proxy";
let currentEnvelope = null;
const eventLog = [];
const modeHistory = [];
const MAX_HISTORY = 60;
const MAX_LOG = 200;
let pollInterval = null;

// --- Helpers ---

async function api(method, path, body) {
  const opts = {
    method,
    headers: { "Content-Type": "application/json" },
  };
  if (body) opts.body = JSON.stringify(body);

  const t0 = Date.now();
  let status, data;
  try {
    const resp = await fetch(path, opts);
    data = await resp.json();
    status = resp.status;
  } catch (e) {
    status = 0;
    data = { error: e.message };
  }

  logEvent(method, path, status, Date.now() - t0);
  return { status, data };
}

function $(id) { return document.getElementById(id); }

function modeZone(mode) {
  if (mode <= 0.35) return "normal";
  if (mode <= 0.65) return "elevated";
  return "crisis";
}

function zoneColor(zone) {
  if (zone === "normal") return "var(--normal)";
  if (zone === "elevated") return "var(--elevated)";
  return "var(--crisis)";
}

function toolCard(tool, suppressed) {
  const cls = tool.execution_class || "read_only";
  const div = document.createElement("div");
  div.className = "tool-card" + (suppressed ? " suppressed" : "");
  div.innerHTML =
    `<span class="tool-name">${esc(tool.name)}</span>` +
    `<span class="tool-class class-${cls}">${cls}</span>`;
  return div;
}

function esc(s) {
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

function showResult(el, text, ok) {
  el.textContent = typeof text === "string" ? text : JSON.stringify(text, null, 2);
  el.className = "result-box visible " + (ok ? "success" : "error");
}

function ts() {
  const d = new Date();
  return d.toLocaleTimeString("en-US", { hour12: false }) +
    "." + String(d.getMilliseconds()).padStart(3, "0");
}

// --- Event Log ---

function logEvent(method, path, status, ms) {
  const entry = { time: ts(), method, path, status, ms };
  eventLog.unshift(entry);
  if (eventLog.length > MAX_LOG) eventLog.pop();
  renderLog();
}

function renderLog() {
  const el = $("event-log");
  const frag = document.createDocumentFragment();

  const show = eventLog.slice(0, 50);
  show.forEach(e => {
    const row = document.createElement("div");
    row.className = "log-entry";
    const sc = e.status >= 500 ? "s5xx" : e.status >= 400 ? "s4xx" : "s2xx";
    row.innerHTML =
      `<span class="log-time">${e.time}</span>` +
      `<span class="log-method ${e.method}">${e.method}</span>` +
      `<span class="log-status ${sc}">${e.status || "ERR"}</span>` +
      `<span class="log-path">${esc(e.path)}</span>` +
      `<span class="log-time">${e.ms}ms</span>`;
    frag.appendChild(row);
  });

  el.innerHTML = "";
  el.appendChild(frag);
  $("log-count").textContent = eventLog.length;
}

$("btn-clear-log").addEventListener("click", () => {
  eventLog.length = 0;
  renderLog();
});

// --- Mode History Sparkline ---

function recordMode(mode) {
  modeHistory.push(mode);
  if (modeHistory.length > MAX_HISTORY) modeHistory.shift();
  renderSparkline();
}

function renderSparkline() {
  const el = $("mode-sparkline");
  el.innerHTML = "";
  modeHistory.forEach(m => {
    const bar = document.createElement("div");
    bar.className = "spark-bar";
    bar.style.height = Math.max(4, m * 40) + "px";
    bar.style.background = zoneColor(modeZone(m));
    bar.title = m.toFixed(2);
    el.appendChild(bar);
  });
  $("history-count").textContent = modeHistory.length;
}

// --- Mode Slider ---

const slider = $("mode-slider");
const modeValue = $("mode-value");
const modeZoneBadge = $("mode-zone");
const modeIndicator = $("mode-indicator");

function updateModeDisplay() {
  const mode = parseFloat(slider.value);
  modeValue.textContent = mode.toFixed(2);

  const zone = modeZone(mode);
  modeZoneBadge.textContent = zone;
  modeZoneBadge.className = "zone-badge zone-" + zone;

  modeIndicator.style.marginLeft = (mode * 100) + "%";
  modeIndicator.style.width = "2px";
  modeIndicator.style.background = zoneColor(zone);
}

slider.addEventListener("input", updateModeDisplay);
updateModeDisplay();

// --- Health Check ---

async function checkHealth() {
  const dot = $("connection-status");
  const url = $("gate-url");

  try {
    const { status, data } = await api("GET", `${API}/health`);
    if (status === 200 && data.status === "ok") {
      dot.className = "status-dot connected";
      dot.title = "Connected to gate-server";
    } else {
      dot.className = "status-dot disconnected";
      dot.title = "Gate server unhealthy";
    }
  } catch {
    dot.className = "status-dot disconnected";
    dot.title = "Gate server unreachable";
  }

  try {
    const { data } = await api("GET", "/api/config");
    url.textContent = data.gate_url;
  } catch {}
}

// --- Register Custom Tool ---

$("btn-register").addEventListener("click", async () => {
  const name = $("reg-name").value.trim();
  const cls = $("reg-class").value;
  if (!name) return;

  const { status } = await api("POST", `${API}/tools`, {
    tools: [{ name, execution_class: cls }],
  });

  if (status === 200) {
    $("reg-name").value = "";
    filterTools();
  }
});

// --- Load Demo Tools ---

const DEMO_TOOLS = [
  { name: "read_file",    execution_class: "read_only" },
  { name: "analyze",      execution_class: "advisory" },
  { name: "send_email",   execution_class: "external_action" },
  { name: "write_db",     execution_class: "state_mutation" },
  { name: "deploy",       execution_class: "high_impact" },
];

$("btn-load-demo").addEventListener("click", async () => {
  const { status } = await api("POST", `${API}/tools`, { tools: DEMO_TOOLS });
  if (status === 200) filterTools();
});

// --- Filter ---

async function filterTools() {
  const mode = parseFloat(slider.value);
  recordMode(mode);

  const { status, data } = await api("POST", `${API}/filter`, { mode });
  if (status !== 200 && status !== 0) return;

  const visList = $("visible-list");
  const supList = $("suppressed-list");
  visList.innerHTML = "";
  supList.innerHTML = "";

  const visible = data.visible || [];
  const suppressed = data.suppressed || [];

  visible.forEach(t => visList.appendChild(toolCard(t, false)));
  suppressed.forEach(t => supList.appendChild(toolCard(t, true)));

  $("visible-count").textContent = visible.length;
  $("suppressed-count").textContent = suppressed.length;
}

$("btn-filter").addEventListener("click", filterTools);

// Auto-filter on slider change (debounced)
let filterTimeout = null;
slider.addEventListener("input", () => {
  clearTimeout(filterTimeout);
  filterTimeout = setTimeout(filterTools, 250);
});

// --- Auto-Poll ---

$("auto-poll").addEventListener("change", (e) => {
  const dot = $("poll-indicator");
  if (e.target.checked) {
    dot.className = "poll-dot active";
    pollInterval = setInterval(filterTools, 2000);
  } else {
    dot.className = "poll-dot";
    clearInterval(pollInterval);
    pollInterval = null;
  }
});

// --- Validate ---

$("btn-validate").addEventListener("click", async () => {
  const toolName = $("validate-tool").value.trim();
  if (!toolName) return;
  const mode = parseFloat(slider.value);
  const result = $("validate-result");

  const { status, data } = await api("POST", `${API}/validate`, {
    tool_name: toolName,
    mode,
  });

  if (status === 200) {
    showResult(result, `ACCEPTED \u2014 ${toolName} allowed at mode ${mode.toFixed(2)}`, true);
  } else if (status === 403) {
    showResult(result, `DENIED \u2014 ${data.reason || "suppressed"}`, false);
  } else if (status === 404) {
    showResult(result, `NOT FOUND \u2014 ${toolName} is not registered`, false);
  } else {
    showResult(result, data, false);
  }
});

// --- Envelope ---

$("btn-envelope").addEventListener("click", async () => {
  const toolName = $("envelope-tool").value.trim();
  const contextId = $("envelope-context").value.trim() || "dash-session";
  if (!toolName) return;
  const mode = parseFloat(slider.value);

  const { status, data } = await api("POST", `${API}/envelope`, {
    tool_name: toolName,
    context_id: contextId,
    mode,
  });

  const result = $("envelope-result");
  if (status === 200) {
    currentEnvelope = data;
    showResult(result, data, true);
    $("envelope-actions").style.display = "flex";
    $("verify-result").className = "result-box";
  } else {
    currentEnvelope = null;
    showResult(result, data, false);
    $("envelope-actions").style.display = "none";
  }
});

$("btn-verify").addEventListener("click", async () => {
  if (!currentEnvelope) return;
  const { data } = await api("POST", `${API}/verify`, {
    envelope: currentEnvelope,
  });
  const result = $("verify-result");
  showResult(result,
    data.valid ? "VALID \u2014 signature verified" : "INVALID \u2014 " + (data.reason || "verification failed"),
    data.valid,
  );
});

$("btn-tamper").addEventListener("click", async () => {
  if (!currentEnvelope) return;
  const tampered = { ...currentEnvelope, max_tool_calls: 9999 };
  const { data } = await api("POST", `${API}/verify`, {
    envelope: tampered,
  });
  const result = $("verify-result");
  showResult(result,
    data.valid === false
      ? "TAMPER DETECTED \u2014 signature mismatch (max_tool_calls changed to 9999)"
      : "UNEXPECTED \u2014 tampered envelope was accepted!",
    data.valid === false,
  );
});

// --- Thresholds ---

$("btn-thresholds").addEventListener("click", async () => {
  const payload = {
    external_action: parseFloat($("th-external").value),
    state_mutation: parseFloat($("th-mutation").value),
    high_impact: parseFloat($("th-impact").value),
  };

  const { status, data } = await api("PUT", `${API}/thresholds`, payload);
  const result = $("threshold-result");
  showResult(result, status === 200 ? "Thresholds updated" : data, status === 200);

  if (status === 200) filterTools();
});

// --- Init ---

checkHealth();
setInterval(checkHealth, 10000);
