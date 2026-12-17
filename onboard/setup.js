"use strict";

const byId = id => document.getElementById(id);
const headers = {"X-Paperboard": document.querySelector("[name=paperboard-token]").content};
const idleText = byId("intro").textContent;
const stages = {
  idle: ["Ready to connect", "Power on the Pi and let it join Wi-Fi. A new card takes a few minutes on first boot."],
  lookup: ["Looking for your Pi", "Checking the address you entered."],
  login: ["Check the setup terminal", "Verify the SSH fingerprint in the setup terminal. If prompted, type your password or passphrase in that window."],
  verified: ["Signed in", "Checking your Pi before continuing."],
  upload: ["Sending the dashboard", "Transferring the bundled files over SSH and checking their integrity."],
  install: ["Installing on your Pi", "This can take several minutes on a Zero W. Follow the installer in the terminal."],
  waiting: ["Opening a private connection", "Waiting for the configurator to answer through SSH."],
  ready: ["SSH tunnel active", "Leave the setup terminal open. The dashboard keeps running on your Pi when you disconnect."],
  closing: ["Disconnecting", "Closing the SSH connection."],
  error: ["Setup stopped", "Check the message and try again. The terminal has more detail."]
};
const progressLabels = {
  5: "Checking the Pi", 15: "Checking required packages", 30: "Enabling SPI",
  40: "Preparing the release", 55: "Setting up your configuration and HTTPS",
  65: "Saving a recovery point", 75: "Starting the new services",
  90: "Checking the display and web service", 100: "Installation complete"
};

function showError(message) {
  byId("error").textContent = message;
  byId("error").hidden = !message;
}

let previous = "";
function render(state) {
  const {phase, mode, message, progress} = state;
  const busy = !["idle", "error", "ready"].includes(phase);
  const ready = phase === "ready";
  document.body.dataset.phase = phase;
  byId("login").hidden = ready || busy;
  byId("working").hidden = !busy;
  byId("connected").hidden = !ready;
  byId("fields").disabled = ready || busy;
  byId("heading").textContent = ready ? "You’re connected" : busy ? "Setting up" : "Connect your Pi";
  byId("intro").textContent = ready ? "Your editor and Integration Hub are available through a private connection to the Pi."
    : busy ? stages[phase][1] : idleText;
  byId("stage").textContent = stages[phase][0];
  byId("detail").textContent = busy
    ? "Keep the terminal open and your Pi powered on until the configurator opens."
    : stages[phase][1];
  byId("deploy").hidden = mode !== "install";
  byId("install-progress").hidden = phase !== "install" || !progress;
  byId("meter").value = progress || 0;
  byId("milestone").textContent = (progress || 0) + "% · " + (progressLabels[progress] || "Installing");
  const index = {lookup: 0, login: 1, verified: 2, upload: 2, install: 2, waiting: 3, closing: 4}[phase];
  ["find", "trust", "deploy", "open"].forEach((id, n) => {
    byId(id).className = n < index ? "done" : n === index ? "now" : "";
  });
  if (previous !== phase || message) showError(message);
  previous = phase;
}

async function request(path, body) {
  const response = await fetch("/api/" + path, {
    method: "POST", headers: {...headers, "Content-Type": "application/json"},
    body: JSON.stringify(body)
  });
  if (!response.ok) {
    const payload = await response.json();
    showError(payload.error || "Please reopen this setup page from the terminal.");
    byId("fields").disabled = false;
  }
}

function offline() {
  byId("fields").disabled = true;
  byId("disconnect").disabled = true;
  byId("connected").hidden = byId("working").hidden = true;
  byId("stage").textContent = "Setup terminal closed";
  byId("detail").textContent = "Start Paperboard again on this computer.";
  byId("heading").textContent = "Connection ended";
  byId("intro").textContent = "Open the launcher again to reconnect.";
}

byId("guide").onclick = () => byId("card").showModal();
byId("login").onsubmit = event => {
  event.preventDefault();
  const mode = event.submitter?.value || "connect";
  showError("");
  byId("fields").disabled = true;
  request("start", {
    mode, host: byId("host").value.trim(), user: byId("user").value.trim(),
    key: byId("identity").selectedIndex
  }).catch(offline);
};
byId("disconnect").onclick = () => request("disconnect", {}).catch(offline);

async function watch() {
  const defaults = await (await fetch("/api/defaults", {headers})).json();
  byId("host").value = defaults.host;
  byId("user").value = defaults.user;
  for (const key of defaults.keys) byId("identity").add(new Option(key));
  if (!defaults.bundled) {
    byId("install").disabled = true;
    byId("choice").textContent = "Connect opens an installed dashboard. To install, extract the release ZIP with dashboard.tar.gz beside start.py.";
  }
  const response = await fetch("/api/events", {headers});
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const {value, done} = await reader.read();
    if (done) return offline();
    buffer += decoder.decode(value, {stream: true});
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) render(JSON.parse(line));
  }
}
watch().catch(offline);
