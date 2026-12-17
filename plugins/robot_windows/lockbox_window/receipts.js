// Owner queries use the private reply channel. No owner token goes into the
// document, the export, persistent browser storage, or the public status.
let owner, session, request, latest, serial = 0;
let rows = [];
const root = () => document.getElementById("owner-history");
const sec = n => Number.isFinite(n) ? n.toFixed(3) + " s" : "Unavailable";
const valid = r => r.session === session && Number.isSafeInteger(r.event_id) &&
  r.event_id > 0 && Number.isFinite(r.secured_s);
const status = r => r.tracking_ended ? "Tracking ended" :
  Number.isFinite(r.collected_s) ? sec(r.collected_s) : "Awaiting pickup";
const link = r => r.acknowledged ? "Receiver confirmed" : "Awaiting acknowledgment";
const interrupted = {
  controller_recovered: "The controller restarted.",
  sensor_fault: "Sensor readings became unreliable.",
  parcel_detected: "Another parcel was detected.",
  tamper: "The box detected tampering."
};
function note(r) {
  if (r.tracking_ended)
    return (interrupted[r.tracking_ended] || "Tracking stopped.") +
      " Any later pickup cannot be matched to this delivery.";
  return "The door was closed and the bolt was locked when the delivery was confirmed.";
}

// The standalone receipt is inert HTML with no external assets or client script.
// Only typed numbers, a restricted identifier and static labels enter the file.
function save(r) {
  const id = String(r.session).replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 32) + "-" + r.event_id;
  const doc = '<!doctype html><html lang="en"><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Parcel Guard delivery ' + id + '</title>' +
    '<style>body{max-width:630px;margin:8vh auto;color:#0b293e;padding:0 6%;font:17px/1.5 system-ui}' +
    'header{color:#006b60;font-weight:750;border-bottom:3px solid;padding-bottom:18px}' +
    'h1{font-size:clamp(1.7rem,6vw,2.6rem);letter-spacing:-.04em;margin:36px 0 6px}' +
    'table{border-collapse:collapse;margin:32px 0;width:100%;font-variant-numeric:tabular-nums}' +
    'th,td{border-bottom:1px solid #bacbd4;padding:15px 0;text-align:left}td{text-align:right}' +
    'footer{font-size:.87rem;margin-top:38px;color:#466475}strong{color:#006b60}</style>' +
    '<header>Parcel Guard &nbsp; / &nbsp; Webots simulation</header><main><h1>Delivery receipt</h1>' +
    '<div>Record ' + id + '</div><table><tbody>' +
    [["Parcel detected", sec(r.detected_s)], ["Door and bolt secured", sec(r.secured_s)],
     ["Collection", status(r)], ["Delivery notification", link(r)]]
      .map(([name,value]) => '<tr><th scope="row">' + name + '</th><td>' + value + '</td></tr>').join("") +
    '</tbody></table><p>' + note(r) + '</p></main><footer>Times are simulation seconds. This snapshot records the state at export. ' +
    'Receiver confirmation refers to the local alert database.</footer></html>';
  const anchor = document.createElement("a");
  anchor.href = URL.createObjectURL(new Blob([doc], {type:"text/html;charset=utf-8"}));
  anchor.download = "Parcel-Guard-" + id + ".html";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 15000);
}

function display(selected) {
  const panel = root();
  const r = rows[selected];
  if (!r) return;
  const values = [sec(r.detected_s), sec(r.secured_s), status(r), link(r)];
  panel.querySelectorAll("dd").forEach((dd,i) => dd.textContent = values[i]);
  panel.querySelector("p").textContent = note(r);
  panel.querySelector("button").onclick = () => save(r);
}

function clear() {
  rows = [];
  owner = session = latest = request = null;
  root().replaceChildren();
  root().hidden = true;
}

export function renderOwnerHistory(s, token, send) {
  if (!s || !token || !s.security?.enabled || s.storage === "fault") {
    if (owner) clear();
    return;
  }
  if (owner !== token || s.session !== session) {
    clear();
    owner = token;
    session = s.session;
  }
  // No timer or query on every frame. Re-read only on sign-in, a new event
  // or an acknowledgment. Ignore old responses after sign-out or restart.
  const key = [s.events?.at(-1)?.id, s.pending, s.recovery_count].join("/");
  if (latest === key) return;
  latest = key;
  request = "receipts-" + (++serial);
  send("delivery_receipts", {token, request_id:request});
}

export function receiveReceipts(packet) {
  if (!owner || !request || session !== packet.session || request !== packet.request_id) return;
  request = null;
  const panel = root();
  if (!packet.ok || !Array.isArray(packet.receipts)) {
    panel.replaceChildren();
    panel.hidden = true;
    rows = [];
    return;
  }
  const next = packet.receipts.filter(valid);
  if (JSON.stringify(rows) === JSON.stringify(next) && !panel.hidden) return;
  const previous = panel.querySelector("select")?.value;
  const latestChosen = !previous || Number(previous) === rows[0]?.event_id;
  rows = next;
  panel.hidden = false;
  if (!rows.length) {
    panel.innerHTML = "<h2>Delivery receipts</h2><p>Your first receipt will appear once a parcel is inside and the box locks.</p>";
    return;
  }
  panel.innerHTML = '<style>' +
    '#owner-history header{display:flex;align-items:center;flex-wrap:wrap;gap:12px}' +
    '#owner-history h2{margin:0 auto 0 0}#owner-history select{width:auto;min-width:125px;max-width:100%}' +
    '#owner-history dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:20px 14px;margin:18px 0 12px;padding:16px 0;border-block:1px solid #bacdd450}' +
    '#owner-history dt{font-size:.89em;opacity:.85}#owner-history dd{margin:5px 0 0;font-weight:700;letter-spacing:-.02em;font-size:1.09em;font-variant-numeric:tabular-nums}' +
    '#owner-history p{font-size:.91em;margin:10px 0 0;opacity:.85}</style>' +
    '<header><h2>Delivery receipts</h2><select aria-label="Choose a delivery"></select>' +
    '<button type="button">Save receipt</button></header>' +
    '<dl><div><dt>Parcel detected</dt><dd></dd></div><div><dt>Box secured</dt><dd></dd></div>' +
    '<div><dt>Collection</dt><dd></dd></div><div><dt>Notification</dt><dd></dd></div></dl><p></p>';
  const select = panel.querySelector("select");
  rows.forEach(r => select.add(new Option("Delivery #" + r.event_id, String(r.event_id))));
  if (!latestChosen && rows.some(r => String(r.event_id) === previous)) select.value = previous;
  select.onchange = () => display(select.selectedIndex);
  display(select.selectedIndex);
}
