let token = "";
let liveTimer = null;
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("Authorization", `Bearer ${token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401) { lock(); throw new Error("Unauthorized"); }
  if (!response.ok) throw new Error(`${response.status}: request rejected`);
  return response.json();
}

function lock() {
  token = "";
  if (liveTimer) clearInterval(liveTimer);
  liveTimer = null;
  $("panel-view").hidden = true;
  $("token-view").hidden = false;
  $("token-input").value = "";
}

function showLive(status) {
  $("live-connection").textContent = `Receiver: ${status.state === "disconnected" ? "disconnected" : "connected"} (${status.connected_clients} stream client(s))`;
  $("live-progress").textContent = `Calibration: ${status.calibration_frames} / ${status.calibration_target} | State: ${status.state}`;
  $("live-labels").textContent = `Raw: ${status.raw_label || "—"} | Smoothed: ${status.smoothed_label || "—"}`;
  $("live-counts").textContent = `Rolling counts: ${JSON.stringify(status.label_counts || {})}`;
}

async function refreshLive() {
  try { showLive(await api("/api/live/status")); }
  catch (error) { $("live-connection").textContent = `Receiver: disconnected (${error.message})`; }
}

async function loadPanel() {
  $("token-view").hidden = true;
  $("panel-view").hidden = false;
  try {
    const model = await api("/api/model");
    $("model-info").textContent = JSON.stringify(model, null, 2);
    const sessions = await api("/api/sessions?source=clean&limit=200");
    for (const select of [$("target-session"), $("neutral-session")]) {
      select.textContent = "";
      for (const item of sessions.items) {
        const option = document.createElement("option");
        option.value = item.session_id;
        option.textContent = `${item.session_id} (${Object.keys(item.labels).join(", ")})`;
        select.append(option);
      }
    }
    await refreshLive();
    liveTimer = setInterval(refreshLive, 500);
  } catch (error) { $("message").textContent = error.message; }
}

$("token-submit").addEventListener("click", () => {
  const value = $("token-input").value.trim();
  if (!value) { $("token-message").textContent = "Enter a token."; return; }
  token = value;
  loadPanel();
});
$("lock").addEventListener("click", lock);
$("live-calibrate").addEventListener("click", async () => {
  try { showLive(await api("/api/live/calibrate", { method: "POST" })); }
  catch (error) { $("message").textContent = error.message; }
});
$("run-predict").addEventListener("click", async () => {
  $("message").textContent = "Running...";
  try {
    const result = await api("/api/predict", { method: "POST", body: JSON.stringify({ target_session_id: $("target-session").value, neutral_session_id: $("neutral-session").value }) });
    $("results").hidden = false;
    $("baseline").textContent = `Baseline: ${result.baseline.status}`;
    $("counts").textContent = `Raw: ${JSON.stringify(result.label_counts.raw)} | Smoothed: ${JSON.stringify(result.label_counts.smoothed)}`;
    const body = $("result-rows"); body.textContent = "";
    for (const row of result.windows) {
      const tr = document.createElement("tr");
      for (const value of [row.index, row.raw_label, row.smoothed_label]) { const td = document.createElement("td"); td.textContent = String(value); tr.append(td); }
      body.append(tr);
    }
    $("message").textContent = result.truncated ? "Results truncated." : "Done.";
  } catch (error) { $("message").textContent = error.message; }
});
