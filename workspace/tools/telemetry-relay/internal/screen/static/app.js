// The screen of the telemetry relay: polls the status every 2 seconds and runs the actions of the settings.
// Every text from the server goes in through textContent, never as HTML: a last error may hold anything.
"use strict";

const POLL_MS = 2000;
// The command that starts the service again: the service sends it with each status (launchctl on macOS); the last
// one received stays once the service stops answering.
let startCommand = "systemctl --user start telemetry-relay";

const byId = (id) => document.getElementById(id);
let autostartState = "unknown";
let stopped = false;
let busy = false;

// el builds an element with a class and a text.
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// showResult shows the outcome of an action, as a message or an error.
function showResult(text, isError) {
  const result = byId("result");
  result.textContent = text;
  result.className = isError ? "result error" : "result ok";
}

// formatTime shows an ISO time in the local time of the browser.
function formatTime(iso) {
  return iso ? new Date(iso).toLocaleString() : "";
}

// confirmAction opens the in-page dialog and resolves true only when the person confirms.
function confirmAction(title, text, button) {
  const dialog = byId("confirm");
  byId("confirm-title").textContent = title;
  byId("confirm-text").textContent = text;
  byId("confirm-button").textContent = button;
  return new Promise((resolve) => {
    const done = (value) => {
      byId("confirm-button").onclick = null;
      byId("confirm-cancel").onclick = null;
      dialog.onclose = null;
      if (dialog.open) dialog.close();
      resolve(value);
    };
    byId("confirm-button").onclick = () => done(true);
    byId("confirm-cancel").onclick = () => done(false);
    dialog.onclose = () => done(false);
    dialog.showModal();
  });
}

// post runs an action; the browser sends the Origin of this page, which the server requires.
async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
    cache: "no-store",
  });
  let data = {};
  try {
    data = await response.json();
  } catch (_) {
    data = {};
  }
  if (!response.ok) {
    throw new Error(data.error || `refused (${response.status})`);
  }
  return data;
}

// run guards an action against a double click, shows its result and refreshes the status.
async function run(action) {
  if (busy) return;
  busy = true;
  try {
    const message = await action();
    if (message) showResult(message, false);
  } catch (err) {
    showResult(err.message, true);
  } finally {
    busy = false;
    refresh();
  }
}

// destinationAction runs replay, discard or clear-queue on one destination, confirming the ones that delete.
function destinationAction(name, kind) {
  const path = `/api/destinations/${encodeURIComponent(name)}/${kind}`;
  return run(async () => {
    if (kind === "discard") {
      const ok = await confirmAction("Discard the dead letter?",
        `Every item in the dead letter of ${name} is deleted and never sent. This cannot be undone.`, "Discard");
      if (!ok) return "";
    }
    if (kind === "clear-queue") {
      const ok = await confirmAction("Clear the queue?",
        `Every item waiting in the queue of ${name} is deleted and never sent. ` +
        "Its dead letter stays. This cannot be undone.", "Clear the queue");
      if (!ok) return "";
    }
    const data = await post(path, { confirm: kind !== "replay" });
    return data.message;
  });
}

// renderDestinations fills the table and the per destination actions.
function renderDestinations(destinations) {
  const rows = byId("destinations");
  const actions = byId("destination-actions");
  rows.replaceChildren();
  actions.replaceChildren();
  if (destinations.length === 0) {
    const row = el("tr");
    const cell = el("td", "", "No destination.");
    cell.colSpan = 7;
    row.append(cell);
    rows.append(row);
    return;
  }
  for (const d of destinations) {
    const row = el("tr");
    const name = el("td");
    name.append(el("strong", "", d.name), el("span", "detail", `${d.protocol} · ${d.endpoint}`));
    const health = el("td");
    health.append(el("span", `badge ${d.state === "ok" ? "good" : "bad"}`, d.state));
    const lastError = el("td", "error-cell");
    if (d.lastError) {
      lastError.append(el("span", "detail", formatTime(d.lastErrorAt)), el("span", "error-text", d.lastError));
    } else {
      lastError.textContent = "none";
    }
    row.append(name, health, el("td", "number", String(d.queue)), el("td", "number", String(d.deadLetter)),
      el("td", "number", String(d.sent)), el("td", "number", String(d.failed)), lastError);
    rows.append(row);

    const group = el("div", "actions");
    group.append(el("span", "action-name", d.name));
    const buttons = [
      ["replay", "Replay dead letter", "", d.deadLetter === 0],
      ["discard", "Discard dead letter", "danger", d.deadLetter === 0],
      ["clear-queue", "Clear queue", "danger", d.queue === 0],
    ];
    for (const [kind, label, className, empty] of buttons) {
      const button = el("button", className, label);
      button.type = "button";
      button.disabled = stopped || empty;
      button.addEventListener("click", () => destinationAction(d.name, kind));
      group.append(button);
    }
    actions.append(group);
  }
}

// renderService shows the state of the service and enables its actions.
function renderService(running, startsAtLogin) {
  const state = byId("service-state");
  state.textContent = running ? "running" : `stopped · start it with ${startCommand}`;
  state.className = `badge ${running ? "good" : "bad"}`;
  autostartState = startsAtLogin;
  const autostart = byId("service-autostart");
  autostart.textContent = startsAtLogin;
  autostart.className = `badge ${startsAtLogin === "on" ? "good" : startsAtLogin === "off" ? "warn" : ""}`;
  const toggle = byId("toggle-autostart");
  toggle.textContent = startsAtLogin === "off" ? "Turn on the start at login" : "Turn off the start at login";
  toggle.disabled = !running || startsAtLogin === "unknown";
  byId("stop-service").disabled = !running;
}

// refresh reads the status once; a failure shows the service as not answering.
async function refresh() {
  if (stopped) return;
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    if (!response.ok) throw new Error(`status ${response.status}`);
    const data = await response.json();
    if (data.service.startCommand) {
      startCommand = data.service.startCommand;
      byId("start-command").textContent = startCommand;
    }
    renderService(data.service.running, data.service.startsAtLogin);
    renderDestinations(data.destinations);
    byId("updated").textContent = new Date().toLocaleTimeString();
  } catch (_) {
    renderService(false, "unknown");
    byId("updated").textContent = `${new Date().toLocaleTimeString()} (no answer)`;
  }
}

byId("stop-service").addEventListener("click", () => run(async () => {
  const ok = await confirmAction("Stop the service?",
    "The relay stops receiving and sending telemetry. It does not restart by itself: " +
    `start it again with ${startCommand}, or at the next login when the start at login is on.`, "Stop");
  if (!ok) return "";
  const data = await post("/api/service/stop", { confirm: true });
  stopped = true;
  renderService(false, autostartState);
  for (const button of byId("destination-actions").querySelectorAll("button")) button.disabled = true;
  return `${data.message}. Start it again with ${startCommand}.`;
}));

byId("toggle-autostart").addEventListener("click", () => run(async () => {
  const data = await post("/api/service/autostart", { enabled: autostartState === "off" });
  return data.message;
}));

refresh();
setInterval(refresh, POLL_MS);
